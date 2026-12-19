<a id="next-recovery-milestone-ubuntu-2604-lts-profile"></a>

# Ubuntu 26.04 LTS profile

## Target

The separate Ubuntu 26.04.1 LTS fresh-install profile was merged in
[PR #6](https://github.com/JustBob81/dotfiles/pull/6) on 2026-12-07.
The base profile, main `--install-apps` bundle and applicable XPS hardware
checks have passed their documented tests. Full Recreation has not yet been
exercised as a combined clean-VM run. Preserve the existing Focal installation
until the [migration readiness gates](ubuntu-resolute-laptop-install-runbook.md#gate-ready-to-erase-focal)
are met. This profile does not upgrade Focal in place.

Ubuntu 26.04 LTS was released April 23, 2026; Canonical lists standard support
through May 2031. Ubuntu 26.04.1 desktop was released August 27, 2026. Ubuntu
24.04 remains supported through May 2029, but has a shorter remaining standard
support window. 26.04.1 was selected for the fresh-install profile; applicable XPS 13 9380
live-media validation passed on 2026-12-06.
See [Ubuntu release lifecycle](https://ubuntu.com/about/release-cycle),
[release list](https://ubuntu.com/project/docs/release-team/list-of-releases/), and
[Ubuntu 26.04.1 Desktop](https://ubuntu.com/download/desktop).

## Current boundary

`ansible/laptop.yml`, `config/apt-repositories.json`, and the package/repository
roles enforce Focal and encode historical source filenames. Keep that policy
isolated. A 26.04 run must require `resolute` and must never derive a release by
rewriting a Focal/Bionic source URL. Enabled vendor sources and keys remain
unmanaged until each vendor's 26.04 support, signing instructions, and source
format are reviewed. The old MongoDB 5.0, Yarn, RVM, Google Cloud, Brave, browser
and compiler sources are not copied forward. MongoDB 9.0 is separately declared
as an opt-in Resolute source; see [system application policy](system-applications.md).

The separate profile entry point and base repository policy are:
`ansible/resolute.yml`, `ansible/run-resolute`, and
`config/apt-repositories-resolute.json`. The base policy manages Ubuntu's own sources and a small package baseline;
reviewed vendor sources are configured by the selected application roles.
Package installation is opt-in, MongoDB is separate and Canonical partner
entries are left untouched. The normal
Focal entry point remains the default. The profile passed clean Ubuntu 26.04.1
Server and Desktop baseline replays, the main `--install-apps` replay, and the
physical XPS live-USB hardware check. The separately opted-in Full Recreation
groups have not all been exercised together in one clean-VM apply.

The eventual Focal-to-Resolute laptop replacement is covered by the
[`Ubuntu laptop installation runbook`](ubuntu-resolute-laptop-install-runbook.md).
It records the interactive installer decisions and gates disk erasure on live
hardware validation and verified data and credential recovery.

The clean VM runner is `ansible/vm-resolute/run`. It verifies signed Ubuntu cloud
image checksums, bootstraps Ansible Core 2.21.6 in `.hatch-resolute`, then runs
syntax check, check mode, and two package applications on a fresh virtual disk.
The run passed: check mode found only `zsh` missing, the first apply installed
it, and the repeat reported `changed=0 failed=0`. Guest root used 2.5 GiB of its
19 GiB filesystem. Evidence is at
`~/.emacs.d/var/vm-resolute-20261117-045406`, including the dotfiles worktree
snapshot hash and source status. This is a Server cloud-image test, not a Desktop
installer or laptop hardware test.

The interactive Desktop installer runner is `ansible/vm-desktop-resolute/run`.
It verifies the signed 26.04.1 Desktop ISO, launches a new 40 GiB UEFI guest disk,
and attaches the current dotfiles snapshot for post-install profile validation.
The interactive install and profile setup completed on November 17, 2026. The
guest emitted `RESOLUTE_DESKTOP_PROFILE_SETUP_COMPLETE` after syntax check,
check mode, package application, and the repeat `changed=0` assertion. Evidence
is at `~/.emacs.d/var/vm-desktop-resolute-20261117-051623`. The VM was shut down,
restarted, accepted a login, and shut down again. Emacs/Codex was provisioned
in the guest; startup/shutdown, ERT, authenticated ACP, and interactive Agent
Shell all passed. Agent-shell 20261113.1059 remains unpatched because the
temporary patch does not support that version. The physical XPS live-USB test
passed on 2026-12-06; see the [installation runbook](ubuntu-resolute-laptop-install-runbook.md#physical-xps-live-usb-check-2026-12-06).
The `ansible/vm-desktop-resolute/refresh-seed` helper updates the read-only `DOTFILES`
disc for another provisioning pass without reinstalling the guest OS. An opt-in
Firefox policy installed the removable LastPass extension in the guest. Firefox
reported `ExtensionSettings` for `support@lastpass.com`, and the user confirmed
the enabled extension opened and worked.

## Validation status

| Scope | Profile / date | Checks and result | Evidence |
|---|---|---|---|
| Server baseline | Dotfiles `c7f67950931c1f585dbc5053d5ba0b825a6681bf`, snapshot SHA256 `1df86946d6638ba71f36f1ee7ef41ead953a8e451c2e255958cf1bf410a67fd6`, 2026-11-17 | Fresh 26.04.1 cloud image: syntax, check, package apply, repeat `changed=0 failed=0` passed | `~/.emacs.d/var/vm-resolute-20261117-045406` on test host |
| Desktop baseline | Dotfiles `c7f67950931c1f585dbc5053d5ba0b825a6681bf`, initial snapshot SHA256 `0fdf394e823bb40e4714f4d28e3e24700b417c8f150fdbde31128a19e12f75f8`, 2026-11-17 | Interactive 26.04.1 install, profile setup, repeat apply, restart/login/shutdown passed | `~/.emacs.d/var/vm-desktop-resolute-20261117-051623` on test host |
| Main application bundle (`--install-apps`) | Dotfiles `acca3bc497adea4156a14c335d6378c7749b3862`, snapshot SHA256 `acc564b4956ebc51252000d260f6faa59b4bfb1bf7f871b91ad8cc0fc2e27b6c`, 2026-12-06 (local date) | Fresh 26.04.1 Desktop VM with Firefox absent: check mode, first apply, and repeat apply passed; repeat reported `changed=0 failed=0` (user-confirmed) | `~/.emacs.d/var/vm-desktop-resolute-20261207-032204` on test host; guest logs in `~/resolute-desktop-results` |
| Emacs/Codex and LastPass | Desktop guest, 2026-11-17 | Startup/shutdown, three ERT tests, authenticated ACP, interactive Agent Shell, LastPass policy, and user-confirmed extension operation passed | Same guest evidence directory; sign-in is manual |
| XPS 13 9380 hardware | Physical laptop; 2026-12-06 | Applicable live-USB hardware checks passed; the laptop has no fingerprint scanner. | Sanitized result in the [installation runbook](ubuntu-resolute-laptop-install-runbook.md#physical-xps-live-usb-check-2026-12-06) |

The earlier baseline source checkout was dirty; its snapshot SHA256 identifies
the exact archive passed to those guests. The 2026-12-07 app-bundle replay used
the recorded `acca3bc` source commit. VM evidence paths are local and are not
committed. The requested clean-VM `--install-apps` gate has passed. The broader
Full Recreation profile also enables separately opted-in package and tooling
groups; those groups have not been exercised together in a single clean-VM run.

## Controller and host Python

The existing controller is Ansible Core 2.19, kept only to support Focal's system
Python 3.8. The separate profile selects Ansible Core 2.21 in `.hatch-resolute`,
with Python 3.12 on the controller. The managed-host guard accepts Python 3.9–3.14,
matching the official Core 2.21 support matrix. The clean Resolute replay passed
the managed-host Python guard. The separate range leaves the Focal constraint
unchanged.
See the [Ansible release/support matrix](https://docs.ansible.com/projects/ansible/latest/reference_appendices/release_and_maintenance.html).

The standalone shared-tools bootstrap uses Python 3.8-compatible syntax and was
run on Focal. Selected clean Resolute replays have passed; validation of every
post-playbook bootstrap together belongs to the Full Recreation gate. Preserve
the independent Python 3.12/pipx/Hatch design.

## Work sequence and acceptance

Follow the [installation runbook's migration gates](ubuntu-resolute-laptop-install-runbook.md#gate-ready-to-erase-focal)
for current ordering and physical-install approval. In particular, complete
the combined clean-VM Full Recreation test using the existing interactive
Desktop installer before introducing Autoinstall. Backup and credential
recovery can be rehearsed independently. A passing VM establishes software
repeatability, not a successful data restore or physical migration.
No physical OS migration has been recorded.
