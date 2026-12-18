# IDrive backup setup and freshness checks

IDrive account credentials, encryption keys, client configuration, and backup
data are user state. Keep them out of Git. Provisioning the client and restoring
its account remain explicit steps; this repository provides a local freshness
check and optional systemd user timer.

## Fresh-machine client target

IDrive currently publishes two distinct Linux clients. This laptop has the
menu-driven IDrive for Linux package, version 2.30, installed under `~/idrive`.
For a fresh Ubuntu desktop, the setup targets IDrive's full desktop Debian
package. IDrive's download page displays version 1.3.0, while the downloaded
Debian package reports package version 1.13.0. IDrive says the desktop
application supports Ubuntu 19 and later and can also be controlled through its
CLI. See the [official Linux download page](https://www.idrive.com/new-design/online-backup-download)
and [Linux desktop FAQ](https://www.idrive.com/faq_linux).

The package link is a vendor-hosted asset, not an APT repository, and the
download page does not publish a SHA-256 checksum. The package was downloaded
from the official link and inspected: `idriveforlinux` 1.13.0, `amd64`, SHA-256
`15a06ee1c7399d5de991f4f054af2897f7b7ee8e241e31d989de1bd82d91004c`. An
opt-in Ansible task pins that URL, metadata, and checksum. Do not provision the
legacy 2.30 package by copying its account-specific `~/idrive` directory.

On a fresh Resolute install, preview and apply the client package separately:

```sh
./ansible/run-resolute --check --provision-idrive
./ansible/run-resolute --apply --provision-idrive
```

This installs the package only. It does not sign in or transfer account settings
from the existing client. IDrive documents that default folders may be selected
for backup at first sign-in, so inspect and approve the backup set before
allowing its schedule to run. Complete account sign-in/MFA, private
encryption-key setup, backup selection, exclusions, and scheduling by hand.
When validating package installation in the disposable Resolute VM, do not sign
in to the IDrive account or register that VM as a backup device.

## Move this laptop from Focal to Resolute

This is a client migration on the existing laptop, not just a fresh-machine
install. The current laptop uses the legacy 2.30 client, while the Resolute
profile installs the separate `idriveforlinux` desktop package. No supported
import of the old client's account configuration or backup history has been
verified. Do not copy `~/idrive` into the new client, and do not remove the old
backup or device from the IDrive account until the Resolute client has completed
a backup and a restore has been checked.

### Before reinstalling the laptop

The [installation runbook](ubuntu-resolute-laptop-install-runbook.md#gate-ready-to-erase-focal)
owns the physical migration decision. Sample restores documented in the
[recovery history](recovery-plan.md#historical-verified-focal-checkpoints) and
[WaterRA inventory](software-inventory.md#data-bearing-service-follow-up-2026-11-28)
do not establish complete backup coverage or a successful older-version
restore. Verify independent copies of irreplaceable files as well.

- Run `idrive-backup-health` and confirm a recent successful run. If it is stale
  or failed, resolve that before starting the OS migration.
- Confirm the account login, MFA recovery method, and private encryption
  password are available outside this laptop. Keep them in the password
  manager or another secure recovery location; never put them in this repo.
- Record the current backup selection, exclusions, schedule, bandwidth and
  notification settings, and the IDrive device name. Treat the old client's
  files as reference material, not as configuration to restore automatically.
- Confirm you can restore a representative current file and a versioned file.
  Keep the old device/backup in the account during the transition.

### After Resolute is installed

1. Install the reviewed client from the repository root:

   ```sh
   ./ansible/run-resolute --apply --provision-idrive
   ```

   Do not do account sign-in in the disposable VM.
2. On the physical laptop, sign in interactively and complete MFA. Carefully
   review the device identity and any default-selected folders before enabling
   a schedule. Recreate the intended selection, exclusions, and schedule from
   the notes above; choose the same private encryption password if continuing
   access to the existing encrypted backup requires it.
3. Allow an initial backup to complete while the laptop is powered on and
   online. Review the client's result and the account's web status for failures
   or unexpected missing files. Enable the desired completion notifications.
4. Restore a representative current file and an older version to a temporary
   location, then compare content. Keep the prior device and backup untouched
   until these checks succeed and the new schedule has completed another run.
5. Only then decide whether to retire the old device/backup in the IDrive
   account. Review retention and account-space effects before deleting anything.

The existing `idrive-backup-health` checker is validated only against the old
2.30 client's local log naming and path. After migration, do not interpret its
failure to find logs as proof that the new client failed; until the new client's
log format is validated and the checker is adapted, use the client status and
IDrive web status for each backup, plus periodic restore tests. Adapt the
checker only after observing the desktop client's actual log paths and outcome
markers; test stale, failed and successful fixtures before enabling its timer.

## Freshness command

`~/.local/bin/idrive-backup-health` examines the IDrive Linux client's online
backup history under `~/idrive/idriveIt/user_profile`. It recognizes completed
outcomes from the client's timestamped log filenames. The tracked freshness
limit is 72 hours in `config/idrive-backup-health.env`; adjust it to reflect how
often this laptop is normally powered on and online. For a one-off check, use:

```sh
IDRIVE_BACKUP_MAX_AGE_HOURS=120 idrive-backup-health
```

If the client stores its profile elsewhere or multiple profiles are configured,
pass the specific online `Backup/DefaultBackupSet/LOGS` directory:

```sh
idrive-backup-health --logs-dir "$HOME/path/to/Backup/DefaultBackupSet/LOGS" \
  --max-age-hours 120
```

Exit status `0` means the latest recorded run succeeded and is within the age
limit. Exit status `1` means the result is stale, the latest run failed/aborted,
or the expected log history could not be found. The check only evaluates local
IDrive log markers; it does not prove that every selected file exists remotely
or can be restored. Continue periodic restore tests.

## Optional automated check

Dotbot links a user service and timer. To enable a check after the user manager
starts and once daily, run:

```sh
systemctl --user daemon-reload
systemctl --user enable --now idrive-backup-health.timer
systemctl --user list-timers idrive-backup-health.timer
```

The timer catches up its daily event when the user manager starts if it was
missed while the laptop was off. A stale or failed result attempts a desktop
notification and is recorded in the user journal:

```sh
systemctl --user start idrive-backup-health.service
journalctl --user -u idrive-backup-health.service --no-pager
```

Because this is a user timer, the check runs when the user session/manager is
available. It cannot alert while the laptop is powered off. IDrive's own
scheduler can run while the user is logged out, but the laptop still must be
powered on and have network access. The installed IDrive 2.30 `scheduler.pl`
menu/source offers schedule, edit, and disable actions, but no option to run a
missed backup automatically when powered on. Do not assume the IDrive 360 setting
exists in this standard Linux client. Enable IDrive email notifications as an
additional signal for completed scheduled jobs.

## Timed wake and suspend experiment

Timed wake is not enabled by this setup. It depends on firmware, kernel sleep
mode, power policy, and network reconnection. Test only on the physical laptop,
on AC power, after saving work. The current kernel advertises `mem` suspend and
lists `deep` as the selected sleep mode. Run the following from a terminal on the
physical laptop (not in the QEMU guest); it suspends immediately and requests a
wake after two minutes:

```sh
cat /sys/power/mem_sleep
sudo rtcwake --mode mem --seconds 120
```

If it resumes, confirm Wi-Fi and internet access, then run
`idrive-backup-health`. This only validates RTC wake and resume. Before relying
on unattended backup, a separate supervised test must verify that IDrive starts
after resume, completes successfully, and the laptop returns to suspend. Do not
attempt wake from power-off or hibernation unless firmware support is confirmed.
`rtcwake` availability alone does not guarantee reliable resume.

## Scope and limits

- No backup is started automatically by the freshness timer.
- The checker relies on IDrive's local timestamp/status filename convention;
  revalidate it if IDrive changes the client format.
- It checks the default online backup set, not local backup, CDP, or arbitrary
  backup sets.
- The IDrive client version, credentials, encryption key, include/exclude set,
  schedule, and account recovery remain separate configuration/recovery items.
- IDrive's Linux package has its own scheduler and logs; invoke its `idrive
  --job-status` and `idrive --logs` interfaces for detailed diagnostics.

Official references: [IDrive Linux scheduling FAQ](https://www.idrive.com/faq_linux)
and [IDrive Linux logs and settings](https://help.idrive.com/linux-package-settings-logs).
