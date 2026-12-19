"""Offline regression tests for release monitor authentication and resilience."""
import contextlib
from email.message import Message
import io
import json
import os
from pathlib import Path
import ssl
import sys
import tempfile
import unittest
from unittest.mock import patch
from urllib.error import HTTPError, URLError
from urllib.request import HTTPRedirectHandler

import release_candidates as monitor


GITHUB = 'https://api.github.com/repos/example/project/releases/latest'
OTHER = 'https://pypi.org/pypi/example/json'
TOKEN = 'fixture-token-not-a-secret'


def http_error(code, headers=None, body=b'', url=GITHUB):
    message = Message()
    for key, value in (headers or {}).items():
        message[key] = value
    return HTTPError(url, code, 'unexpected ' + TOKEN, message, io.BytesIO(body))


class FetchTests(unittest.TestCase):
    def setUp(self):
        for patcher in (
            patch.dict(os.environ, {monitor.TOKEN_ENV: TOKEN}),
            patch.object(monitor, 'urlopen'),
            patch.object(monitor.time, 'sleep'),
            patch.object(monitor.time, 'time', return_value=1000),
        ):
            patcher.start()
            self.addCleanup(patcher.stop)
        monitor.urlopen.return_value = io.BytesIO(b'{}')

    def outcomes(self, *errors):
        monitor.urlopen.side_effect = [*errors, io.BytesIO(b'{}')]

    def test_authentication_on_exact_https_origin(self):
        for url in (GITHUB, GITHUB.replace('api.github.com', 'API.GITHUB.COM:443')):
            monitor.urlopen.return_value = io.BytesIO(b'{}')
            self.assertEqual(monitor.fetch(url), b'{}')
            request = monitor.urlopen.call_args.args[0]
            self.assertEqual(request.get_header('Authorization'), 'Bearer ' + TOKEN)
            self.assertEqual(monitor.urlopen.call_args.kwargs['timeout'], 12)

    def test_no_token_for_other_origins(self):
        for url in (OTHER, 'http://api.github.com/repos/x',
                    'https://api.github.com.evil.invalid/repos/x',
                    'https://api.github.com@evil.invalid/repos/x',
                    'https://api.github.com:444/repos/x',
                    'https://user@api.github.com/repos/x'):
            with self.subTest(url=url):
                monitor.urlopen.return_value = io.BytesIO(b'{}')
                monitor.fetch(url)
                self.assertIsNone(monitor.urlopen.call_args.args[0].get_header('Authorization'))

    def test_redirect_drops_token_even_to_same_origin(self):
        monitor.fetch(GITHUB)
        original = monitor.urlopen.call_args.args[0]
        for target in (OTHER, GITHUB + '?redirected=1', 'http://api.github.com/repos/x'):
            redirect = HTTPRedirectHandler().redirect_request(
                original, None, 302, 'Found', {}, target)
            self.assertIsNone(redirect.get_header('Authorization'))

    def test_token_absent_or_empty(self):
        for value in ('', None):
            with patch.dict(os.environ, {}):
                if value is None:
                    os.environ.pop(monitor.TOKEN_ENV, None)
                else:
                    os.environ[monitor.TOKEN_ENV] = value
                monitor.urlopen.return_value = io.BytesIO(b'{}')
                monitor.fetch(GITHUB)
                self.assertIsNone(monitor.urlopen.call_args.args[0].get_header('Authorization'))

    def test_invalid_token_rejected_without_request(self):
        with patch.dict(os.environ, {monitor.TOKEN_ENV: 'invalid\nsecret'}):
            with self.assertRaisesRegex(monitor.FetchError, '^invalid GitHub token format$'):
                monitor.fetch(GITHUB)
            monitor.urlopen.assert_not_called()

    def test_primary_rate_limit_uses_reset_time(self):
        self.outcomes(http_error(403, {'X-RateLimit-Remaining': '0',
                                        'X-RateLimit-Reset': '1005'}))
        self.assertEqual(monitor.fetch(GITHUB), b'{}')
        monitor.time.sleep.assert_called_once_with(5)

    def test_secondary_rate_limit_respects_retry_after(self):
        self.outcomes(http_error(403, {'Retry-After': '9'}))
        monitor.fetch(GITHUB)
        monitor.time.sleep.assert_called_once_with(9)

    def test_secondary_rate_limit_without_headers_waits_one_minute(self):
        self.outcomes(http_error(403, body=b'You have exceeded a secondary rate limit.'))
        monitor.fetch(GITHUB)
        monitor.time.sleep.assert_called_once_with(60)

    def test_retry_after_http_date(self):
        self.outcomes(http_error(429, {'Retry-After': 'Thu, 01 Jan 1970 00:16:50 GMT'}))
        monitor.fetch(GITHUB)
        monitor.time.sleep.assert_called_once_with(10)

    def test_retry_guidance_uses_later_of_reset_and_retry_after(self):
        self.outcomes(http_error(403, {'X-RateLimit-Remaining': '0',
                                        'X-RateLimit-Reset': '1010',
                                        'Retry-After': '5'}))
        monitor.fetch(GITHUB)
        monitor.time.sleep.assert_called_once_with(10)

    def test_invalid_retry_guidance_uses_backoff_for_transient_error(self):
        self.outcomes(http_error(503, {'Retry-After': 'not a date'}))
        monitor.fetch(OTHER)
        monitor.time.sleep.assert_called_once_with(1)

    def test_excessive_retry_wait_fails_without_sleeping(self):
        for error in (http_error(429, {'Retry-After': '61'}),
                      http_error(403, {'X-RateLimit-Remaining': '0',
                                       'X-RateLimit-Reset': '5000'})):
            with self.subTest(code=error.code):
                monitor.urlopen.reset_mock()
                self.outcomes(error)
                with self.assertRaisesRegex(monitor.FetchError, 'retry wait exceeds 60s'):
                    monitor.fetch(GITHUB)
                monitor.urlopen.assert_called_once()
                monitor.time.sleep.assert_not_called()

    def test_network_and_server_failures_use_backoff(self):
        self.outcomes(URLError('unreachable ' + TOKEN), http_error(503))
        monitor.fetch(OTHER)
        self.assertEqual(monitor.urlopen.call_count, 3)
        self.assertEqual([call.args[0] for call in monitor.time.sleep.call_args_list], [1, 2])

    def test_timeout_retry_and_exhaustion(self):
        monitor.urlopen.side_effect = [TimeoutError(TOKEN) for _ in range(3)]
        with self.assertRaisesRegex(monitor.FetchError, r'network failure \(TimeoutError\) after 3 attempts') as result:
            monitor.fetch(GITHUB)
        self.assertNotIn(TOKEN, str(result.exception))
        self.assertEqual(monitor.urlopen.call_count, 3)
        self.assertEqual(monitor.time.sleep.call_count, 2)

    def test_http_exhaustion_and_redaction(self):
        monitor.urlopen.side_effect = [http_error(503, body=TOKEN.encode()) for _ in range(3)]
        with self.assertRaisesRegex(monitor.FetchError, '^HTTP 503 after 3 attempts$'):
            monitor.fetch(GITHUB)
        self.assertEqual(monitor.urlopen.call_count, 3)

    def test_permanent_http_errors_not_retried(self):
        for url, code in ((GITHUB, 401), (GITHUB, 403), (GITHUB, 404), (OTHER, 403)):
            with self.subTest(url=url, code=code):
                monitor.urlopen.reset_mock()
                self.outcomes(http_error(code, {'X-RateLimit-Remaining': '12'},
                                         b'permission denied', url=url))
                with self.assertRaisesRegex(monitor.FetchError, '^HTTP {}$'.format(code)):
                    monitor.fetch(url)
                monitor.urlopen.assert_called_once()
        monitor.time.sleep.assert_not_called()

    def test_certificate_error_not_retried(self):
        self.outcomes(URLError(ssl.SSLCertVerificationError(TOKEN)))
        with self.assertRaisesRegex(monitor.FetchError, 'SSLCertVerificationError'):
            monitor.fetch(GITHUB)
        monitor.urlopen.assert_called_once()
        monitor.time.sleep.assert_not_called()

    def test_report_redacts_token_in_lookup_error(self):
        entry = {'name': 'fixture', 'provider': 'github-release'}
        with patch.object(monitor, 'declared', return_value='1.0.0'), \
                patch.object(monitor, 'latest', side_effect=ValueError(TOKEN)):
            line, candidate, failure = monitor.report(entry)
        self.assertIn('[REDACTED]', line)
        self.assertNotIn(TOKEN, line)
        self.assertFalse(candidate)
        self.assertEqual(failure, 'fixture')


