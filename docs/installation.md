# Laptop installation and recovery

This runbook is for replacing Ubuntu 20.04 Focal on the Dell XPS 13 9380 with
Ubuntu 26.04 Resolute. It assumes a **fresh installation that erases the
internal drive**, followed by the declarative Full Recreation profile. It is
not an in-place release upgrade. The live-boot hardware gate and verified data
recovery gates must pass before starting the destructive installation.

The physical install uses Ubuntu's interactive Desktop installer. A human must
verify the target disk and enter the disk passphrase; OS installation choices
are recorded here, while post-install software configuration is managed by
dotfiles. Ubuntu also supports importing autoinstall configuration, but this
documented manual installation path does not depend on it. Autoinstall is
separate work: establish the interactive clean-VM control first; validate any
future automated profile on disposable disks before considering physical use. See the [Ubuntu Desktop installation
guide](https://ubuntu.com/desktop/docs/en/26.04/tutorial/install-ubuntu-desktop/).

## Gate: ready to erase Focal

This is the authoritative readiness checklist. PR #6 is merged; scoped
Server, Desktop, main application bundle and applicable live-USB checks are
recorded in the [profile validation record](validation.md#validation-status).
No combined Full Recreation replay or completed physical migration is recorded.

### 1. Establish a complete provisioning control (outstanding)

- [ ] Use a new disposable Desktop VM with the existing interactive installer
  and seed runner; follow [the Ansible guide](../ansible/README.md).
  Bootstrap the controller, link dotfiles, and arrange restricted temporary
  read access to the private Emacs repository. Do not sign in to IDrive in the VM.
- [ ] Run `./ansible/run-resolute --syntax-check`, then
  `./ansible/run-resolute --check --profile full-recreation`. Inspect output,
  apply the same profile twice, and record the exact revision, flags and results.
  Confirm the repeat Ansible recap is `changed=0 failed=0` and the
  post-playbook developer/Python/Node/Ruby/R tooling audits show no unexpected
  changes or failures. Test restart/login, Emacs/Codex and selected desktop and
  CLI functionality, including Caffeine and clipboard in a logged-in session.
- [ ] Record optional MongoDB, Google Cloud and Albert groups separately;
  they are not part of Full Recreation. Resolve provisioning failures before
  changing the installation mechanism. Autoinstall may proceed as separate
  work after the control passes; it is not a prerequisite for manual migration.

### 2. Verify recovery and hardware (can run in parallel with step 1)

- [x] Applicable XPS live-USB hardware checks passed on 2026-12-06
  ([validation record](validation.md#physical-xps-live-usb-check-2026-12-06)). Recheck if the
  installer or required hardware changes; test required peripherals not
  connected during the recorded run. Stop for unresolved required-device or
  suspend/resume failures. Use the [live USB checklist](hardware-validation.md).
- [ ] Run `idrive-backup-health` on the existing client. Confirm a recent
  successful backup, selected folders, exclusions and failure counts locally
  and in the account. Verify representative current and older-version restores
  in a separate location. Existing matched sample files do not prove full
  coverage or version history. Keep an independent verified copy of
  irreplaceable data outside the disk to be erased.
- [ ] Verify all intended personal files, including `~/my_documents` and
  `~/mywd/waterRA`. Restore the WaterRA source and required datasets and
  reconstruct its Python 3.9 project environment from the lockfile, not an
  old virtual environment. A dependency rebuild from restored project files
  already passed on 2026-11-28; complete source/data restoration still needs
  verification. See [validation evidence](validation.md#data-bearing-service-follow-up-2026-11-28).
  Recheck database/container state if used since that inventory.
- [ ] If archiving `Backup_HDD0_20150629_2134` in IDrive Cloud Drive, wait for
  upload completion, verify every segment and total size, and restore the
  complete archive before deleting its local copy. Cloud Drive sync is not
  the computer backup; follow [IDrive migration guidance](idrive-backups.md).
- [ ] Independently rehearse LastPass/MFA, IDrive login/MFA/encryption key,
  GitHub access, GPG signing/decryption material and any needed
  `~/.authinfo.gpg` decryption. Follow [credential recovery](credential-recovery.md).
  Keep all secrets out of Git, installer media, logs and VM seeds.

### 3. Approve the physical installation (only after steps 1 and 2)

- [ ] Connect AC power and verify the current installer with Ubuntu's published
  checksum. Confirm the disk model/capacity, encryption choice and recovery
  copy of its new passphrase outside the laptop.
- [ ] Preserve the existing Focal installation until these gates pass. Keep the
  prior IDrive device/backup plus independent recovery copies available after
  erasure until the new client completes backup and restore validation; an
  erased Focal installation itself cannot be the rollback copy.
- [ ] Obtain the user's explicit approval to erase the verified internal drive;
  do not interpret a successful VM or live boot as permission to erase it.
  Use the manual installer below unless a separately validated physical
  Autoinstall profile has been explicitly selected.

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
   same apply and confirm it converges with `changed=0 failed=0` and that the
   post-playbook tooling reports no unexpected changes or failures. MongoDB, Google Cloud,
   and Albert are separate opt-ins; only add their flags if still wanted.
   Complete IDrive and other account sign-ins manually.
6. Run `./update-check`, review the proposed updates, and use `./upgrade` when
   ready. Restore personal files from verified backups only after checking the
   destination and available space. Recreate WaterRA from its source and
   project lockfile; do not restore old virtual environments as authoritative.
7. Configure the Resolute IDrive client as documented in
   [`idrive-backups.md`](idrive-backups.md). Keep the old IDrive device/backup
   until the new client completes a backup and representative current and
   historical files have been restored and checked. The legacy health checker
   is not yet validated for the desktop client; use the client and web status
   until its log format and checker have been verified.

## Recording results

Record new test evidence in [validation](validation.md), keeping exact source revisions, commands, results and limitations. Keep passwords, keys and machine-specific raw logs outside Git.
