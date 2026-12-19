# Ubuntu Resolute laptop installation runbook

This runbook is for replacing Ubuntu 20.04 Focal on the Dell XPS 13 9380 with
Ubuntu 26.04 Resolute. It assumes a **fresh installation that erases the
internal drive**, followed by the declarative Full Recreation profile. It is
not an in-place release upgrade. The live-boot hardware gate and verified data
recovery gates must pass before starting the destructive installation.

The physical install uses Ubuntu's interactive Desktop installer. A human must
verify the target disk and enter the disk passphrase; OS installation choices
are recorded here, while post-install software configuration is managed by
dotfiles. Ubuntu also supports importing autoinstall configuration, but this
single-laptop process does not use it. See the [Ubuntu Desktop installation
guide](https://ubuntu.com/desktop/docs/en/26.04/tutorial/install-ubuntu-desktop/).

## Gate: ready to erase Focal

Do not start the installation until every applicable item is confirmed:

- Boot the current Resolute live USB on the XPS and record Wi-Fi, graphics,
  display scaling, audio, webcam, suspend/resume, USB-C/dock,
  external display, battery, and firmware behavior. Stop if a required device
  does not work or the machine cannot resume reliably.
  Follow the detailed [live USB checklist](ubuntu-resolute-live-usb-checklist.md)
  for image verification, USB writing, commands, and result recording.
- Connect AC power. Verify the installer USB and its Ubuntu-published checksum.
- Run `idrive-backup-health` and verify the latest online backup in the desktop client.
  Restore a representative current file and an older version to a temporary
  location, then inspect both. The health command checks local logs only.
- Confirm that the intended personal data is selected for backup, including
  `~/my_documents`, `~/mywd/waterRA`, and other files chosen for retention.
  Check exclusions and failure counts in the IDrive client and web account.
- If archiving `Backup_HDD0_20150629_2134` in IDrive Cloud Drive, wait for the
  upload to finish and verify every segment and the total size. Download/restore
  the complete segmented archive before deleting its local copy. Cloud Drive
  sync is separate from the computer backup; see [`idrive-backups.md`](idrive-backups.md).
- Confirm independent recovery of LastPass/MFA, IDrive login/MFA and encryption
  key, GitHub access, GPG signing/decryption material, and any needed
  `~/.authinfo.gpg` ciphertext. Follow [`credential-recovery.md`](credential-recovery.md).
  Never put secrets in this repository, the installer USB, or a VM seed.
- Keep the current Focal installation and its IDrive backup/device available
  until Resolute has completed a backup and a restore test.

## Installer decisions

Use the following choices on the physical laptop:

| Installer prompt | Decision |
| --- | --- |
| Installation type | Interactive installation; follow this checklist. |
| Software selection | Default. Install additional applications through dotfiles afterward. |
| Third-party software | Enable third-party drivers and media-format support. |
| Network and updates | Connect to trusted Wi-Fi during installation; accept installer updates if offered. After first boot, use the documented update workflow as well. |
| Target and layout | Guided **Erase disk and install Ubuntu**. Before confirming, verify the selected device is the internal XPS drive by its displayed model and capacity. Do not select manual partitioning unless the live-boot review identifies a concrete need. |
| Encryption | Enable passphrase-based full-disk encryption. Do not choose TPM-backed encryption for this migration. Create a unique passphrase and store its recovery copy in a secure place outside the laptop. You will need it at boot. |
| User | Keep Linux username `bobo51881`. Choose a strong account password distinct from the disk passphrase; enter it interactively and do not record it here. |
| Hostname | Keep `justbob81-XPS-13-9380`. |
| Login | Require the account password; do not enable automatic login. |
| Timezone | America/New_York. |
| Location services | Leave disabled initially; enable later only if needed. |
| System-information sharing | Decline optional sharing. |

Review the install summary before committing the disk changes. The selected
target must be the internal drive, not the USB installer. The VM's 40 GiB disk
is only for testing and is not a capacity reference for the laptop.

## After first boot

1. Unlock the encrypted drive with the new passphrase. Sign in as
   `bobo51881`, confirm the hostname, network, and core hardware, and verify:

   ```sh
   grep -Fx 'VERSION_CODENAME=resolute' /etc/os-release
   ```
2. Review Ubuntu Pro status. If the existing subscription is available, attach
   it to the physical laptop and verify with `pro status`; do not attach the
   disposable VM to the account.
3. Establish laptop-specific GitHub SSH access before cloning private repos.
   Create a new key without overwriting an existing one, register its public key
   in the GitHub account's **SSH and GPG keys** settings, and verify access:

   ```sh
   install -d -m 700 ~/.ssh
   ssh-keygen -t ed25519 -C 'ubuntu-resolute-laptop' -f ~/.ssh/id_ed25519
   cat ~/.ssh/id_ed25519.pub
   ```

   Add the displayed public key to the GitHub account's **SSH and GPG keys**
   settings, then load and verify it:

   ```sh
   ssh-add ~/.ssh/id_ed25519
   ssh -T git@github.com
   ```

   If `~/.ssh/id_ed25519` already exists, stop and choose whether to reuse that
   identity or create a new one at a different path; do not overwrite it. This
   account-authorized key provides access to the private `emacs.d` repository,
   so a separate deploy key is not needed for the full laptop migration. Never
   copy a private key through the dotfiles repository or VM seed.
4. Clone the repository and create the declared setup:

   ```sh
   git clone git@github.com:JustBob81/dotfiles.git ~/.dotfiles
   cd ~/.dotfiles
   ./install
   ```

   Review Dotbot output. Existing managed shell startup files are preserved in
   a dated backup before links are made. Inspect any other conflicts rather
   than forcing them.
5. Install Hatch and direnv as described in [`../ansible/README.md`](../ansible/README.md),
   then run:

   ```sh
   ./ansible/bootstrap-resolute
   direnv allow
   ./ansible/run-resolute --syntax-check
   ./ansible/run-resolute --check --profile full-recreation
   ```

   Review the check output. Apply the profile with
   `./ansible/run-resolute --apply --profile full-recreation`, then repeat the
   same apply and confirm it converges with `changed=0`. MongoDB, Google Cloud,
   and Albert are separate opt-ins; only add their flags if still wanted.
   Confirm a single IDrive entry under Startup Applications and check
   `type idrive` in a new Zsh session after installation. Complete IDrive
   and other account sign-ins manually. Keep the optional credential timer
   disabled until its policy and encrypted input are reviewed.
6. Run `./update-check`, review the proposed updates, and use `./upgrade` when
   ready. Restore personal files from verified backups only after checking the
   destination and available space. Recreate WaterRA from its source and
   project lockfile; do not restore old virtual environments as authoritative.
7. Configure the Resolute IDrive client as documented in
   [`idrive-backups.md`](idrive-backups.md). Keep the old IDrive device/backup
   until the new client completes a backup and representative current and
   historical files have been restored and checked.
8. Check `systemctl --user list-timers 'idrive-acl*'` against
   `config/idrive-acl-roots.json`. If setup ran without a user session or
   Dotbot links, repeat `./ansible/run-resolute --check --provision-idrive`
   and its reviewed apply in the desktop session. Restore old manifests into
   separate private staging. After recovering data, generate fresh snapshots
   and select `~/IDriveACLs` in Backup → Modify. Confirm the new manifests
   appear in Online Restore. Run `./tooling/idrive-policy --check` after the
   first online backup and review any discrepancies and manual reminders.
   Follow [scheduled capture](idrive-backups.md#scheduled-capture).

## Validation record

Record the installer ISO version/checksum, date, selected disk model/capacity,
encryption mode (never the passphrase), hardware checks, backup/restore results,
dotfiles commit, profile outputs, and any unresolved manual steps. Do not store
passwords, passphrases, private keys, account tokens, or decrypted authinfo in
this runbook. Update this document if the installer choices or profile change.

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
