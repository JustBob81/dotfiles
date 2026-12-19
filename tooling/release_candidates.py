"""Compare exact manifest pins with versions exposed by upstream release feeds."""
import argparse
import gzip
import json
import math
import os
import ssl
import time
from email.utils import parsedate_to_datetime
from http.client import HTTPException
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import re
import sys
from urllib.error import HTTPError, URLError
from urllib.parse import quote, urlsplit
from urllib.request import Request, urlopen


ROOT = Path(__file__).resolve().parents[1]
SOURCE_MANIFEST = ROOT / 'config/update-sources.json'
VERSION = re.compile(r'(?<!\d)(\d+(?:\.\d+){1,3})(?!\d)')
USER_AGENT = 'dotfiles-release-candidate-check/1.0'
PROVIDERS = {'pypi', 'npm', 'github-release', 'node-lts', 'cran-r', 'cran-package'}


TOKEN_ENV = 'RELEASE_MONITOR_GITHUB_TOKEN'
MAX_ATTEMPTS = 3
REQUEST_TIMEOUT = 12
MAX_RETRY_DELAY = 60
RETRYABLE_HTTP = {408, 429, 500, 502, 503, 504}


class FetchError(OSError):
    """Safe lookup diagnostic: never include raw response bodies or request headers."""


def github_api(url):
    parsed = urlsplit(url)
    return parsed.scheme == 'https' and parsed.netloc.lower() in (
        'api.github.com', 'api.github.com:443')


def retry_after(value):
    if not value:
        return None
    try:
        delay = float(value)
    except ValueError:
        try:
            when = parsedate_to_datetime(value)
            if when.tzinfo is None:
                return None
            delay = when.timestamp() - time.time()
        except (ValueError, TypeError, OverflowError, OSError):
            return None
    return max(0, delay) if math.isfinite(delay) else None


def http_retry_delay(error, is_github, attempt):
    """Return seconds to wait, or None for a permanent HTTP error."""
    headers = error.headers or {}
    guidance = retry_after(headers.get('Retry-After'))
    exhausted = is_github and headers.get('X-RateLimit-Remaining') == '0'
    secondary = False
    if is_github and error.code == 403 and not exhausted and guidance is None:
        # GitHub secondary limits can return 403 without the rate-limit headers.
        # Inspect a small prefix, never print or persist the upstream error body.
        try:
            body = error.read(4096).lower()
            secondary = b'rate limit' in body or b'abuse detection' in body
        except (OSError, HTTPException):
            pass
    rate_limited = is_github and error.code in (403, 429) and (
        exhausted or guidance is not None or secondary or error.code == 429)
    if error.code not in RETRYABLE_HTTP and not rate_limited:
        return None

    delay = 2 ** (attempt - 1)
    if guidance is not None:
        delay = max(delay, guidance)
    if rate_limited and exhausted:
        try:
            reset = float(headers.get('X-RateLimit-Reset', ''))
            if math.isfinite(reset):
                delay = max(delay, reset - time.time())
            elif guidance is None:
                delay = MAX_RETRY_DELAY
        except (ValueError, TypeError):
            if guidance is None:
                delay = MAX_RETRY_DELAY
    elif rate_limited and guidance is None:
        # GitHub secondary limit with no Retry-After: wait at least a minute.
        delay = MAX_RETRY_DELAY
    return delay


def fetch(url):
    is_github = github_api(url)
    token = os.environ.get(TOKEN_ENV, '').strip()
    if is_github and token and not re.fullmatch(r'[A-Za-z0-9._~+/=-]+', token):
        raise FetchError('invalid GitHub token format')
    for attempt in range(1, MAX_ATTEMPTS + 1):
        request = Request(url, headers={
            'Accept': 'application/vnd.github+json, application/json, text/plain',
            'User-Agent': USER_AGENT,
        })
        if is_github and token:
            # urllib does not copy unredirected headers to redirect requests,
            # including redirects to a different origin or scheme.
            request.add_unredirected_header('Authorization', 'Bearer ' + token)
        try:
            with urlopen(request, timeout=REQUEST_TIMEOUT) as response:
                return response.read()
        except HTTPError as error:
            with error:
                delay = http_retry_delay(error, is_github, attempt)
            detail = 'HTTP {}'.format(error.code)
        except (OSError, HTTPException) as error:
            reason = error.reason if isinstance(error, URLError) else error
            # A failed certificate check cannot be corrected by retrying.
            delay = None if isinstance(reason, ssl.SSLCertVerificationError) else 2 ** (attempt - 1)
            detail = 'network failure ({})'.format(type(reason).__name__)

        if delay is None:
            raise FetchError(detail) from None
        if attempt == MAX_ATTEMPTS:
            raise FetchError('{} after {} attempts'.format(detail, attempt)) from None
        if delay > MAX_RETRY_DELAY:
            raise FetchError('{}; retry wait exceeds {}s limit'.format(
                detail, MAX_RETRY_DELAY)) from None
        time.sleep(delay)


def redact(value):
    token = os.environ.get(TOKEN_ENV, '').strip()
    return value.replace(token, '[REDACTED]') if token else value


def version_tuple(value):
    match = VERSION.search(str(value))
    if not match:
        return None
    return tuple(int(part) for part in match.group(1).split('.'))


def select(data, selector):
    value = data
    for component in selector.split('.'):
        value = value[int(component)] if isinstance(value, list) else value[component]
    return value


