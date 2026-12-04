"""Offline regression tests for user-local Node tooling reconciliation."""
import hashlib
from pathlib import Path
import tempfile
import unittest
from unittest import mock

import node_tools
from node_tools import NodeTools, load_policy


class NodeToolsTests(unittest.TestCase):
    def make_tools(self, root):
        policy = load_policy(node_tools.ROOT / 'config/node-tools.json')
        return NodeTools(policy, home=root, data=root / '.local/share')

    def test_failed_fnm_download_keeps_published_runtime_and_launcher(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            tools = self.make_tools(root)
            previous = root / 'previous/fnm'
            previous.parent.mkdir()
            previous.write_text('#!/bin/sh\necho old\n')
            previous.chmod(0o755)
            tools.fnm_link.parent.mkdir(parents=True)
            tools.fnm_link.symlink_to(previous)

            with mock.patch.object(node_tools.urllib.request, 'urlopen',
                                   side_effect=OSError('network unavailable')):
                with self.assertRaisesRegex(OSError, 'network unavailable'):
                    tools.install_fnm()

            self.assertEqual(tools.fnm_link.resolve(), previous.resolve())
            self.assertEqual(previous.read_text(), '#!/bin/sh\necho old\n')
            self.assertFalse(tools.backups.exists())

    def test_failed_pnpm_install_keeps_existing_binary(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            tools = self.make_tools(root)
            tools.pnpm_binary.parent.mkdir(parents=True)
            tools.pnpm_binary.write_text('#!/bin/sh\necho old-pnpm\n')
            tools.pnpm_binary.chmod(0o755)

            def download(_url, target):
                target = Path(target)
                if target.name == 'install.sh':
                    target.write_text('#!/bin/sh\nexit 7\n')
                elif target.name == 'SHASUMS256.txt':
                    digest = hashlib.sha256(b'#!/bin/sh\nexit 7\n').hexdigest()
                    target.write_text('{}  install.sh\n'.format(digest))
                else:
                    target.write_text('fixture')

            tools.download = download
            def fake_command(args, **_kwargs):
                if '--with-colons' in args:
                    return node_tools.subprocess.CompletedProcess(args, 0, stdout=tools.policy['pnpm']['key_fingerprint'], stderr='')
                return node_tools.subprocess.CompletedProcess(args, 0, stdout='', stderr='')

            with mock.patch.object(node_tools.shutil, 'which', return_value='/usr/bin/gpg'), \
                    mock.patch.object(node_tools, 'command', side_effect=fake_command):
                with self.assertRaisesRegex(RuntimeError, 'pnpm installer failed'):
                    tools.install_pnpm()

            self.assertEqual(tools.pnpm_binary.read_text(), '#!/bin/sh\necho old-pnpm\n')
            self.assertFalse(tools.backups.exists())

    def test_dangling_command_shim_is_not_considered_installed(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            tools = self.make_tools(root)
            shim = tools.pnpm_home / 'bin/eslint'
            shim.parent.mkdir(parents=True)
            shim.symlink_to(tools.pnpm_home / 'missing/eslint')
            group = [{'name': 'eslint', 'version': '8.12.0', 'commands': ['eslint']}]

            self.assertFalse(tools.package_group_is_installed(group, {'eslint': '8.12.0'}))

    def test_dangling_managed_shim_is_backed_up_before_reinstall(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            tools = self.make_tools(root)
            shim = tools.pnpm_home / 'bin/eslint'
            shim.parent.mkdir(parents=True)
            shim.symlink_to(tools.pnpm_home / 'missing/eslint')
            group = [{'name': 'eslint', 'version': '8.12.0', 'commands': ['eslint']}]
            tools.policy['global_package_groups'] = [group]
            tools.global_package_inventory = lambda: {}
            node = (tools.fnm_dir / 'node-versions' /
                    ('v' + tools.policy['node']['default']) / 'installation/bin/node')
            node.parent.mkdir(parents=True)
            node.write_text('#!/bin/sh\nexit 0\n')
            node.chmod(0o755)

            def fake_install(_args, **_kwargs):
                target = tools.pnpm_home / 'global/eslint/bin/eslint'
                target.parent.mkdir(parents=True)
                target.write_text('#!/bin/sh\nexit 0\n')
                target.chmod(0o755)
                if shim.exists() or shim.is_symlink():
                    shim.unlink()
                shim.symlink_to(target)

            with mock.patch.object(node_tools, 'command', side_effect=fake_install):
                tools.install_global_packages()

            self.assertTrue(shim.resolve(strict=True).is_file())
            self.assertTrue(tools.backups.exists())
            self.assertEqual(len(list(tools.backups.iterdir())), 1)

    def test_apply_reports_changes_on_first_run_and_none_on_repeat(self):
        with tempfile.TemporaryDirectory() as temporary:
            tools = self.make_tools(Path(temporary))
            reports = [
                {'changed': True, 'changes': ['install fnm'], 'fnm': 'link'},
                {'changed': False, 'changes': [], 'fnm': 'link'},
                {'changed': False, 'changes': [], 'fnm': 'link'},
                {'changed': False, 'changes': [], 'fnm': 'link'},
            ]
            tools.audit = lambda: reports.pop(0)
            tools.install_fnm = lambda: None
            tools.install_pnpm = lambda: None
            tools.installed_node = lambda _version: True
            def fake_command(*_args, **_kwargs):
                return node_tools.subprocess.CompletedProcess([], 0, stdout='', stderr='')
            with mock.patch.object(node_tools, 'command', side_effect=fake_command), \
                    mock.patch.object(tools, 'install_global_packages'):
                first = tools.apply()
                second = tools.apply()

            self.assertTrue(first['changed'])
            self.assertEqual(first['applied'], ['install fnm'])
            self.assertFalse(second['changed'])
            self.assertEqual(second['applied'], [])


if __name__ == '__main__':
    unittest.main()
