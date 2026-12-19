# Laptop recovery and configuration

This repository is the declarative source for user links, selected applications,
and laptop tooling. Choose the profile that matches the machine: the normal
`ansible/run` path maintains the existing Ubuntu 20.04 Focal installation;
`ansible/run-resolute` targets a fresh Ubuntu 26.04 Resolute installation. The
Resolute profile does not upgrade Focal in place.

## Current readiness

The Ubuntu 26.04 profile was merged in [PR #6](https://github.com/JustBob81/dotfiles/pull/6)
on 2026-12-07 (merge commit `8019050`). The base Server and Desktop
profiles, main application bundle and applicable XPS live-USB checks have
passed their documented tests. Full Recreation as a combined clean-VM run,
complete data and credential recovery, and physical migration are not yet
documented as complete.

**Before replacing the existing installation**, follow the
[authoritative migration gates](docs/installation.md#gate-ready-to-erase-focal).
For historical evidence see the [Resolute profile validation record](docs/validation.md#validation-status).

## Documentation

- [Installation and recovery gates](docs/installation.md)
- [Hardware validation](docs/hardware-validation.md) and [test evidence](docs/validation.md)
- [Ansible provisioning](ansible/README.md), [application policy](docs/system-applications.md),
  [developer tools](docs/developer-tooling.md), [language tooling](docs/language-tooling.md)
  and [Emacs/Codex](docs/emacs-tools.md)
- [Credentials](docs/credential-recovery.md), [backups](docs/idrive-backups.md)
  and [maintenance](docs/update-management.md)
- [Historical records](docs/archive/)

## Existing Focal laptop

1. Clone this repository into `~/.dotfiles`; use your GitHub SSH access if the
   repository is private or requires authenticated access.
2. Review `install.conf.yaml`, then run `./install` to create user links.
   Existing shell startup files managed by the config are preserved in a dated
   backup under `~/.local/share/dotfiles-tools/backups/dotfiles-shell-startup/`
   before their links are created. Review other Dotbot conflicts and stop to
   inspect them rather than forcing links over user content.
3. Install Hatch, direnv, and the shared Python runtime as described in
   [`ansible/README.md`](ansible/README.md), then run `./ansible/bootstrap` and
   allow the reviewed `.envrc` with `direnv allow`.
4. Run `./ansible/run --syntax-check`, `./ansible/run --check`, and review the
   proposed changes. `--apply` can change system packages and sources; it uses
   sudo when a task needs privilege. Run apply twice and inspect the second
   recap for convergence.
5. Opt into application or tool groups with the flags documented in the
   Ansible guide. Sign-ins, MFA, backup selection, and recovery credentials are
   interactive and are never stored in Git.

## Fresh Resolute laptop

1. For an existing laptop replacement, complete the [pre-install gates](docs/installation.md#gate-ready-to-erase-focal)
   and obtain explicit approval before any disk erasure. Verify backup and
   credential recovery; see [credential recovery](docs/credential-recovery.md).
2. Install Ubuntu 26.04, connect to the network, and ensure the account can use
   sudo.
3. Set up laptop-specific GitHub SSH access before cloning: create a key, add
   its public key to your GitHub account, and verify `ssh -T git@github.com`.
   Then clone `git@github.com:JustBob81/dotfiles.git` into `~/.dotfiles`. This
   account key also grants the full setup access to the private `~/.emacs.d`
   repository; no separate deploy key is needed for a full laptop migration.
   The public dotfiles repository can also be cloned over HTTPS, but SSH is
   needed for pushes and the private Emacs checkout. Never copy a private key
   into the repository or VM seed. See the Resolute install runbook for the
   exact key and clone commands.
4. Review and run `./install` for user links. Install Hatch and direnv, run
   `./ansible/bootstrap-resolute`, then allow `.envrc` with `direnv allow`.
5. Run `./ansible/run-resolute --syntax-check`, then preview the selected
   profile. `./ansible/run-resolute --check --profile full-recreation` is the
   full laptop recreation path; `--profile minimal` installs the core and shell.
   Review the proposed changes before applying. Full Recreation may prompt for
   sudo and installs the declared apps, runtimes, Emacs/IDrive support, and
   optional CLI/desktop conveniences. MongoDB, Google Cloud, and Albert remain
   separate choices. Repeat the same apply, confirm the Ansible recap and
   post-playbook tooling audits converge, and verify Caffeine and clipboard
   behavior in the logged-in Wayland desktop session.
   See [`ansible/README.md`](ansible/README.md) for details.
6. Complete browser, Codex, IDrive, and other account sign-ins manually. Restore
   data from verified backups only after checking the destination and available
   space.

The interactive VM seed is a separate recovery path: it transfers a source
snapshot without `.git` metadata. The seed builder includes the pinned Dotbot
and plugin source trees, and `./install` uses those files without trying to
fetch submodules. A real laptop should still use a Git clone so repository
history, branch operations, and future pulls are available.
From the VM snapshot, run `./verify-dotfiles-install` to confirm offline Dotbot
setup and shell-file backup/link behavior in a temporary home directory.

## Validation status

For package maintenance and reviewed policy updates, use
[`docs/update-management.md`](docs/update-management.md): `./update-check`
reports manager updates and candidates from registered upstream feeds;
`./upgrade` applies manager updates and reconciles current manifest pins. Neither
command performs an Ubuntu release upgrade or changes version pins.

See [validation evidence](docs/validation.md) for recorded VM, hardware and recovery results. The combined Full Recreation replay and complete recovery gates remain outstanding.

## When a run stops partway through

Read the first failed task and recap before retrying. Do not reuse a fresh-disk
VM runner on an existing disk. See [provisioning troubleshooting](ansible/README.md#partial-apply-recovery)
for runtime, APT, Snap and Dotbot recovery procedures.
