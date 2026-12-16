"""Offline behavioral checks; Ansible runtime validation remains a separate gate."""
import json
import os
from pathlib import Path
import re
import subprocess
import shutil
import tempfile
import unittest

import yaml

ROOT = Path(__file__).resolve().parents[2]


class FoundationTests(unittest.TestCase):
    def run_wrapper(self, *arguments):
        with tempfile.TemporaryDirectory() as directory:
            self.wrapper_root = Path(directory) / 'project'
            (self.wrapper_root / 'ansible').mkdir(parents=True)
            (self.wrapper_root / '.hatch/bin').mkdir(parents=True)
            shutil.copy(ROOT / 'ansible/run', self.wrapper_root / 'ansible/run')
            executable = self.wrapper_root / '.hatch/bin/ansible-playbook'
            executable.write_text('#!/usr/bin/python3\nimport json, os, sys\n'
                                  'print(json.dumps({"args": sys.argv[1:], '
                                  '"config": os.environ.get("ANSIBLE_CONFIG")}))\n')
            executable.chmod(0o755)
            return subprocess.run([str(self.wrapper_root / 'ansible/run'), *arguments],
                                  env={**os.environ, 'PATH': directory + ':' + os.environ['PATH']},
                                  capture_output=True, text=True, cwd='/tmp')

    def test_idrive_is_explicit(self):
        for mode in ('--check', '--apply'):
            result = self.run_wrapper(mode, '--provision-idrive')
            self.assertEqual(result.returncode, 0, result.stderr)
            args = json.loads(result.stdout)['args']
            self.assertEqual('--check' in args, mode == '--check')
            self.assertTrue(json.loads(args[-1])['laptop_manage_idrive'])
        self.assertEqual(self.run_wrapper('--provision-idrive-invalid').returncode, 2)

    def test_idrive_acl_policy_is_shared_by_both_profiles(self):
        for profile in ('laptop', 'resolute'):
            play = yaml.safe_load((ROOT / 'ansible' / (profile + '.yml')).read_text())[0]
            self.assertIn('idrive_tools', [role['role'] for role in play['roles']])
        tasks = ROOT / 'ansible/roles/idrive_tools/tasks'
        include = next(task for task in yaml.safe_load((tasks / 'main.yml').read_text())
                       if task.get('ansible.builtin.import_tasks') == 'acl.yml')
        self.assertIn('laptop_manage_idrive', include['when'])
        self.assertIn('idrive_acl', include['tags'])
        self.assertTrue(yaml.safe_load((tasks / 'acl.yml').read_text()))
        names = json.loads((ROOT / 'config/idrive-acl-roots.json').read_text())
        self.assertEqual(len(names), len(set(names)))
        self.assertTrue(names)
        for name in names:
            self.assertRegex(name, r'^[A-Za-z0-9][A-Za-z0-9_ ]*$')
            self.assertNotEqual(name, 'IDriveACLs')
        links = yaml.safe_load((ROOT / 'install.conf.yaml').read_text())[-1]['link']
        for suffix in ('timer', 'service'):
            path = 'config/systemd/user/idrive-acl@.' + suffix
            self.assertEqual(links['~/.' + path]['path'], path)
            self.assertTrue((ROOT / path).is_file())

    def test_preview_is_default_even_from_another_directory(self):
        result = self.run_wrapper()
        self.assertEqual(result.returncode, 0, result.stderr)
        call = json.loads(result.stdout)
        self.assertIn('--check', call['args'])
        self.assertIn('--diff', call['args'])
        self.assertEqual(call['config'], str(self.wrapper_root / 'ansible/ansible.cfg'))
        self.assertEqual(json.loads(call['args'][-1]), {'laptop_manage_packages': False, 'laptop_manage_shared_tools': False, 'laptop_manage_emacs': False, 'laptop_manage_mise': False, 'laptop_manage_lastpass_extension': False, 'laptop_manage_idrive': False})

    def test_application_requires_explicit_mode(self):
        result = self.run_wrapper('--apply')
        self.assertEqual(result.returncode, 0, result.stderr)
        args = json.loads(result.stdout)['args']
        self.assertNotIn('--check', args)
        self.assertIn('--ask-become-pass', args)
        self.assertEqual(json.loads(args[-1]), {'laptop_manage_packages': False, 'laptop_manage_shared_tools': False, 'laptop_manage_emacs': False, 'laptop_manage_mise': False, 'laptop_manage_lastpass_extension': False, 'laptop_manage_idrive': False})

    def test_package_management_is_explicit(self):
        result = self.run_wrapper('--check', '--install-packages')
        self.assertEqual(result.returncode, 0, result.stderr)
        args = json.loads(result.stdout)['args']
        self.assertIn('--check', args)
        self.assertEqual(json.loads(args[-1]), {'laptop_manage_packages': True, 'laptop_manage_shared_tools': False, 'laptop_manage_emacs': False, 'laptop_manage_mise': False, 'laptop_manage_lastpass_extension': False, 'laptop_manage_idrive': False})

    def test_shared_tool_provisioning_requires_explicit_flag(self):
        result = self.run_wrapper('--check', '--provision-tools')
        self.assertEqual(result.returncode, 0, result.stderr)
        args = json.loads(result.stdout)['args']
        self.assertIn('--check', args)
        self.assertEqual(json.loads(args[-1]),
                         {'laptop_manage_packages': False, 'laptop_manage_shared_tools': True, 'laptop_manage_emacs': False, 'laptop_manage_mise': False, 'laptop_manage_lastpass_extension': False, 'laptop_manage_idrive': False})

    def test_emacs_provisioning_requires_explicit_flag(self):
        result = self.run_wrapper('--check', '--provision-emacs')
        self.assertEqual(result.returncode, 0, result.stderr)
        args = json.loads(result.stdout)['args']
        self.assertIn('--check', args)
        self.assertEqual(json.loads(args[-1]), {'laptop_manage_packages': False,
                         'laptop_manage_shared_tools': False, 'laptop_manage_emacs': True, 'laptop_manage_mise': True, 'laptop_manage_lastpass_extension': False, 'laptop_manage_idrive': False})

    def test_unknown_flags_do_not_reach_ansible(self):
        result = self.run_wrapper('--apply', '--extra-vars', 'laptop_manage_packages=true')
        self.assertEqual(result.returncode, 2)
        self.assertEqual(result.stdout, '')

    def test_yaml_documents_parse(self):
        for path in (ROOT / 'ansible').rglob('*.yml'):
            with self.subTest(path=path):
                self.assertIsNotNone(yaml.safe_load(path.read_text()))

    @unittest.skipUnless((ROOT / '.hatch/bin/ansible-playbook').is_file(), 'project Ansible required')
    def test_failed_emacs_command_preserves_original_failure_without_json_error(self):
        tasks = yaml.safe_load((ROOT / 'ansible/roles/emacs_tools/tasks/main.yml').read_text())
        condition = next(t['changed_when'] for t in tasks if t.get('register') == 'laptop_emacs_apply')
        fixture = [{'hosts': 'localhost', 'gather_facts': False, 'tasks': [{
            'block': [{'ansible.builtin.command': {'argv': ['/usr/bin/python3', '-c',
                       'import sys; sys.stderr.write("original timeout diagnostic"); sys.exit(9)']},
                       'register': 'laptop_emacs_apply', 'changed_when': condition}],
            'rescue': [{'ansible.builtin.assert': {'that': [
                'ansible_failed_result.rc == 9',
                'ansible_failed_result.stderr == "original timeout diagnostic"',
                '"changed_when" not in ansible_failed_result.msg']}}]}]}]
        with tempfile.TemporaryDirectory() as directory:
            playbook = Path(directory) / 'failure.yml'
            playbook.write_text(yaml.safe_dump(fixture))
            result = subprocess.run([str(ROOT / '.hatch/bin/ansible-playbook'),
                '-i', 'localhost,', '-c', 'local', '-e', 'ansible_python_interpreter=/usr/bin/python3',
                str(playbook)], cwd=directory, capture_output=True, text=True,
                env={**os.environ, 'ANSIBLE_LOCAL_TEMP': directory + '/tmp', 'ANSIBLE_NOCOLOR': '1'},
                timeout=60)
            self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
            self.assertIn('rescued=1', result.stdout)
            self.assertNotIn('Error while evaluating conditional', result.stdout + result.stderr)

    def test_partner_rewrite_preserves_other_sources_and_is_repeatable(self):
        tasks = yaml.safe_load((ROOT / 'ansible/roles/repositories/tasks/main.yml').read_text())
        operation = next(t['ansible.builtin.replace'] for t in tasks if 'ansible.builtin.replace' in t)
        pattern = operation['regexp']
        replacement = operation['replace']
        for line in [
            'deb http://archive.canonical.com/ubuntu focal partner',
            'deb-src https://archive.canonical.com/ubuntu/ focal partner',
            'deb [arch=amd64] http://archive.canonical.com/ubuntu focal partner',
        ]:
            with self.subTest(line=line):
                changed = re.sub(pattern, replacement, line, flags=re.MULTILINE)
                self.assertTrue(changed.startswith('# Disabled by laptop repository policy: '))
                self.assertEqual(re.sub(pattern, replacement, changed, flags=re.MULTILINE), changed)
        for line in [
            '# deb http://archive.canonical.com/ubuntu focal partner',
            'deb http://archive.ubuntu.com/ubuntu focal main',
            'deb https://example.invalid/ubuntu focal partner',
        ]:
            self.assertEqual(re.sub(pattern, replacement, line, flags=re.MULTILINE), line)

    def test_wrapper_refuses_global_ansible_when_project_environment_is_missing(self):
        with tempfile.TemporaryDirectory() as directory:
            project = Path(directory) / 'project'
            (project / 'ansible').mkdir(parents=True)
            shutil.copy(ROOT / 'ansible/run', project / 'ansible/run')
            fake_global = Path(directory) / 'ansible-playbook'
            fake_global.write_text('#!/bin/sh\necho WRONG_ANSIBLE\n')
            fake_global.chmod(0o755)
            result = subprocess.run([str(project / 'ansible/run'), '--syntax-check'],
                                    env={**os.environ, 'PATH': directory + ':' + os.environ['PATH']},
                                    capture_output=True, text=True)
            self.assertNotEqual(result.returncode, 0)
            self.assertNotIn('WRONG_ANSIBLE', result.stdout)

    def run_resolute_wrapper(self, *arguments):
        with tempfile.TemporaryDirectory() as directory:
            project = Path(directory) / 'project'
            (project / 'ansible').mkdir(parents=True)
            executable = project / '.hatch-resolute/bin/ansible-playbook'
            executable.parent.mkdir(parents=True)
            executable.write_text('#!/usr/bin/python3\nimport json,os,sys\n'
                                  'print(json.dumps({"args":sys.argv[1:],'
                                  '"config":os.environ.get("ANSIBLE_CONFIG")}))\n')
            executable.chmod(0o755)
            target_python = project / 'python'
            target_python.write_text('#!/bin/sh\nexit 0\n')
            target_python.chmod(0o755)
            bootstrap = project / 'bootstrap-tools'
            bootstrap.write_text('#!/bin/sh\nprintf "%s\\n" "{}"\n'.format(target_python))
            bootstrap.chmod(0o755)
            wrapper = project / 'ansible/run-resolute'
            shutil.copy(ROOT / 'ansible/run-resolute', wrapper)
            return subprocess.run([str(wrapper), *arguments], capture_output=True,
                                  text=True, cwd='/tmp')

    def test_resolute_wrapper_defaults_to_check_and_base_only(self):
        result = self.run_resolute_wrapper()
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        call = json.loads(result.stdout)
        args = call['args']
        self.assertIn('--check', args)
        self.assertIn('--ask-become-pass', args)
        variables = json.loads(args[-1])
        self.assertEqual(variables['laptop_enabled_package_groups'], ['base'])
        self.assertFalse(variables['laptop_manage_packages'])

    def test_resolute_wrapper_apply_and_application_flags_are_explicit(self):
        result = self.run_resolute_wrapper('--apply', '--install-apps', '--provision-lastpass')
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        call = json.loads(result.stdout)
        self.assertIn('--ask-become-pass', call['args'])
        self.assertNotIn('--check', call['args'])
        variables = json.loads(call['args'][-1])
        self.assertEqual(variables['laptop_enabled_package_groups'],
                         ['base', 'containers', 'databases', 'haskell', 'desktop'])
        self.assertTrue(variables['laptop_manage_firefox'])
        self.assertTrue(variables['laptop_manage_lastpass_extension'])

    def test_firefox_check_mode_can_plan_extension_when_firefox_is_selected(self):
        tasks = yaml.safe_load((ROOT / 'ansible/roles/firefox_extensions/tasks/main.yml').read_text())
        assertion = next(t for t in tasks if t.get('name') ==
                         'Require Firefox to be installed before managing extensions')
        self.assertIn('ansible_check_mode and laptop_manage_firefox',
                      ' '.join(assertion['when']))
        self.assertTrue(any(t.get('name') == 'Preview LastPass policy after the selected Firefox installation'
                             and t.get('changed_when') is True for t in tasks))

    def test_resolute_installs_base_packages_before_application_repositories(self):
        play = yaml.safe_load((ROOT / 'ansible/resolute.yml').read_text())[0]
        roles = [entry['role'] for entry in play['roles']]
        self.assertLess(roles.index('repositories'), roles.index('packages'))
        self.assertLess(roles.index('packages'), roles.index('application_tools'))

    def test_resolute_profile_sets_login_shell_to_zsh_after_package_setup(self):
        play = yaml.safe_load((ROOT / 'ansible/resolute.yml').read_text())[0]
        roles = [entry['role'] for entry in play['roles']]
        self.assertLess(roles.index('packages'), roles.index('user_shell'))
        tasks = yaml.safe_load((ROOT / 'ansible/roles/user_shell/tasks/main.yml').read_text())
        user_task = next(task['ansible.builtin.user'] for task in tasks
                         if task.get('name') == 'Set the current account login shell to zsh')
        self.assertEqual(user_task['shell'], '/usr/bin/zsh')
        self.assertTrue(next(task['become'] for task in tasks
                             if task.get('name') == 'Set the current account login shell to zsh'))

    @unittest.skipUnless(shutil.which('direnv'), 'direnv is required for activation checks')
    def test_direnv_selects_project_hatch_environment(self):
        with tempfile.TemporaryDirectory() as directory:
            project = Path(directory) / 'project'
            project.mkdir()
            (project / 'config/direnv').mkdir(parents=True)
            shutil.copy(ROOT / '.envrc', project / '.envrc')
            shutil.copy(ROOT / 'config/direnv/direnvrc', project / 'config/direnv/direnvrc')
            shutil.copy(ROOT / 'hatch.toml', project / 'hatch.toml')
            (project / '.hatch/bin').mkdir(parents=True)
            (project / '.hatch/bin/python').symlink_to('/usr/bin/python3')
            env = {**os.environ, 'DIRENV_CONFIG': str(Path(directory) / 'direnv-config'),
                   'VIRTUAL_ENV': '/other/project/environment',
                   'HATCH_ENV_TYPE_VIRTUAL_PATH': '/other/project/environment',
                   'ANSIBLE_CONFIG': '/other/project/ansible.cfg'}
            subprocess.run(['direnv', 'allow', str(project)], env=env, check=True,
                           capture_output=True)
            result = subprocess.run([
                'direnv', 'exec', str(project), '/usr/bin/python3', '-c',
                'import os,json,shutil; print(json.dumps({'
                '"venv":os.environ["VIRTUAL_ENV"],'
                '"hatch":os.environ["HATCH_ENV_TYPE_VIRTUAL_PATH"],'
                '"python":shutil.which("python"),'
                '"config":os.environ["ANSIBLE_CONFIG"]}))'
            ], env=env, capture_output=True, text=True)
            self.assertEqual(result.returncode, 0, result.stderr)
            values = json.loads(result.stdout)
            self.assertEqual(values['venv'], str(project / '.hatch'))
            self.assertEqual(values['hatch'], str(project / '.hatch'))
            self.assertEqual(values['python'], str(project / '.hatch/bin/python'))
            self.assertEqual(values['config'], str(project / 'ansible/ansible.cfg'))

    @unittest.skipUnless(shutil.which('direnv'), 'direnv is required for activation checks')
    def test_direnv_reports_missing_environment_without_bootstrapping(self):
        with tempfile.TemporaryDirectory() as directory:
            project = Path(directory) / 'project'
            (project / 'config/direnv').mkdir(parents=True)
            shutil.copy(ROOT / '.envrc', project / '.envrc')
            shutil.copy(ROOT / 'config/direnv/direnvrc', project / 'config/direnv/direnvrc')
            shutil.copy(ROOT / 'hatch.toml', project / 'hatch.toml')
            env = {**os.environ, 'DIRENV_CONFIG': str(Path(directory) / 'direnv-config')}
            subprocess.run(['direnv', 'allow', str(project)], env=env, check=True,
                           capture_output=True)
            result = subprocess.run(['direnv', 'exec', str(project), '/bin/true'],
                                    env=env, capture_output=True, text=True)
            self.assertIn('Missing .hatch environment', result.stderr)
            self.assertFalse((project / '.hatch').exists())


if __name__ == '__main__':
    unittest.main()
