"""User-local fnm and Node.js reconciliation, compatible with Python 3.8."""
import argparse
import datetime
import hashlib
import json
import os
from pathlib import Path, PurePosixPath
import platform
import re
import shutil
import subprocess
import tempfile
import urllib.request
import zipfile

ROOT = Path(__file__).resolve().parents[1]


def load_policy(path):
    policy = json.loads(path.read_text())
    if policy.get('platform') != 'linux-x86_64':
        raise ValueError('Only the reviewed Linux x86_64 profile is supported')
    fnm = policy['fnm']
    if not re.fullmatch(r'\d+\.\d+\.\d+', fnm['version']):
        raise ValueError('An explicit fnm version is required')
    if not re.fullmatch('[a-f0-9]{64}', fnm['sha256']):
        raise ValueError('An fnm archive SHA-256 is required')
    expected_url = 'https://github.com/Schniz/fnm/releases/download/v{}/fnm-linux.zip'.format(fnm['version'])
    if fnm['url'] != expected_url:
        raise ValueError('The fnm archive must use the reviewed official release URL')
    for value in [fnm['data_relative_path'], fnm['bin_relative_path'], policy['node']['data_relative_path']]:
        path_value = PurePosixPath(value)
        if path_value.is_absolute() or '..' in path_value.parts:
            raise ValueError('Managed paths must remain inside the user data directories')
    versions = policy['node']['project_versions']
    if not versions or len(versions) != len(set(versions)) or any(
            not re.fullmatch(r'\d+\.\d+\.\d+', version) for version in versions):
        raise ValueError('Declare unique exact Node.js project versions')
    if not re.fullmatch(r'\d+\.\d+\.\d+', policy['node']['default']):
        raise ValueError('Pin the reviewed latest LTS release as the default')
    pnpm = policy['pnpm']
    if not re.fullmatch(r'\d+\.\d+\.\d+', pnpm['version']):
        raise ValueError('An explicit pnpm version is required')
    for value in [pnpm['data_relative_path']]:
        path_value = PurePosixPath(value)
        if path_value.is_absolute() or '..' in path_value.parts:
            raise ValueError('Managed paths must remain inside the user data directories')
    runtime_path = PurePosixPath(pnpm['runtime_relative_path'])
    if runtime_path.is_absolute() or '..' in runtime_path.parts:
        raise ValueError('Managed pnpm runtime path must remain inside the user data directory')
    for group in policy['global_package_groups']:
        if not group:
            raise ValueError('Global package groups must not be empty')
        for package in group:
            if not package.get('name') or not re.fullmatch(r'\d+\.\d+\.\d+', package['version']):
                raise ValueError('Each global Node CLI must have an exact package version')
            if any(not re.fullmatch(r'[@a-zA-Z0-9._/-]+', name)
                   for name in package.get('allow_builds', [])):
                raise ValueError('Build script approvals must name explicit npm packages')
    return policy


