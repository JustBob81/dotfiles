# Validation record

Results are historical and scoped to the exact commands, revisions and environments recorded here. Local logs and VM disks are not tracked. No current laptop or new VM test is implied by this consolidation. For the authoritative pending migration gates see [installation](installation.md#gate-ready-to-erase-focal).

## Validation status

| Area | Revision / environment | Checks and result | Evidence |
|---|---|---|---|
| Focal baseline | Existing laptop; original test revision was not captured | `./ansible/run --syntax-check`, `./ansible/run --check`, repeat `./ansible/run --apply` passed; package application is separately opt-in | Prior Ansible output was not retained; see the Ansible guide for commands |
| Resolute Server baseline | Dotfiles `c7f67950931c1f585dbc5053d5ba0b825a6681bf`, 2026-11-17 (dirty snapshot SHA256 `1df86946d6638ba71f36f1ee7ef41ead953a8e451c2e255958cf1bf410a67fd6`) | `./ansible/vm-resolute/run`: fresh 26.04.1 cloud VM syntax, check, package apply, repeat `changed=0` passed | `~/.emacs.d/var/vm-resolute-20261117-045406` on the test host |
| Resolute Desktop baseline | Dotfiles `c7f67950931c1f585dbc5053d5ba0b825a6681bf`, 2026-11-17 (initial snapshot SHA256 `0fdf394e823bb40e4714f4d28e3e24700b417c8f150fdbde31128a19e12f75f8`) | `./ansible/vm-desktop-resolute/run`, manual Ubuntu install, then `provision-from-seed.sh`: profile setup, repeat `changed=0`, restart/login/shutdown passed | `~/.emacs.d/var/vm-desktop-resolute-20261117-051623` on the test host |
| Resolute `--install-apps` bundle | Dotfiles `acca3bc497adea4156a14c335d6378c7749b3862`, snapshot SHA256 `acc564b4956ebc51252000d260f6faa59b4bfb1bf7f871b91ad8cc0fc2e27b6c`, 2026-12-06 (local date) | Fresh 26.04.1 Desktop VM with Firefox absent: check mode and first/repeat applies passed; repeat reported `changed=0 failed=0` | `~/.emacs.d/var/vm-desktop-resolute-20261207-032204` on test host; guest logs in `~/resolute-desktop-results` |
| Resolute Full Recreation profile | PR #6 known validation boundary, 2026-12-07 | The main `--install-apps` bundle passed its clean-VM replay. The other separately opted-in groups have not been exercised together as one Full Recreation apply. | Pending: [combined clean-VM gate](installation.md#gate-ready-to-erase-focal) |
| Emacs/Codex and LastPass | Dotfiles `c7f67950931c1f585dbc5053d5ba0b825a6681bf`, 2026-11-17 | Emacs startup/shutdown, three ERT tests, authenticated ACP and interactive Agent Shell passed; LastPass policy and extension were confirmed by the user | Same Desktop VM evidence directory; exact regression commands are in [`emacs-tools.md`](emacs-tools.md); sign-in is manual |
| XPS 13 9380 hardware | Physical laptop; 2026-12-06 | Applicable live-USB hardware checks passed; the laptop has no fingerprint scanner. Optional `libinput` and `pactl` commands were absent; GNOME and PipeWire checks were used. | [`validation.md`](validation.md#physical-xps-live-usb-check-2026-12-06) |

## Focal clean replay

The [November 16–18 VM investigation](archive/vm-test-20261116.md) records
exploratory failures, manually staged signed Snap artifacts, and the subsequent
successful clean Focal replay. The corrected fresh guest verified actual Python
archive extraction and shared Python/pipx/Hatch installation. The final new
disk replay passed direct Snap installation, 63 regression tests, Ansible first
apply (`ok=25 changed=2 failed=0`), repeat (`ok=25 changed=0 failed=0`),
startup/shutdown and ERT. It used a source-only private Git fixture, not
authenticated remote cloning. See the archived report for snapshots, evidence
paths and the failed attempts; do not treat those attempts as clean successes.

## Resolute VM evidence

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
passed on 2026-12-06; see the [installation runbook](validation.md#physical-xps-live-usb-check-2026-12-06).
The `ansible/vm-desktop-resolute/refresh-seed` helper updates the read-only `DOTFILES`
disc for another provisioning pass without reinstalling the guest OS. An opt-in
Firefox policy installed the removable LastPass extension in the guest. Firefox
reported `ExtensionSettings` for `support@lastpass.com`, and the user confirmed
the enabled extension opened and worked.

The earlier baseline source checkout was dirty; its snapshot SHA256 identifies
the exact archive passed to those guests. The 2026-12-07 app-bundle replay used
the recorded `acca3bc` source commit. VM evidence paths are local and are not
committed. The requested clean-VM `--install-apps` gate has passed. The broader
Full Recreation profile also enables separately opted-in package and tooling
groups; those groups have not been exercised together in a single clean-VM run.

## Hardware and Desktop replay details

Record the installer ISO version/checksum, date, selected disk model/capacity,
encryption mode (never the passphrase), hardware checks, backup/restore results,
dotfiles commit, profile outputs, and any unresolved manual steps. Do not store
passwords, passphrases, private keys, account tokens, or decrypted authinfo in
this runbook. Update this document if the installer choices or profile change.

<a id="physical-xps-live-usb-check-2026-12-06"></a>

### Physical XPS live-USB check — 2026-12-06

- Booted the signed Ubuntu 26.04.1 Desktop image in **Try Ubuntu** mode; no
  installation or internal-drive changes were made. The ISO SHA-256 matched
  Canonical's signed `SHA256SUMS` entry:
  `601e30fbf5d97759367c632e2c33630665039b7e2158fd068403da3ccf1bda1f`.
- Wi-Fi, route, and DNS checks passed. The display adapter and `i915` driver,
  PipeWire audio devices, webcam video devices, USB devices, and firmware
  inventory were detected. Battery reported Full at 100%; the filtered kernel
  error log had no entries.
- The user confirmed the remaining applicable interactive hardware checks
  passed, including display/input, audio/microphone/camera, Bluetooth, and
  suspend/resume. Any peripherals not connected during the test remain deferred.
- The live session did not include the optional `libinput` or `pactl` commands;
  GNOME handled input and PipeWire handled audio without them. The user confirmed
  that this laptop has no fingerprint scanner, so fingerprint checks are not
  applicable.
- No SSID, IP address, Bluetooth MAC address, drive serial, or raw diagnostic
  output is retained in this repository. The corresponding PR comments were
  removed to avoid publishing those identifiers.

### Disposable Desktop VM: offline shell migration — 2026-12-05

- Evidence directory: `~/.emacs.d/var/vm-desktop-resolute-20261205-190924`.
- Dotfiles source revision: `ee5f04944e9e919dbad8a1378b4357a0f037b026`, with local
  shell-migration changes. Seed archive SHA-256:
  `e8e0ff0049b675ec6d95d8e4b81a77e5705c1e8ae56a7da8951890a329b0ab80`.
- `./verify-dotfiles-install` passed: offline Dotbot install backed up and linked
  all nine managed shell startup files in a temporary home.
- Actual `./install` completed in the guest. It preserved the pre-existing
  `.profile`, `.bashrc`, and `.bash_logout` in the dated backup directory and
  created the declared shell links.
- The initial package apply stopped because the VM sudo password was entered
  incorrectly. After correcting authentication, the explicit package apply
  succeeded; the repeat recap was `ok=27 changed=0 failed=0 skipped=213`.
- After reboot, `ps -p $$ -o comm=` reported `zsh` and the account's configured
  shell was `/usr/bin/zsh`.
- This validates the seed install and shell migration on a disposable Resolute
  VM. That run did not validate the physical XPS hardware, the full application
  bundle, or personal-data restore; later checks are recorded below.

### Disposable Desktop VM: `--install-apps` replay — 2026-12-06

- Evidence directory: `~/.emacs.d/var/vm-desktop-resolute-20261207-032204`.
- Dotfiles source commit: `acca3bc497adea4156a14c335d6378c7749b3862`;
  source snapshot SHA-256:
  `acc564b4956ebc51252000d260f6faa59b4bfb1bf7f871b91ad8cc0fc2e27b6c`.
- On a fresh Ubuntu 26.04.1 Desktop VM, Firefox was absent for the
  `--check --install-apps` run. Check mode, the first apply, and the repeat
  apply all passed; the user confirmed the repeat reported `changed=0 failed=0`.
- Guest command logs are in `~/resolute-desktop-results`. The evidence directory
  and guest logs remain outside the repository. This run validates the main
  `--install-apps` bundle; it does not combine every separate Full Recreation
  opt-in group into a single apply or validate personal-data restoration.

## Backup and WaterRA evidence

### Focal backup and package repair

- IDrive account login and backup location were restored. A manual backup reported
  431,637 files considered, 183,086 uploaded, and zero failures.
- A downloaded copy of `docs/recovery-plan.md` had the same SHA-256 hash as the
  original. This verifies that file, not every backed-up file or full recovery.
- APT refresh completes without warnings after disabling the unavailable partner
  source and four sources for the wrong Ubuntu release.
- The Bionic Python 3.8 packages were replaced with matching Focal ESM packages.
  System Python imports `apt` successfully.
- Pending updates, including GDB and Samba libraries, were installed. The user
  verified `sudo apt-get check` succeeds and `dpkg --audit` produces no output.

### Data-bearing service follow-up (2026-11-28)

- Docker reported no containers and no named volumes. The `flatris` and `pipenv`
  Compose definitions are present in `~/mywd`, but neither has a created or
  running container. This accounts for Docker-managed state only; it does not
  back up or classify those source directories.
- PostgreSQL clusters `10/main` and `12/main` were started for read-only catalog
  queries, then stopped. Each contained only the built-in `postgres` database
  (excluding templates); their data directories were 39 MB and 40 MB. No
  user-created PostgreSQL database was found to migrate.
- `/var/lib/mongodb` measured 4 KB, and no MongoDB process was running. No
  MongoDB data migration was identified. MongoDB remains in the Resolute
  software profile because the user chose to keep the application.
- Keep the Resolute database package installation; do not migrate the old
  PostgreSQL clusters or MongoDB data based on the evidence above. Recheck if
  the laptop is used for database work before the OS migration.
- `~/mywd/waterRA` has no `.git` repository. It contains `Pipfile` and
  `Pipfile.lock`, about 107,762 files, and occupies 7.8 GB, including large
  irreplaceable-looking data files such as `tweets.sql` (2.1 GB) and
  `newtweets2.json` (1.8 GB). On 2026-11-28, `Pipfile.lock` and `tweets.sql`
  were restored from IDrive to a separate directory and their SHA-256 hashes
  matched the originals. This validates those two files, not the full 7.8 GB
  project or every backup-set selection. The `.venv` and `.mypy_cache` can be
  recreated; preserve the source and research data in at least one verified
  backup copy.

On 2026-11-28, WaterRA's restored `Pipfile`, `Pipfile.lock`, and `tweets.sql`
were checked against the originals; the lockfile and 2 GB SQL file hashes
matched. A separate venv built from the restored Pipfile and lockfile using the
current Hatch-managed Python 3.9 distribution installed successfully, and
`pip check` reported no broken requirements. The interpreter reported Python
3.9.25, but the historical patch release is unknown. Pip 23.0.1 emitted a
non-fatal `wrapt` legacy `setup.py install` deprecation warning; a future pip
version may require using the PEP 517 build path. This check validates a clean
dependency rebuild, not a complete restore of WaterRA's 7.8 GB tree.

The sample restores and successful dependency reconstruction do not prove
complete coverage or a full 7.8 GB WaterRA restore. Revalidate against the actual
backup and project after migration; see [installation](installation.md).

## Emacs/Codex evidence

### Observed results and limits

On November 16, 2026, the live audit found matching native tools, repository remotes,
links, manifest-selected runtimes and an already patched supported agent-shell.
Repeated user-only application reported no changes. The adapter's version command
also worked from a temporary project with a conflicting Mise configuration.
Codex reported an existing ChatGPT login; no credential contents were inspected.
A later audit found agent-shell 20261113.1059 and correctly reported a review
warning without applying the old patch; no provisioning conflicts or changes
were proposed.

This agent session cannot launch Snap Emacs (exit 46, application tracking denied),
so this agent session cannot verify the Focal host's current startup/shutdown or
ERT. Its direct ACP probe failed during `initialize` with code 1001. Separately,
the user's Resolute Desktop VM run passed startup/shutdown, ERT, authenticated
ACP, and interactive Agent Shell on November 17, 2026. This confirms the fresh
Resolute guest path, not the Focal host's authentication state. See also
[the November 16 VM findings](archive/vm-test-20261116.md).

For LastPass, `authinfo.gpg`, GPG-key recovery, SSH identities and other machine
secrets, see [credential recovery](credential-recovery.md). Those values and key
files remain outside the dotfiles repository and VM seed.

The reproducibility guarantee is explicit top-level selections, preserved repository
history and repeatable provisioning on this existing installation. It is not a full
lock of the laptop: Snap's channel floats; existing Emacs source revisions are
preserved; package.el/MELPA and transitive npm dependencies are not locked. Initial
Git revision and standalone release hashes constrain fresh sources/binaries, but
network services, private Git access, Snap, MELPA, npm and Mise downloads must still
be available. A clean Focal VM replay subsequently passed on a new disk with the bounded Store
retry policy: direct classic Emacs Snap installation succeeded, Ansible first
application reported `changed=2`, the repeat reported `changed=0`, and startup/ERT
passed. See [the VM findings](archive/vm-test-20261116.md). Private GitHub access and
Codex sign-in are manual steps; the source-only Focal fixture did not test real
private remote cloning. The later Resolute Desktop guest did test private cloning,
authenticated ACP, and interactive Agent Shell successfully. The VM found an undeclared Emacs
`session` package dependency; its fix is now committed in emacs.d as
`4d1c0d58e466ccf65786c9dbdac54bc35fe4e23f` and selected by the initial revision.
The Emacs session reports startup/shutdown and all three ERT tests passed.
Review confirmed all four warnings remain in agent-shell 20261113.1059; it remains
unpatched. These checks do not replace a clean provisioning replay. See [VM findings](archive/vm-test-20261116.md) for
the Snap Store workaround and remaining recovery gates. The `ansible/run` entry
point remains Focal-specific; the separate `ansible/run-resolute` profile
targets Ubuntu 26.04. Back up and restore Custom settings, histories, sessions,
data and credentials separately. They are not configuration sources to commit.
