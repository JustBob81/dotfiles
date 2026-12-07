"""Install pinned standalone developer CLI binaries without altering user files."""
import argparse
import hashlib
import json
import os
from pathlib import Path, PurePosixPath
import platform
import shutil
import subprocess
import tarfile
import tempfile
import urllib.error
import urllib.request
import zipfile

ROOT = Path(__file__).resolve().parents[1]


def file_digest(path):
    digest = hashlib.sha256()
    with path.open('rb') as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b''):
            digest.update(block)
    return digest.hexdigest()


def load_policy(path):
    policy = json.loads(path.read_text())
    if policy.get('platform') != 'linux-x86_64':
        raise ValueError('Only the reviewed Linux x86_64 developer-tool profile is supported')
    if set(policy.get('tools', {})) != {'ast-grep', 'watchexec', 'actionlint'}:
        raise ValueError('Declare exactly the reviewed ast-grep, watchexec, and actionlint tools')
    expected = {
        'ast-grep': lambda version: 'https://github.com/ast-grep/ast-grep/releases/download/{0}/app-x86_64-unknown-linux-gnu.zip'.format(version),
        'watchexec': lambda version: 'https://github.com/watchexec/watchexec/releases/download/v{0}/watchexec-{0}-x86_64-unknown-linux-musl.tar.xz'.format(version),
        'actionlint': lambda version: 'https://github.com/rhysd/actionlint/releases/download/v{0}/actionlint_{0}_linux_amd64.tar.gz'.format(version),
    }
    for name, entry in policy['tools'].items():
        if (entry.get('group') != ('validation' if name == 'actionlint' else 'developer') or
                not entry.get('version') or
                entry.get('url') != expected[name](entry['version']) or
                entry.get('archive') not in ('zip', 'tar.xz', 'tar.gz') or
                PurePosixPath(entry.get('member', '')).name != entry.get('member') or
                not entry.get('sha256') or len(entry['sha256']) != 64 or
                any(char not in '0123456789abcdef' for char in entry['sha256'])):
            raise ValueError('Incomplete or unreviewed release declaration for ' + name)
    return policy