def command(args, env=None, check=True, capture=True):
    options = {'env': env, 'text': True}
    if capture:
        options.update(stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    result = subprocess.run([str(arg) for arg in args], **options)
    if check and result.returncode:
        detail = '\n'.join(part[-4000:] for part in (result.stderr, result.stdout) if part) if capture else ''
        raise RuntimeError('{} failed{}'.format(Path(str(args[0])).name,
                                                ':\n' + detail if detail else ''))
    return result


class NodeTools:
    def __init__(self, policy, home=None, data=None):
        self.policy = policy
        self.home = Path.home() if home is None else Path(home)
        self.data = Path(os.environ.get('XDG_DATA_HOME', str(self.home / '.local/share'))) if data is None else Path(data)
        self.fnm_dir = self.data / policy['node']['data_relative_path']
        # Keep immutable, versioned runtimes so a failed upgrade never removes
        # the executable behind the currently published command.
        self.fnm_runtime = self.data / policy['fnm']['data_relative_path'] / ('v' + policy['fnm']['version'])
        self.fnm_binary = self.fnm_runtime / 'fnm'
        self.fnm_link = self.home / policy['fnm']['bin_relative_path']
        self.pnpm_home = self.data / policy['pnpm']['data_relative_path']
        self.pnpm_binary = self.pnpm_home / 'bin/pnpm'
        self.pnpm_runtime = (self.data / policy['pnpm']['runtime_relative_path'] /
                             policy['pnpm']['version'])
        self.backups = self.data / 'laptop-tools/backups'

    def fnm_env(self):
        return {**os.environ, 'FNM_DIR': str(self.fnm_dir)}

    def pnpm_env(self):
        env = {**self.fnm_env(), 'PNPM_HOME': str(self.pnpm_home), 'PNPM_NO_MODIFY_PATH': '1'}
        env['PATH'] = str(self.pnpm_home / 'bin') + os.pathsep + env.get('PATH', '')
        return env

    def pnpm_version(self, path=None):
        path = self.pnpm_binary if path is None else Path(path)
        if not path.is_file():
            return None
        result = command([path, '--version'], env=self.pnpm_env(), check=False)
        return result.stdout.strip() if result.returncode == 0 else None

    def global_package_inventory(self):
        result = command([self.pnpm_binary, 'list', '--global', '--depth=-1', '--json'],
                         env=self.pnpm_env(), check=False)
        if result.returncode:
            return {}
        try:
            records = json.loads(result.stdout)
        except ValueError:
            return {}
        packages = {}
        for record in records:
            for name, details in record.get('dependencies', {}).items():
                packages[name] = details.get('version')
        return packages

    def global_packages(self):
        return [package for group in self.policy['global_package_groups'] for package in group]

    def package_group_is_installed(self, group, inventory):
        for package in group:
            if inventory.get(package['name']) != package['version']:
                return False
            for name in package['commands']:
                command_path = self.pnpm_home / 'bin' / name
                try:
                    target = command_path.resolve(strict=True)
                except (FileNotFoundError, OSError, RuntimeError):
                    return False
                if not target.is_file() or not os.access(str(target), os.X_OK):
                    return False
        return True

    def package_spec(self, package):
        return package.get('spec', '{}@{}'.format(package['name'], package['version']))

    def fnm_version(self, path=None):
        path = self.fnm_binary if path is None else Path(path)
        if not path.is_file():
            return None
        result = command([path, '--version'], check=False)
        if result.returncode:
            return None
        match = re.search(r'\b(\d+\.\d+\.\d+)\b', result.stdout)
        return match.group(1) if match else None

    def backup(self, path):
        path = Path(path)
        if not path.exists() and not path.is_symlink():
            return None
        self.backups.mkdir(parents=True, exist_ok=True)
        stamp = datetime.datetime.now().strftime('%Y%m%d-%H%M%S-%f')
        target = self.backups / '{}-{}'.format(path.name, stamp)
        os.replace(str(path), str(target))
        return target

    def backup_copy(self, path):
        """Preserve a published executable without taking it out of service."""
        path = Path(path)
        if not path.exists() and not path.is_symlink():
            return None
        self.backups.mkdir(parents=True, exist_ok=True)
        stamp = datetime.datetime.now().strftime('%Y%m%d-%H%M%S-%f')
        target = self.backups / '{}-{}'.format(path.name, stamp)
        if path.is_symlink():
            target.symlink_to(os.readlink(str(path)))
        else:
            shutil.copy2(str(path), str(target))
        return target

    def manager_is_published(self):
        return self.fnm_link.is_symlink() and self.fnm_link.resolve() == self.fnm_binary.resolve()

    def installed_node(self, version):
        if self.fnm_version() != self.policy['fnm']['version']:
            return False
        result = command([self.fnm_link, 'exec', '--using', version, 'node', '--version'],
                         env=self.fnm_env(), check=False)
        return result.returncode == 0 and result.stdout.strip().lstrip('v') == version

    def default_is_set(self):
        if self.fnm_version() != self.policy['fnm']['version']:
            return False
        result = command([self.fnm_link, 'ls'], env=self.fnm_env(), check=False)
        if result.returncode:
            return False
        expected = 'v' + self.policy['node']['default']
        return any(expected in line and 'default' in line for line in result.stdout.splitlines())

    def audit(self):
        changes = []
        if self.fnm_version() != self.policy['fnm']['version']:
            changes.append('install fnm {}'.format(self.policy['fnm']['version']))
        if not self.manager_is_published():
            changes.append('publish fnm command (preserve any existing entry)')
        if self.fnm_version() == self.policy['fnm']['version'] and self.manager_is_published():
            for version in self.policy['node']['project_versions']:
                if not self.installed_node(version):
                    changes.append('install Node.js {}'.format(version))
            if not self.installed_node(self.policy['node']['default']):
                changes.append('install latest Node.js LTS and set it as default')
            elif not self.default_is_set():
                changes.append('set latest Node.js LTS as default')
        elif self.fnm_version() != self.policy['fnm']['version']:
            for version in self.policy['node']['project_versions']:
                changes.append('install Node.js {}'.format(version))
            changes.append('install latest Node.js LTS and set it as default')
        if self.pnpm_version() != self.policy['pnpm']['version']:
            changes.append('install standalone pnpm {}'.format(self.policy['pnpm']['version']))
        if self.pnpm_version() == self.policy['pnpm']['version']:
            inventory = self.global_package_inventory()
            missing = [package['name'] for group in self.policy['global_package_groups']
                       if not self.package_group_is_installed(group, inventory) for package in group]
            if missing:
                changes.append('install declared global Node CLI tools with pnpm: {}'.format(', '.join(missing)))
        else:
            changes.append('install declared global Node CLI tools with pnpm')
        return {'changed': bool(changes), 'changes': changes,
                'fnm': str(self.fnm_link), 'fnm_dir': str(self.fnm_dir),
                'pnpm': str(self.pnpm_binary), 'pnpm_home': str(self.pnpm_home),
                'global_tools': [package['name'] for package in self.global_packages()],
                'project_versions': self.policy['node']['project_versions'],
                'default': self.policy['node']['default']}

    def install_fnm(self):
        if self.fnm_version() != self.policy['fnm']['version']:
            self.fnm_runtime.parent.mkdir(parents=True, exist_ok=True)
            with tempfile.TemporaryDirectory(prefix='.fnm-stage-', dir=str(self.fnm_runtime.parent)) as stage_name:
                stage = Path(stage_name)
                archive = stage / 'fnm-linux.zip'
                request = urllib.request.Request(self.policy['fnm']['url'], headers={'User-Agent': 'dotfiles-node-bootstrap'})
                with urllib.request.urlopen(request, timeout=60) as response, archive.open('wb') as output:
                    while True:
                        chunk = response.read(1024 * 1024)
                        if not chunk:
                            break
                        output.write(chunk)
                digest = hashlib.sha256(archive.read_bytes()).hexdigest()
                if digest != self.policy['fnm']['sha256']:
                    raise ValueError('fnm archive checksum mismatch; nothing installed')
                with zipfile.ZipFile(str(archive)) as bundle:
                    names = bundle.namelist()
                    if names != ['fnm']:
                        raise ValueError('Unexpected fnm archive contents')
                    candidate = stage / 'fnm'
                    with bundle.open('fnm') as source, candidate.open('wb') as output:
                        while True:
                            chunk = source.read(1024 * 1024)
                            if not chunk:
                                break
                            output.write(chunk)
                candidate.chmod(0o755)
                if self.fnm_version(candidate) != self.policy['fnm']['version']:
                    raise ValueError('Downloaded fnm version did not match the declaration')
                staged_runtime = stage / ('v' + self.policy['fnm']['version'])
                staged_runtime.mkdir()
                os.replace(str(candidate), str(staged_runtime / 'fnm'))
                if self.fnm_runtime.exists():
                    raise RuntimeError('Versioned fnm runtime path already exists; inspect it before replacing')
                os.replace(str(staged_runtime), str(self.fnm_runtime))
        self.fnm_link.parent.mkdir(parents=True, exist_ok=True)
        if not self.manager_is_published():
            temporary_link = self.fnm_link.with_name('.' + self.fnm_link.name + '.new-' + str(os.getpid()))
            if self.fnm_link.is_symlink():
                temporary_link.symlink_to(self.fnm_binary)
                os.replace(str(temporary_link), str(self.fnm_link))
            else:
                if self.fnm_link.exists():
                    self.backup(self.fnm_link)
                temporary_link.symlink_to(self.fnm_binary)
                os.replace(str(temporary_link), str(self.fnm_link))

    def download(self, url, target):
        request = urllib.request.Request(url, headers={'User-Agent': 'dotfiles-node-bootstrap'})
        with urllib.request.urlopen(request, timeout=60) as response, target.open('wb') as output:
            while True:
                chunk = response.read(1024 * 1024)
                if not chunk:
                    break
                output.write(chunk)

    def install_pnpm(self):
        if self.pnpm_version() == self.policy['pnpm']['version']:
            return
        if self.pnpm_runtime.exists():
            staged = self.pnpm_runtime / 'bin/pnpm'
            if not staged.is_file() or not os.access(str(staged), os.X_OK):
                raise RuntimeError('Versioned pnpm runtime exists but is not executable; inspect it manually')
            staged_version = command([staged, '--version'], check=False)
            if staged_version.returncode or staged_version.stdout.strip() != self.policy['pnpm']['version']:
                raise RuntimeError('Versioned pnpm runtime does not match the declaration; inspect it manually')
            self.publish_pnpm(staged)
            return
        gpg = shutil.which('gpg')
        if not gpg:
            raise RuntimeError('gpg is required to verify the official pnpm installer')
        # Stage beside the final runtime. /tmp may be a separate filesystem,
        # where rename/replace cannot atomically publish the completed tree.
        self.pnpm_runtime.parent.mkdir(parents=True, exist_ok=True)
        with tempfile.TemporaryDirectory(prefix='.pnpm-installer-',
                                         dir=str(self.pnpm_runtime.parent)) as temporary:
            stage = Path(temporary)
            installer = stage / 'install.sh'
            checksums = stage / 'SHASUMS256.txt'
            signature = stage / 'SHASUMS256.txt.sig'
            key = stage / 'pnpm-release.asc'
            self.download(self.policy['pnpm']['install_script'], installer)
            self.download(self.policy['pnpm']['checksums_url'], checksums)
            self.download(self.policy['pnpm']['signature_url'], signature)
            self.download(self.policy['pnpm']['key_url'], key)
            gpg_home = stage / 'gnupg'
            gpg_home.mkdir(mode=0o700)
            imported = command([gpg, '--homedir', gpg_home, '--batch', '--import', key], check=False)
            if imported.returncode:
                raise RuntimeError('Could not import the pnpm release signing key')
            listed = command([gpg, '--homedir', gpg_home, '--batch', '--with-colons', '--fingerprint'], check=False)
            if listed.returncode or self.policy['pnpm']['key_fingerprint'] not in listed.stdout:
                raise RuntimeError('Imported pnpm signing key fingerprint did not match the pinned key')
            verified = command([gpg, '--homedir', gpg_home, '--batch', '--verify', signature, checksums], check=False)
            if verified.returncode:
                raise RuntimeError('pnpm installer checksum signature verification failed')
            expected = None
            for line in checksums.read_text().splitlines():
                fields = line.split()
                if len(fields) == 2 and fields[1].lstrip('*') == 'install.sh':
                    expected = fields[0]
                    break
            if not expected or hashlib.sha256(installer.read_bytes()).hexdigest() != expected:
                raise RuntimeError('pnpm installer checksum verification failed')
            staged_home = stage / 'pnpm-home'
            env = {**os.environ, 'PNPM_HOME': str(staged_home),
                   'PNPM_VERSION': self.policy['pnpm']['version'], 'PNPM_NO_MODIFY_PATH': '1'}
            result = subprocess.run(['sh', str(installer)], env=env, text=True,
                                    stdout=subprocess.PIPE, stderr=subprocess.PIPE)
            if result.returncode:
                detail = '\n'.join(part[-4000:] for part in (result.stderr, result.stdout) if part)
                raise RuntimeError('pnpm installer failed:\n{}'.format(detail))
            staged_binary = staged_home / 'bin/pnpm'
            if not staged_binary.is_file() or not os.access(str(staged_binary), os.X_OK):
                raise RuntimeError('Verified pnpm installer did not create an executable bin/pnpm')
            staged_version = command([staged_binary, '--version'],
                                     env={**os.environ, 'PNPM_HOME': str(staged_home)},
                                     check=False)
            if staged_version.returncode or staged_version.stdout.strip() != self.policy['pnpm']['version']:
                raise RuntimeError('Staged pnpm version did not match the declaration')
            if self.pnpm_runtime.exists():
                raise RuntimeError('Versioned pnpm runtime already exists; inspect it before replacing')
            os.replace(str(staged_home), str(self.pnpm_runtime))
            self.publish_pnpm(self.pnpm_runtime / 'bin/pnpm')
        if self.pnpm_version() != self.policy['pnpm']['version']:
            raise RuntimeError('Installed pnpm version did not match the declaration')

    def publish_pnpm(self, runtime_binary):
        self.pnpm_home.mkdir(parents=True, exist_ok=True)
        self.pnpm_binary.parent.mkdir(parents=True, exist_ok=True)
        if self.pnpm_binary.is_dir() and not self.pnpm_binary.is_symlink():
            raise RuntimeError('pnpm command path is a directory; refusing to replace it')
        if self.pnpm_binary.is_symlink() and self.pnpm_binary.resolve() == Path(runtime_binary).resolve():
            return
        self.backup_copy(self.pnpm_binary)
        temporary_link = self.pnpm_binary.with_name('.pnpm.new-' + str(os.getpid()))
        temporary_link.symlink_to(runtime_binary)
        os.replace(str(temporary_link), str(self.pnpm_binary))

    def install_global_packages(self):
        version = self.policy['node']['default']
        node_bin = self.fnm_dir / 'node-versions' / ('v' + version) / 'installation/bin'
        if not (node_bin / 'node').is_file():
            raise RuntimeError('The declared default Node.js runtime is not installed')
        env = self.pnpm_env()
        env['PATH'] = str(node_bin) + os.pathsep + env['PATH']
        inventory = self.global_package_inventory()
        for group in self.policy['global_package_groups']:
            if self.package_group_is_installed(group, inventory):
                continue
            for package in group:
                for name in package['commands']:
                    path = self.pnpm_home / 'bin' / name
                    if path.exists() or path.is_symlink():
                        try:
                            managed_link = self.pnpm_home.resolve() in path.resolve().parents
                        except OSError:
                            managed_link = False
                        if not path.is_symlink() or not managed_link or not path.exists():
                            self.backup(path)
            specs = ','.join(self.package_spec(package) for package in group)
            approvals = sorted({name for package in group for name in package.get('allow_builds', [])})
            allow_build = ['--allow-build={}'.format(name) for name in approvals]
            command([self.pnpm_binary, 'add', '--global', *allow_build, specs],
                    env=env, capture=False)
            inventory = self.global_package_inventory()

    def apply(self):
        before = self.audit()
        self.install_fnm()
        for version in self.policy['node']['project_versions']:
            command([self.fnm_link, 'install', version], env=self.fnm_env())
        command([self.fnm_link, 'install', self.policy['node']['default']], env=self.fnm_env())
        command([self.fnm_link, 'default', self.policy['node']['default']], env=self.fnm_env())
        self.install_pnpm()
        self.install_global_packages()
        after = self.audit()
        if after['changes']:
            raise ValueError('Node tooling did not converge: ' + ', '.join(after['changes']))
        return {**after, 'changed': before['changed'], 'applied': before['changes']}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    modes = parser.add_mutually_exclusive_group()
    modes.add_argument('--apply', action='store_true', help='download and install the declared Node tooling')
    args = parser.parse_args()
    try:
        if os.geteuid() == 0:
            raise ValueError('Run as the laptop user, not root or sudo')
        if platform.system() != 'Linux' or platform.machine() != 'x86_64':
            raise ValueError('Only the reviewed Linux x86_64 profile is supported')
        tools = NodeTools(load_policy(ROOT / 'config/node-tools.json'))
        report = tools.apply() if args.apply else tools.audit()
        print(json.dumps(report, indent=2))
    except (ValueError, RuntimeError, OSError, zipfile.BadZipFile) as error:
        parser.exit(1, str(error) + '\n')


if __name__ == '__main__':
    main()