def declared(entry):
    path = ROOT / entry['manifest']
    if entry.get('format') == 'private-emacs-env':
        emacs_policy = json.loads(path.read_text())
        checkout = Path.home() / emacs_policy['checkout']['home_relative_path']
        path = checkout / emacs_policy['adapter_manifest']
    if entry.get('format') in ('env', 'private-emacs-env'):
        match = re.search(r'^{}=(\S+)\s*$'.format(re.escape(entry['selector'])),
                          path.read_text(), re.MULTILINE)
        if not match:
            raise ValueError('declared environment variable was not found')
        return match.group(1)
    return str(select(json.loads(path.read_text()), entry['selector']))


def latest(entry):
    provider = entry['provider']
    if provider == 'pypi':
        url = 'https://pypi.org/pypi/{}/json'.format(quote(entry['package'], safe=''))
        return json.loads(fetch(url))['info']['version']
    if provider == 'npm':
        url = 'https://registry.npmjs.org/{}/latest'.format(quote(entry['package'], safe='@'))
        return json.loads(fetch(url))['version']
    if provider == 'github-release':
        url = 'https://api.github.com/repos/{}/releases/latest'.format(entry['repository'])
        return json.loads(fetch(url))['tag_name']
    if provider == 'node-lts':
        records = json.loads(fetch('https://nodejs.org/dist/index.json'))
        stable = [record['version'].lstrip('v') for record in records if record.get('lts')]
        if not stable:
            raise ValueError('Node.js release index contains no LTS versions')
        return max(stable, key=version_tuple)
    if provider == 'cran-r':
        body = fetch('https://cran.r-project.org/sources.html').decode('utf-8')
        releases = re.findall(r'R-(\d+\.\d+\.\d+)\.tar\.gz', body)
        if not releases:
            raise ValueError('CRAN sources page contained no official R release link')
        return max(releases, key=version_tuple)
    if provider == 'cran-package':
        body = gzip.decompress(fetch('https://cran.r-project.org/src/contrib/PACKAGES.gz'))
        for record in body.decode('utf-8').split('\n\n'):
            fields = dict(re.findall(r'^([A-Za-z][A-Za-z0-9_.]*):\s*(.*?)\s*$',
                                     record, re.MULTILINE))
            if fields.get('Package') == entry['package'] and 'Version' in fields:
                return fields['Version']
        raise ValueError('Package was not found in the CRAN package index')
    raise ValueError('unsupported update provider: {}'.format(provider))


def report(entry):
    try:
        current = declared(entry)
        available = latest(entry)
        have, want = version_tuple(current), version_tuple(available)
        if have is None or want is None:
            status = 'review format'
        elif want > have:
            status = 'candidate'
        elif want == have:
            status = 'current'
        else:
            status = 'review upstream'
        line = '{:<34} {:<16} -> {:<16} {:<16} {}'.format(
            entry['name'], current, available, status, entry['provider'])
        return redact(line), status == 'candidate', None
    except (HTTPError, URLError, OSError, ValueError, KeyError, IndexError,
            TypeError, json.JSONDecodeError) as error:
        line = '{:<34} lookup failed: {} ({})'.format(
            entry['name'], error, entry['provider'])
        return redact(line), False, entry['name']


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--public-only', action='store_true',
                        help='skip pins owned by private checkouts unavailable to CI')
    parser.add_argument('--validate-only', action='store_true',
                        help='validate registry entries and manifest selectors without network access')
    args = parser.parse_args()
    policy = json.loads(SOURCE_MANIFEST.read_text())
    if policy.get('schema_version') != 1:
        print('Unsupported update source schema.', file=sys.stderr)
        return 2

    candidates = 0
    failures = []
    entries = [entry for entry in policy['entries']
               if not (args.public_only and entry.get('private_checkout'))]
    if args.validate_only:
        names = set()
        try:
            for entry in entries:
                if entry['name'] in names:
                    raise ValueError('duplicate release entry: ' + entry['name'])
                names.add(entry['name'])
                if entry['provider'] not in PROVIDERS:
                    raise ValueError('unsupported provider: ' + entry['provider'])
                current = declared(entry)
                if version_tuple(current) is None:
                    raise ValueError('unrecognized version for ' + entry['name'] + ': ' + current)
        except (OSError, ValueError, KeyError, IndexError, TypeError,
                json.JSONDecodeError) as error:
            print('Release source validation failed: {}'.format(error), file=sys.stderr)
            return 1
        print('Validated {} release source entries without network access.'.format(len(entries)))
        return 0

    print('Declared version -> upstream version (report only; no manifest files are changed)')
    if args.public_only:
        for entry in policy['entries']:
            if entry.get('private_checkout'):
                print('{} skipped (private checkout unavailable to scheduled CI)'.format(entry['name']))
    with ThreadPoolExecutor(max_workers=8) as pool:
        results = list(pool.map(report, entries))
    for line, is_candidate, failure in results:
        print(line)
        candidates += is_candidate
        if failure:
            failures.append(failure)

    print('\n{} update candidate(s); {} failed lookup(s).'.format(candidates, len(failures)))
    print('\nManual release review:')
    for entry in policy.get('manual_review', []):
        print('- {}: {}'.format(entry['name'], entry['reason']))
    if failures:
        print('\nFailed lookups mean unknown status, not “up to date”.')
        return 1
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