class DeveloperTools:
    def __init__(self, policy, home=None, data_home=None):
        self.policy = policy['tools']
        self.home = Path.home() if home is None else Path(home)
        self.data_home = Path(os.environ.get('XDG_DATA_HOME', str(self.home / '.local/share'))) if data_home is None else Path(data_home)
        self.install_root = self.data_home / 'dotfiles-tools' / 'developer-tools'
        self.bin_dir = self.home / '.local/bin'

    def groups(self, names):
        return {name: entry for name, entry in self.policy.items()
                if entry['group'] in names}

    def binary_path(self, name, entry):
        return self.install_root / name / entry['version'] / 'bin' / name

    def probe_version(self, name, path):
        argument = '-version' if name == 'actionlint' else '--version'
        result = subprocess.run([str(path), argument], text=True, stdout=subprocess.PIPE,
                                stderr=subprocess.STDOUT, timeout=15)
        return result.stdout.strip() if result.returncode == 0 else None

    def audit(self, selected):
        changes, conflicts, external_tools = [], [], []
        for name, entry in selected.items():
            payload = self.binary_path(name, entry)
            published = self.bin_dir / name
            external_satisfied = False
            if published.exists() or published.is_symlink():
                if published.is_symlink():
                    try:
                        resolved = published.resolve(strict=True)
                    except (FileNotFoundError, OSError, RuntimeError):
                        conflicts.append('Broken command link exists at {}; preserved'.format(published))
                        continue
                    try:
                        resolved.relative_to(self.install_root.resolve())
                    except ValueError:
                        current = self.probe_version(name, published)
                        if current and entry['version'] in current:
                            external_satisfied = True
                        else:
                            conflicts.append('User-managed command at {} does not match {} {}; preserved'.format(
                                published, name, entry['version']))
                else:
                    current = self.probe_version(name, published)
                    if current and entry['version'] in current:
                        external_satisfied = True
                    else:
                        conflicts.append('User-managed command at {} does not match {} {}; preserved'.format(
                            published, name, entry['version']))
            if external_satisfied:
                external_tools.append(name)
                continue

            if payload.exists():
                if payload.is_symlink() or not payload.is_file():
                    conflicts.append('Managed payload path is not a regular file: ' + str(payload))
                elif not os.access(str(payload), os.X_OK):
                    conflicts.append('Managed payload is not executable: ' + str(payload))
                else:
                    version = self.probe_version(name, payload)
                    if not version or entry['version'] not in version:
                        conflicts.append('Managed payload version mismatch for {}: {}'.format(name, version))
            else:
                changes.append('install {} {}'.format(name, entry['version']))

            if published.exists() or published.is_symlink():
                if published.is_symlink():
                    resolved = published.resolve(strict=True)
                    if resolved != payload.resolve():
                        changes.append('publish {} {}'.format(name, entry['version']))
                else:
                    conflicts.append('User-managed command exists at {}; preserved'.format(published))
            else:
                changes.append('publish {} {}'.format(name, entry['version']))
        return {'changed': bool(changes), 'changes': changes, 'conflicts': conflicts,
                'external_tools': external_tools,
                'install_root': str(self.install_root)}

    def extract_member(self, archive_path, entry, destination):
        matches = []
        if entry['archive'] == 'zip':
            with zipfile.ZipFile(archive_path) as archive:
                matches = [member for member in archive.infolist()
                           if not member.is_dir() and PurePosixPath(member.filename).name == entry['member']]
                if len(matches) != 1:
                    raise ValueError('Expected one {} executable in archive'.format(entry['member']))
                with archive.open(matches[0]) as source, destination.open('wb') as output:
                    shutil.copyfileobj(source, output)
        else:
            mode = 'r:xz' if entry['archive'] == 'tar.xz' else 'r:gz'
            with tarfile.open(archive_path, mode) as archive:
                matches = [member for member in archive.getmembers()
                           if member.isfile() and PurePosixPath(member.name).name == entry['member']]
                if len(matches) != 1:
                    raise ValueError('Expected one {} executable in archive'.format(entry['member']))
                with archive.extractfile(matches[0]) as source, destination.open('wb') as output:
                    shutil.copyfileobj(source, output)

    def install(self, name, entry):
        payload = self.binary_path(name, entry)
        payload.parent.mkdir(parents=True, exist_ok=True)
        with tempfile.TemporaryDirectory(dir=str(payload.parent), prefix='.install-') as directory:
            directory = Path(directory)
            archive_path = directory / 'release.archive'
            staged = directory / name
            request = urllib.request.Request(entry['url'], headers={'User-Agent': 'dotfiles-developer-tools'})
            try:
                response = urllib.request.urlopen(request, timeout=60)
            except urllib.error.HTTPError as error:
                raise ValueError('Download failed for {} {} from {}: HTTP {} {}'.format(
                    name, entry['version'], entry['url'], error.code, error.reason))
            except urllib.error.URLError as error:
                raise ValueError('Download failed for {} {} from {}: {}'.format(
                    name, entry['version'], entry['url'], error.reason))
            with response, archive_path.open('wb') as output:
                shutil.copyfileobj(response, output)
            if file_digest(archive_path) != entry['sha256']:
                raise ValueError('SHA-256 mismatch for downloaded {} release archive'.format(name))
            self.extract_member(archive_path, entry, staged)
            staged.chmod(0o755)
            version = self.probe_version(name, staged)
            if not version or entry['version'] not in version:
                raise ValueError('{} release did not report version {}'.format(name, entry['version']))
            if payload.exists():
                raise ValueError('Refusing to overwrite preserved managed payload: ' + str(payload))
            os.replace(str(staged), str(payload))

    def publish(self, name, entry):
        self.bin_dir.mkdir(parents=True, exist_ok=True)
        link = self.bin_dir / name
        payload = self.binary_path(name, entry)
        temporary = self.bin_dir / ('.' + name + '.dotfiles-new')
        if temporary.exists() or temporary.is_symlink():
            raise ValueError('Temporary link path already exists; preserved: ' + str(temporary))
        temporary.symlink_to(payload)
        os.replace(str(temporary), str(link))

    def apply(self, selected):
        before = self.audit(selected)
        if before['conflicts']:
            raise ValueError('\n'.join(before['conflicts']))
        if not before['changed']:
            return {'changed': False, 'changes': [], 'conflicts': [],
                    'external_tools': before['external_tools'],
                    'install_root': str(self.install_root)}
        external_tools = set(before['external_tools'])
        for name, entry in selected.items():
            if name in external_tools:
                continue
            payload = self.binary_path(name, entry)
            if not payload.exists():
                self.install(name, entry)
        for name, entry in selected.items():
            if name in external_tools:
                continue
            target = self.bin_dir / name
            if not target.is_symlink() or target.resolve() != self.binary_path(name, entry).resolve():
                self.publish(name, entry)
        after = self.audit(selected)
        if after['changed'] or after['conflicts']:
            raise ValueError('Developer tool provisioning did not converge: ' + json.dumps(after))
        return {'changed': True, 'changes': before['changes'], 'conflicts': [],
                'external_tools': before['external_tools'],
                'install_root': str(self.install_root)}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    modes = parser.add_mutually_exclusive_group()
    modes.add_argument('--apply', action='store_true', help='download and provision selected tools')
    modes.add_argument('--check', action='store_true', help='audit selected tools without downloading')
    parser.add_argument('--developer', action='store_true', help='select ast-grep and watchexec')
    parser.add_argument('--validation', action='store_true', help='select actionlint')
    args = parser.parse_args()
    if not args.developer and not args.validation:
        parser.error('select --developer and/or --validation')
    try:
        if os.geteuid() == 0:
            raise ValueError('Run as the laptop user, not root or sudo')
        if platform.system() != 'Linux' or platform.machine() != 'x86_64':
            raise ValueError('Only Linux x86_64 is currently reviewed')
        tools = DeveloperTools(load_policy(ROOT / 'config/developer-tools.json'))
        selected = tools.groups({group for group, flag in
                                 (('developer', args.developer), ('validation', args.validation)) if flag})
        report = tools.apply(selected) if args.apply else tools.audit(selected)
        print(json.dumps(report, indent=2))
        if report.get('conflicts'):
            return 1
        return 0
    except (ValueError, OSError, RuntimeError, subprocess.TimeoutExpired,
            urllib.error.URLError, tarfile.TarError, zipfile.BadZipFile) as error:
        parser.exit(1, str(error) + '\n')


if __name__ == '__main__':
    raise SystemExit(main())
