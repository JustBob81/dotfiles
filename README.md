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
[authoritative migration gates](docs/ubuntu-resolute-laptop-install-runbook.md#gate-ready-to-erase-focal).
For historical evidence see the [Resolute profile validation record](docs/ubuntu-26.04-profile.md#validation-status).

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

1. For an existing laptop replacement, complete the [pre-install gates](docs/ubuntu-resolute-laptop-install-runbook.md#gate-ready-to-erase-focal)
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

Results below refer to the noted profile/revision and are scoped to those
commands. The physical live-USB result is recorded separately from VM
provisioning and does not prove a complete personal-data restore.

| Area | Revision / environment | Checks and result | Evidence |
|---|---|---|---|
| Focal baseline | Existing laptop; original test revision was not captured | `./ansible/run --syntax-check`, `./ansible/run --check`, repeat `./ansible/run --apply` passed; package application is separately opt-in | Run the commands above on the laptop; prior Ansible output was not retained |
| Resolute Server baseline | Dotfiles `c7f67950931c1f585dbc5053d5ba0b825a6681bf`, 2026-11-17 (dirty snapshot SHA256 `1df86946d6638ba71f36f1ee7ef41ead953a8e451c2e255958cf1bf410a67fd6`) | `./ansible/vm-resolute/run`: fresh 26.04.1 cloud VM syntax, check, package apply, repeat `changed=0` passed | `~/.emacs.d/var/vm-resolute-20261117-045406` on the test host |
| Resolute Desktop baseline | Dotfiles `c7f67950931c1f585dbc5053d5ba0b825a6681bf`, 2026-11-17 (initial snapshot SHA256 `0fdf394e823bb40e4714f4d28e3e24700b417c8f150fdbde31128a19e12f75f8`) | `./ansible/vm-desktop-resolute/run`, manual Ubuntu install, then `provision-from-seed.sh`: profile setup, repeat `changed=0`, restart/login/shutdown passed | `~/.emacs.d/var/vm-desktop-resolute-20261117-051623` on the test host |
| Resolute `--install-apps` bundle | Dotfiles `acca3bc497adea4156a14c335d6378c7749b3862`, snapshot SHA256 `acc564b4956ebc51252000d260f6faa59b4bfb1bf7f871b91ad8cc0fc2e27b6c`, 2026-12-06 (local date) | Fresh 26.04.1 Desktop VM with Firefox absent: check mode and first/repeat applies passed; repeat reported `changed=0 failed=0` | `~/.emacs.d/var/vm-desktop-resolute-20261207-032204` on test host; guest logs in `~/resolute-desktop-results` |
| Resolute Full Recreation profile | PR #6 known validation boundary, 2026-12-07 | The main `--install-apps` bundle passed its clean-VM replay. The other separately opted-in groups have not been exercised together as one Full Recreation apply. | Pending: [combined clean-VM gate](docs/ubuntu-resolute-laptop-install-runbook.md#gate-ready-to-erase-focal) |
| Emacs/Codex and LastPass | Dotfiles `c7f67950931c1f585dbc5053d5ba0b825a6681bf`, 2026-11-17 | Emacs startup/shutdown, three ERT tests, authenticated ACP and interactive Agent Shell passed; LastPass policy and extension were confirmed by the user | Same Desktop VM evidence directory; exact regression commands are in [`docs/emacs-tools.md`](docs/emacs-tools.md); sign-in is manual |
| XPS 13 9380 hardware | Physical laptop; 2026-12-06 | Applicable live-USB hardware checks passed; the laptop has no fingerprint scanner. Optional `libinput` and `pactl` commands were absent; GNOME and PipeWire checks were used. | [`docs/ubuntu-resolute-laptop-install-runbook.md`](docs/ubuntu-resolute-laptop-install-runbook.md#physical-xps-live-usb-check-2026-12-06) |

The VM revisions and detailed acceptance scope are recorded in
[`docs/ubuntu-26.04-profile.md`](docs/ubuntu-26.04-profile.md). VM evidence
contains local paths and may include machine-specific output; it is not tracked.

## When a run stops partway through

Ansible stops at the first failed task. Read the failed task and the recap before
retrying. Do not rerun a fresh-disk VM runner against an existing disk. For a
failed runtime install, keep the existing launcher and inspect its target and
the timestamped backups under `~/.local/share/laptop-tools/backups`. For APT
source/key failures, inspect `/etc/apt/sources.list.d/` and the matching
`config/*repositories*.json` policy; restore or repair only the source named by
the failed task. Snap store timeouts are transient network failures: retry on a
working connection, or use the documented verified offline Snap transfer path.
For Dotbot conflicts, inspect the conflicting path and the backup noted by
Dotbot; do not overwrite user content automatically. See
[`docs/recovery-plan.md`](docs/recovery-plan.md) for data and rollback steps.