class ReportingTests(unittest.TestCase):
    def test_public_check_preserves_candidate_current_skipped_and_unknown(self):
        entries = [{'name': name, 'provider': 'github-release'}
                   for name in ('new', 'current', 'unknown', 'private')]
        entries[-1]['private_checkout'] = True

        def available(entry):
            if entry['name'] == 'unknown':
                raise monitor.FetchError('HTTP 403')
            if entry['name'] == 'private':
                self.fail('private entry must not be queried')
            return '2.0.0' if entry['name'] == 'new' else '1.0.0'

        with tempfile.TemporaryDirectory() as directory:
            manifest = Path(directory) / 'sources.json'
            manifest.write_text(json.dumps({'schema_version': 1, 'entries': entries}))
            output = io.StringIO()
            with patch.object(monitor, 'SOURCE_MANIFEST', manifest), \
                    patch.object(monitor, 'declared', return_value='1.0.0'), \
                    patch.object(monitor, 'latest', side_effect=available), \
                    patch.object(sys, 'argv', ['release_candidates.py', '--public-only']), \
                    contextlib.redirect_stdout(output):
                self.assertEqual(monitor.main(), 1)
        report = output.getvalue()
        self.assertIn('private skipped', report)
        self.assertIn('unknown', report)
        self.assertIn('lookup failed: HTTP 403', report)
        self.assertIn('1 update candidate(s); 1 failed lookup(s).', report)
        self.assertIn('unknown status', report)


if __name__ == '__main__':
    unittest.main()
