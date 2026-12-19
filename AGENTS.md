# Repository guidance for agents and contributors

## Source of truth

- `install.conf.yaml` owns Dotbot links and shell/user configuration links.
- `config/` owns machine policy and reviewed tool/application manifests.
- Ansible roles under `ansible/roles/` enforce system and application state;
  `ansible/run` is the Focal profile and `ansible/run-resolute` is the separate
  Ubuntu 26.04 profile.
- `bootstrap-*` and `tooling/` own user-local runtimes and their manifests.
- The private `~/.emacs.d` repository owns Emacs configuration and Codex ACP
  version declarations. Do not copy its configuration or secrets here.
- `docs/system-applications.md` owns application selection; `docs/language-tooling.md`
  owns runtime operating procedures. Exact pins and package declarations live in `config/`.
- `docs/archive/` preserves historical records, not current instructions.
- `docs/validation.md` records scoped Resolute test evidence;
  `docs/installation.md` owns current migration gates.
  Historical recovery checkpoints do not imply the full profile or data restore passed.

Focal and Resolute use separate Hatch environments because the existing Focal
host has Python 3.8 and needs Ansible Core 2.19, while Resolute uses maintained
Ansible Core 2.21 and a different managed-host Python range. Do not combine
their release checks or dependency constraints.

## Safe validation boundaries

- Offline: run `hatch run test`, `python tooling/test_node_tools.py`, shell
  syntax checks, and both playbook syntax checks when the matching controller
  environments exist.
- Disposable VM: validate provisioning flags, first apply, repeat apply, and
  interruption recovery on clean Ubuntu 26.04 guests where selected software is
  absent. The Server and Desktop VM helpers create or modify VM disks; use a
  new evidence directory/disk when a runner requires a fresh guest. Establish
  the interactive Full Recreation control before adding Autoinstall; include
  post-playbook bootstrap audits, not just the Ansible recap. Never use a VM
  unattended erase configuration on a physical machine.
- Active laptop: `--apply`, package/repository changes, Snap/Flatpak installs,
  GNOME settings, user-shell changes, and Dotbot relinking modify the machine.
  Preview with `--check`, inspect the diff, and run only when the requested
  change is intended. Disk erasure requires verified recovery gates and explicit
  user approval. Privileged tasks request sudo. Never assume test commands
  can use sudo or network access.

Never commit passwords, access tokens, private or encryption keys, browser
profiles, Custom settings, session/history data, package caches, VM disks, or
backup content. Keep account sign-in and MFA manual. Do not change private
repository history, merge upstream automatically, overwrite untracked files,
or clean runtime backups without explicit user direction.

## Validation matrix

| Change | Required local checks | Additional gate |
|---|---|---|
| Wrapper or CLI flags | Fixture tests for default, apply, invalid flags, and opt-in variables | Run matching `--syntax-check` |
| Runtime installer | Offline fixture tests for checksum, failed replacement, first apply, and repeat apply | Disposable VM/network test for real download and recovery |
| Ansible role or package policy | YAML parsing and both profile syntax checks | Check mode and first/repeat apply on clean matching VM |
| App installation | Check idempotence and conflict preservation | VM with app absent; first apply and second `changed=0` |
| User links or shell config | Dotbot tests and conflict-path review | Preview and inspect on a disposable account before active-machine apply |
| Credentials or backup policy | Verify no secret material enters tracked files | Manual authentication and restore/freshness check |

Record the exact revision, commands, results, skipped gates, and location of
sanitized evidence in the relevant guide. Do not describe an unrun VM or laptop
test as passed.
