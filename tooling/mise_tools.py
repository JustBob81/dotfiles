"""Audit and provision the shared Mise runtime manager."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import platform
import re
import shutil
import subprocess
import tarfile
import tempfile
import urllib.request

ROOT = Path(__file__).resolve().parents[1]


def digest(path):
    value = hashlib.sha256()
    with path.open('rb') as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b''):
            value.update(chunk)
    return value.hexdigest()


def load_policy(path):
    policy = json.loads(path.read_text())
    if policy.get('platform') != 'linux-x86_64':
        raise ValueError('Only the reviewed Linux x86_64 Mise profile is supported')
    entry = policy.get('mise', {})
    if (not re.fullmatch(r'\d{4}\.\d+\.\d+', entry.get('version', '')) or
            entry.get('url') != 'https://github.com/jdx/mise/releases/download/v{0}/mise-v{0}-linux-x64.tar.gz'.format(entry.get('version')) or
            entry.get('archive_binary_names') != ['mise'] or
            not re.fullmatch('[a-f0-9]{64}', entry.get('binary_sha256', ''))):
        raise ValueError('Incomplete or unreviewed Mise release declaration')
    return policy


def version(path):
    result = subprocess.run([str(path), '--version'], text=True, capture_output=True, timeout=10)
    if result.returncode:
        return None
    found = re.search(r'\b(\d{4}\.\d+\.\d+)\b', result.stdout + result.stderr)
    return found.group(1) if found else None


class MiseTools:
    def __init__(self, policy, home=None):
        self.policy = policy['mise']
        self.home = Path.home() if home is None else Path(home)
        self.bin = self.home / '.local/bin'
        self.target = self.bin / 'mise'
        data = Path(os.environ.get('XDG_DATA_HOME', str(self.home / '.local/share')))
        self.executable = data / 'dotfiles-tools' / ('mise-' + self.policy['version']) / 'mise'

    def inspect(self):
        changes, conflicts = [], []
        if not self.target.exists() and not self.target.is_symlink():
            changes.append('install shared Mise ' + self.policy['version'])
        else:
            try:
                actual = version(self.target)
                actual_digest = digest(self.target.resolve()) if self.target.is_file() else None
                if actual != self.policy['version'] or actual_digest != self.policy['binary_sha256']:
                    conflicts.append('Existing ~/.local/bin/mise is user-managed or differs from the reviewed release; preserved')
            except (OSError, RuntimeError, subprocess.TimeoutExpired) as error:
                conflicts.append('Cannot verify existing ~/.local/bin/mise: ' + str(error))
        return {'changed': bool(changes), 'changes': changes, 'conflicts': conflicts,
                'mise': str(self.target), 'version': self.policy['version']}

    def apply(self):
        before = self.inspect()
        if before['conflicts']:
            raise ValueError('\n'.join(before['conflicts']))
        if not before['changes']:
            return before
        if self.executable.exists():
            if (version(self.executable) != self.policy['version'] or
                    digest(self.executable) != self.policy['binary_sha256']):
                raise ValueError('Existing managed Mise payload differs from policy; preserved')
        else:
            self.executable.parent.mkdir(parents=True, exist_ok=True)
            with tempfile.TemporaryDirectory(dir=str(self.executable.parent), prefix='.mise-') as directory:
                archive = Path(directory) / 'mise.tar.gz'
                staged = Path(directory) / 'mise'
                with urllib.request.urlopen(self.policy['url'], timeout=60) as response, archive.open('wb') as output:
                    shutil.copyfileobj(response, output)
                with tarfile.open(archive, 'r:gz') as package:
                    entries = [member for member in package.getmembers()
                               if member.isfile() and Path(member.name).name == 'mise']
                    if len(entries) != 1:
                        raise ValueError('Expected exactly one Mise executable in the release archive')
                    with package.extractfile(entries[0]) as source, staged.open('wb') as output:
                        shutil.copyfileobj(source, output)
                staged.chmod(0o755)
                if (digest(staged) != self.policy['binary_sha256'] or
                        version(staged) != self.policy['version']):
                    raise ValueError('Downloaded Mise executable failed version or SHA-256 verification')
                os.rename(str(staged), str(self.executable))
        if not self.target.parent.exists():
            self.target.parent.mkdir(parents=True)
        self.target.symlink_to(self.executable)
        after = self.inspect()
        if after['changes'] or after['conflicts']:
            raise ValueError('Mise provisioning did not converge: ' + json.dumps(after))
        return {'changed': True, **after}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--apply', action='store_true')
    args = parser.parse_args()
    try:
        if os.geteuid() == 0:
            raise ValueError('Run as the laptop user, not root or sudo')
        if platform.system() != 'Linux' or platform.machine() != 'x86_64':
            raise ValueError('Only Linux x86_64 is currently reviewed')
        tools = MiseTools(load_policy(ROOT / 'config/mise-tools.json'))
        report = tools.apply() if args.apply else tools.inspect()
        print(json.dumps(report, indent=2))
    except (ValueError, OSError, RuntimeError, subprocess.TimeoutExpired) as error:
        parser.exit(1, str(error) + '\n')


if __name__ == '__main__':
    main()
