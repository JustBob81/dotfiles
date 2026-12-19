# IDrive backup setup and freshness checks

IDrive account credentials, encryption keys, client configuration, and backup
data are user state. Keep them out of Git. Provisioning the client and restoring
its account remain explicit steps; this repository provides a local freshness
check and optional systemd user timer.

## Fresh-machine client target

The laptop uses IDrive Desktop 1.15.0. Its bundled CLI lives under
`/opt/IDriveForLinux/bin`. Preserve it when retiring the old script client.
For new installations both profiles use the checksum-pinned
[desktop package](../config/idrive-package.json). On 2026-12-16 the
[official download](https://www.idrive.com/new-design/online-backup-download)
returned `idriveforlinux` 1.16.0 for amd64. The role preserves existing
1.15.0 and 1.16.0 installations and refuses other versions for manual
review. Review package identity, installer changes and checksum again when
the vendor replaces the file at this mutable URL. Never bypass verification.

The role creates a missing hidden startup entry and leaves existing desktop
preferences intact. Bash and Zsh expose the bundled `idrive` CLI when the
executable exists. See the [Linux desktop FAQ](https://www.idrive.com/faq_linux).

The Focal profile can install
the same checksum-pinned package without signing in.

```sh
./ansible/run --check --provision-idrive
./ansible/run --apply --provision-idrive
```

On a fresh Resolute install, preview and apply the client package separately:

```sh
./ansible/run-resolute --check --provision-idrive
./ansible/run-resolute --apply --provision-idrive
```

These provision the client and ACL snapshots. They do not sign in or transfer account settings
from the legacy client. IDrive documents that default folders may be selected
for backup at first sign-in, so inspect and approve the backup set before
allowing its schedule to run. Complete account sign-in/MFA, private
encryption-key setup, backup selection, exclusions, and scheduling by hand.
When validating package installation in the disposable Resolute VM, do not sign
in to the IDrive account or register that VM as a backup device.

## Read-only policy audit

Edit [the shared policy](../config/idrive-backup-policy.json) to declare
the intended online backup selection, exclusions, timing and freshness limits.
Both Focal and Resolute run offline validation when provisioning IDrive.
Use these commands from the checkout:

```sh
./tooling/idrive-policy --validate
./tooling/idrive-policy --check
./tooling/idrive-policy --diff
```

- **Validate** checks the policy structure, coverage of the separate ACL root
  list, daily snapshot timing against the timer template and the desktop
  freshness threshold. Update corresponding files together when changing
  these settings. This works before installation or login.
- **Check** compares home-relative selections with the installed desktop
  client's default online set and checks that the expected sources exist.
  It reads only the local selection index and job summary for one profile.
  It checks the latest reported job status, failed count and end time.
  It also checks for private, nonempty ACL manifests updated within 48 hours
  and matching timer enablement links. It parses each typed manifest and
  checks the root, parent directories, record count and ACL syntax. These
  checks do not authenticate a manifest. Save independent checksums.
  The audit also checks the credential timer against the policy. An enabled
  policy requires a recent private archive containing only the current
  ciphertext. Verify actual runs using the journal.
- **Diff** omits informational lines. Unexpected paths outside policy are
  counted without printing private filenames. A selected `.authinfo.gpg`
  must be a nonempty, single-link regular file owned by the user with mode
  0600 and a recognized encrypted format. This is a format check only. Review the selection locally.
  The checker accepts private, owner-controlled `key-recovery` directories
  containing only dated GPG archive and checksum pairs. It checks the local
  `file` signature and recomputes each SHA-256 digest. These checks cannot
  prove decryptability or prevent uploads of newly added files. Keep plaintext
  outside the selected folder.

Exit 0 means all automated checks passed, 1 indicates a discrepancy, and
2 means invalid policy or incomplete local evidence. Manual reminders appear
even on success. The desktop files are implementation details observed with
1.15.0. The 1.16 installer moves per-user data to `~/.config/idrive`.
The checker searches that directory for the default online set once it
exists and ignores historical summaries under `/opt`. Confirm the actual
layout after interactive login. Missing or ambiguous data needs review. Local status does not prove
cloud completeness. Verify using Online Restore.

The checker never changes IDrive. Review the upload time in Scheduler and
directory names in Settings. The exclusions describe generated project
directories, especially under `mywd`. Verify that each is reproducible before
excluding it. Check the client's matching scope before using broad rules.
The audit cannot verify those live settings. Neither this policy nor the
exclusion list changes ACL traversal. Use `idrive-backup-health` for desktop job freshness.

## Selection review

Use Git for the package manifest, Ansible installation, health threshold and
systemd check units. The timer runs a freshness check only. Set the actual
backup schedule in IDrive. Keep the device registration, login, MFA, keys,
client databases, logs and backup-set files private. Leave
`~/.config/idrive/`, `~/.config/idriveforlinux/`, `~/idrive/` and the runtime profile under
`/opt/IDriveForLinux/` out of Git and the backup selection.

Use **Backup → Modify** on the physical laptop. This is a proposed checklist,
not an export or a record of a completed backup. Paths are relative to home.

- [ ] Confirm the six existing paths: `document_backup/`, `Documents/`, `ebooks/`,
      `my_documents/`, `mywd/` and `scan/`.
- [ ] Add `Calibre Library/`, `Music/`, `Pictures/` and `Videos/` if still wanted.
      Include the separate jazz play-along folder if it contains unique files.
- [ ] Select the encrypted `.authinfo.gpg` individually. Exclude plaintext
      `.authinfo`. Select `key-recovery/` only for separately encrypted archives
      and their checksum files. Verify
      independent access to the recovery material and passphrase as described
      in [credential recovery](credential-recovery.md). Preserve existing
      recovery copies until an independent restore has been tested.
- [ ] Review [application exports](config-recovery.md#application-data),
      downloads, device data and unpublished projects for unique files.
      Check nested exclusions for credentials, temporary restores and caches.
- [ ] Exclude `idrive-restore-test/`, old client backups and the whole-profile
      selections for `.config/`, `.ssh/` and `.gnupg/`. Use Git for dotfiles and
      private Emacs configuration. Check for untracked work and unpushed
      commits in each repository before relying on a fresh clone.
- [ ] Save and reopen the selection. Verify exclusions, startup, schedule,
      timezone and notifications. After a scheduled run check completion,
      errors and actual cloud contents. Restore a recent sample from each
      newly selected category to a private staging directory.

### Restore permissions

On Focal on 2026-12-13 the 1.15.0 desktop client signed in and restored
five files from the existing backup. All five matched byte for byte, but
the files and recovery subdirectory were restored with mode 0777. Original
files were 0600 and the recovery directory was 0700. This is evidence for
those samples only. It does not verify the new schedule or decryption.

Create an empty private destination with `mktemp -d "$HOME/idrive-test.XXXXXXXX"`
and select it in Restore. Check that the parent remains private. Inspect
ownership, links and permissions before using the files. Restore the intended
modes on reviewed regular files and directories. Compare against trusted
originals where available. Keep the old copies until recovery is verified.

Sanitized Focal test evidence for the [audit revision](config-recovery.md#evidence):
`cmp -s ~/.authinfo.gpg ~/idrive-restore-test/.authinfo.gpg` exited 0.
Python `filecmp.cmp(a/k,b/k,shallow=False)` across the two recovery trees
found four matches, no missing or extra entries. Mode checks used
`stat -Lc '%a %F %s %n' ~/.authinfo.gpg ~/idrive-restore-test/.authinfo.gpg`
and Python `Path.lstat()`. No secret contents were recorded.

### Direct-file ACL recovery

**Format change in PR #11.** Older manifests lack entry types and counts.
The current helper rejects them. Keep older backup versions with their
original digests. Capture new manifests from the original known-good trees
before migration, let IDrive upload them and verify them in Online Restore.
Never generate replacement metadata from a restore with lost permissions.
Use the scheduled capture instructions below or wait for the next daily run.
The audit flags older manifests until the new captures succeed.

For a fresh disposable test, use an unused path and save the printed
SHA-256 independently. If the example directory exists, choose a new name
and use it throughout the test.

```bash
original="$HOME/Documents/IDrive-ACL-Test"
tooling/idrive_acl.py probe "$original"
```

The disposable test is `~/Documents/IDrive-ACL-Test`. Back up the entire
folder. Check for `permissions.acl` and all three files under `sample/` in
Online Restore. Restore the folder to a separate empty location, preserving
the hierarchy. Never restore over the original. A missing manifest or an
excluded test file means coverage needs review.

Use a fresh private staging parent on a Linux filesystem supporting POSIX
ACLs. Install the distribution's `acl` utilities if necessary. Run as the
desktop user, without sudo. Set `restored` to the downloaded folder containing
both `sample/` and `permissions.acl`. This test uses the checksum recorded
at creation, independently of the downloaded manifest. For the harmless
fixture only, compare the content before copying it into staging.

```bash
set -eu
original="$HOME/Documents/IDrive-ACL-Test"
diff -r --no-dereference "$original" "${restored:?}"
stage=$(mktemp -d)
cp -a -- "$restored/sample" "$restored/permissions.acl" "$stage/"
read -r -p "Independent SHA-256 from this probe: " digest
tooling/idrive_acl.py recover "$stage/sample" "$stage/permissions.acl" --sha256 "$digest"
```

Review the preview. In the same shell, apply only to this isolated copy:

```bash
tooling/idrive_acl.py recover "$stage/sample" "$stage/permissions.acl" --sha256 "$digest" --apply
diff -r --no-dereference "$original/sample" "$stage/sample"
```

The helper compares every entry after replay. Expect directory mode 0700
with a default ACL, executable text 0750, ordinary text 0644 and private
text 0600 with an ACL mask. Never execute the fixture. Keep staging idle.
Application can fail partway through. Discard a failed staging copy and
start again from the untouched restore.

#### Scheduled capture

On both Focal and Resolute run Dotbot from `~/.dotfiles` before the reviewed
`--provision-idrive` apply. Resolute full-recreation also selects this role.
It installs ACL utilities and enables the user timers in a configured desktop
session. If links or the user bus are missing, repeat provisioning after login.
The [directory list](../config/idrive-acl-roots.json) is shared. To retire an
instance, explicitly disable it with `systemctl --user disable --now` and
its timer name. Removing a directory from the list alone leaves its timer.

**Select `~/IDriveACLs` separately in IDrive on each laptop.** Manifests
contain filenames, numeric identities and permissions. Keep them private.
Never restore over current manifests. Save a trusted copy of the SHA-256
from each service journal separately with the corresponding backup version.
The digest must survive loss of this laptop. Check for missing files and
exclusions in Online Restore. A client success message cannot establish
full coverage.

Timers run at 16:30 local time with missed-run catch-up. The observed backup
was scheduled for 17:12. Verify the current client schedule independently.
Missing roots skip capture. A failed run leaves the old manifest in place.
For each restored root, start its service before the first backup. For example:

```sh
systemctl --user list-timers 'idrive-acl*'
systemctl --user start idrive-acl@scan.service
journalctl --user -u idrive-acl@scan.service -n 10
```

Instance names and manifest filenames use systemd escaping, including
`Calibre\x20Library.acl`. A timer cannot ensure that files stay unchanged
between capture and backup. Keep recovery staged and review the preview.
On Focal, `document_backup`, `ebooks` and `my_documents` contain world-writable
entries. Replaying their original ACLs restores those permissions too.
Review before returning files to shared locations. The `mywd` tree contained
977 symlinks and needs a separate strategy. Key recovery uses encrypted archives.
The role enables the desktop health timer when its Dotbot links are installed.
Credential archiving remains opt-in.

Only use complete, stable trees with matching numeric owners and groups.
The helper rejects links, special files, foreign owners, special mode bits,
file/directory substitutions and missing or extra paths. Named user or group
entries in either access or default ACLs are refused at capture and replay.
Review their identity mappings separately before any cross-machine restore. Use an archive for complex trees. Check resource
use before scaling up because the helper holds manifests in memory. It does
not restore extended attributes, recreate files or map accounts.

#### Local evidence for the ACL test

The following December 14 commands used the original untyped format.
Direct byte comparisons with raw `getfacl` output apply only to that format.

On 2026-12-14 at base `8019050dd74bfd98c874ee37e67e6c830a4eeb16` with
working tree changes, these checks passed. Sanitized results are recorded
here. Both shell fixture suites and 64 Python tests passed. After simulated
0777 restoration all four entries matched and repeat replay found zero
differences. Wrong checksum, missing entry, links and nonprivate staging were
rejected. No timer was enabled. Named ACLs, large trees, scheduled capture,
VM and cross-machine recovery remain unverified.

On 2026-12-14 at the same base revision, the IDrive round trip passed.
With `restored="$HOME/idrive-restore-test/IDrive-ACL-Test"`, the preview
and apply commands above ran on a private copy. All three files and the
manifest matched the originals byte for byte. IDrive returned mode 0777
on all entries. Replay restored 0700, 0750, 0644 and 0600 as expected,
including the directory default ACL and private file mask. Repeating the
preview reported zero differences. Independent checks passed:

```sh
diff -qr --no-dereference "$original" "$stage"
(cd "$stage" && getfacl -RPnE -- sample | cmp - permissions.acl)
```

```sh
tooling/idrive_acl.py probe "$HOME/Documents/IDrive-ACL-Test"
(cd "$HOME/Documents/IDrive-ACL-Test" && getfacl -RPnE -- sample | cmp - permissions.acl)
d=$(mktemp -d)
XDG_DATA_HOME=$d/data ANSIBLE_REMOTE_TEMP=$d/remote ANSIBLE_LOCAL_TEMP=$d/local hatch run test
shellcheck tests/test_idrive_acl.sh
systemd-analyze --user verify config/systemd/user/idrive-acl@.service config/systemd/user/idrive-acl@.timer
git diff --check
```

### Desktop snapshot automation

From the checkout, run `tooling/idrive-snapshot --probe` once. Confirm
`Documents/IDriveSnapshots/permission-test.tar.gz` is included and no archive
exclusion applies. After a backup, use Online Restore to download just this
archive into a fresh private directory. Keep the local probe unchanged.
Set `restored` to the downloaded archive path and run in Bash:

```bash
(
  set -eu
  cmp "$HOME/Documents/IDriveSnapshots/permission-test.tar.gz" "${restored:?}"
  target=$(mktemp -d)
  tar --acls --xattrs --no-same-owner -xzpf "$restored" -C "$target"
  test "$(stat -c %a "$target/sample")" = 700
  test "$(stat -c %a "$target/sample/item")" = 600
  test "$(readlink "$target/sample/link")" = item
  printf 'IDrive permission test\n' | cmp - "$target/sample/item"
  echo 'Probe verified'
)
```

Optional daily capture covers only the existing encrypted `~/.authinfo.gpg`.
It checks file type heuristically with `file`, ownership and mode 0600.
It does not encrypt or verify decryption. Never use it for plaintext.
It stages under home, compares against the source and atomically publishes
`Documents/IDriveSnapshots/encrypted-authinfo.tar.gz` on the same filesystem.
Reserve these filenames for this helper. Key recovery stays separate.

Dotbot links the archive service and timer. In the shared backup policy
`enable_authinfo_snapshot` defaults to false. To opt in, confirm Documents
is backed up, inspect the destination, set the flag to true and re-run the
appropriate IDrive provisioning preview and apply. Verify with
`systemctl --user list-timers idrive-snapshot.timer`. After switching back
to false, preview and apply provisioning again to stop and disable the
managed timer. Existing archives are retained. Conflicting local units are
preserved. Audit the result with `./tooling/idrive-policy --check`.
When a verified archive is identical, the helper updates its modification
time to record the successful check without rewriting the contents.

The persistent user timer targets 16:30 local time ahead of the observed
17:12 schedule. It can run late after login or sleep. Check service results
with `journalctl --user -u idrive-snapshot.service`. Use the policy opt-out
above to preserve the Dotbot unit link. Retain the original
backup until the encrypted archive has also passed a separate restore test.

On 2026-12-13 at the audit base revision with the working tree changes,
`tooling/idrive-snapshot --probe` produced a local archive. Local extraction
gave 0700, 0600 and link target `item`. The commands below passed, including
64 Python tests plus snapshot fixtures for repeat capture, failure preservation,
invalid input and local restore. The credential fixture simulates file type
detection. This section records sanitized evidence. Real credential
capture, timer execution and clean VM provisioning remain untested.

On 2026-12-14 at base `8019050dd74bfd98c874ee37e67e6c830a4eeb16` with
the working tree changes, the user completed an IDrive restore. The restored
307-byte archive had mode 0777 versus 0600 locally. A private copy matched
the source byte for byte. Extraction preserved directory mode 0700, file
mode 0600, contents and the link target. This probe did not test named ACLs,
extended attributes or ownership across machines. Commands used:

```sh
set -eu
umask 077
d=$(mktemp -d)
cp ~/idrive-restore-test/IDriveSnapshots/permission-test.tar.gz "$d/probe"
cmp ~/Documents/IDriveSnapshots/permission-test.tar.gz "$d/probe"
tar --acls --xattrs --no-same-owner -xzpf "$d/probe" -C "$d"
test "$(stat -c %a "$d/sample")" = 700
test "$(stat -c %a "$d/sample/item")" = 600
test "$(readlink "$d/sample/link")" = item
printf 'IDrive permission test\n' | cmp - "$d/sample/item"
```

Local validation commands from 2026-12-13:

```sh
d=$(mktemp -d)
export ANSIBLE_LOCAL_TEMP=$d/local
XDG_DATA_HOME=$d/data ANSIBLE_REMOTE_TEMP=$d/remote ANSIBLE_LOCAL_TEMP=$d/local hatch run test
./ansible/run --syntax-check
./ansible/run-resolute --syntax-check
shellcheck tooling/idrive-snapshot tests/test_idrive_snapshot.sh
systemd-analyze --user verify config/systemd/user/idrive-snapshot.service config/systemd/user/idrive-snapshot.timer
git diff --check
```

### Preserving permissions on future backups

For the tested credentials, record the intended modes separately as above.
Keep key recovery material independent of the encrypted credentials. For
other user-owned trees with mixed permissions, prefer an archive when links
or extended attributes matter. The observed mode changes concern these five
files. Other client versions and restore settings remain untested.

The following disposable rehearsal demonstrates both options. Use a private
staging parent, keep the source stable during capture and select the finished
archive or manifest in IDrive. Keep unfinished outputs outside the backup
selection. For a manifest, also back up the matching files. Capture before
each backup and retain matching versions. A timer alone cannot guarantee
that capture finished before the desktop client ran.

**A. Relative ACL manifest.** Run from the source parent. The paths in
the manifest resolve relative to the replay working directory. Keep the
manifest outside the captured tree. Use only a trusted manifest with reviewed
relative paths and a matching tree without symlinks. Preview changes first.
The [setfacl manual](https://man7.org/linux/man-pages/man1/setfacl.1.html)
describes the ownership and special bits that restore can also change.

```sh
set -eu
umask 077
work=$(mktemp -d)
cd "$work"
mkdir -p source/sample replay/sample unpacked
printf 'fixture\n' >source/sample/item
cp source/sample/item replay/sample/item
chmod 777 replay/sample replay/sample/item
setfacl -m m::--- source/sample/item
(cd source && getfacl -RP sample > ../modes.acl)
(cd replay && setfacl --test --restore=../modes.acl && setfacl --restore=../modes.acl && getfacl -RP sample | diff - ../modes.acl)
```

**B. Archive.** Continue in the same disposable shell. An archive keeps
the data and metadata together. Extract as the current user into a new
empty directory under a private parent. Avoid privileged extraction over
the live filesystem. See [GNU tar integrity guidance](https://www.gnu.org/software/tar/manual/html_node/Integrity.html).

```sh
ln -s item source/sample/link
python3 -c 'import os; os.setxattr("source/sample/item","user.test",b"ok")'
tar --acls --xattrs -czf snapshot.tar.gz -C source sample
tar --acls --xattrs --no-same-owner -xzpf snapshot.tar.gz -C unpacked
(cd unpacked && getfacl -RP sample | diff - ../modes.acl)
test "$(readlink unpacked/sample/link)" = item
cmp source/sample/item unpacked/sample/item
python3 -c 'import os; assert os.getxattr("unpacked/sample/item","user.test")==b"ok"'
```

On a real restore verify provenance and integrity independently before
replay. Compare ACLs, file contents, link targets and required attributes
before moving anything into place. Neither example establishes recovery
of arbitrary owners, groups or system security attributes. Do not include
whole system trees, credentials or runtime profiles in a general archive.

**Local evidence.** On the Focal revision in the linked audit, the two
blocks above passed together with GNU tar 1.30 on synthetic files under
`/tmp`. Both ACL comparisons were identical, including the explicit ACL
mask. The archive also preserved the link, bytes and user attribute. A
separate named-user ACL attempt returned Invalid argument, so named ACL
recovery remains unverified. No IDrive upload, scheduling, cross-machine
restore or privileged operation was tested.

## Move this laptop from Focal to Resolute

The Focal desktop client accessed the existing backup and passed sample
restores. Keep the online device and history during migration. Avoid copying
the retired script client or its account state into the new installation.

### Before reinstalling the laptop

The [installation runbook](ubuntu-resolute-laptop-install-runbook.md#gate-ready-to-erase-focal)
owns the physical migration decision. Sample restores documented in the
[recovery history](recovery-plan.md#historical-verified-focal-checkpoints) and
[WaterRA inventory](software-inventory.md#data-bearing-service-follow-up-2026-11-28)
do not establish complete backup coverage or a successful older-version
restore. Verify independent copies of irreplaceable files as well.

- Confirm a recent successful desktop backup in the client and web account.
  Resolve failures before migration. Check `idrive-backup-health` locally too.
- Confirm the account login, MFA recovery method, and private encryption
  password are available outside this laptop. Keep them in the password
  manager or another secure recovery location; never put them in this repo.
- Record the current backup selection, exclusions, schedule, bandwidth and
  notification settings, and the IDrive device name. Treat the old client's
  files as reference material, not as configuration to restore automatically.
- Confirm IDrive's supported restore path for the legacy backup before erasing
  Focal. Keep the old device/backup in the account during the transition.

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

## Desktop freshness check

`~/.local/bin/idrive-backup-health` reads the same desktop online job summary
as `tooling/idrive-policy`. It expects exactly one desktop profile and checks
the latest job status, failed count and completion time. Exit 0 indicates
recent success. Exit 1 means attention is required, including when the summary
is unavailable. The default limit is 72 hours in `config/idrive-backup-health.env`.
Use `idrive-backup-health --max-age-hours 120` for a one-off override.

Dotbot links the user units. Both profiles enable the timer during desktop
provisioning when the expected links are present. To enable it manually:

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
available. It cannot alert while the laptop is powered off. Check the desktop client
for scheduled backup results after sleep or power loss. Verify unattended
behavior separately and consider enabling email notifications.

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
- The checker relies on the desktop client's local job summary format.
  revalidate it if IDrive changes the client format.
- It checks the default online backup set, not local backup, CDP, or arbitrary
  backup sets.
- The IDrive client version, credentials, encryption key, include/exclude set,
  schedule, and account recovery remain separate configuration/recovery items.
- Review detailed logs in the desktop application.

Official references: [IDrive Linux scheduling FAQ](https://www.idrive.com/faq_linux)
and [IDrive Linux logs and settings](https://help.idrive.com/linux-package-settings-logs).

## Focal ACL rollout evidence

2026-12-14, base `8019050dd74bfd98c874ee37e67e6c830a4eeb16` plus working
tree changes. This section is the sanitized evidence. No account material,
manifest contents or raw logs are stored here. Full Dotbot link passes used
a disposable home twice. For the live laptop only the two new ACL links
were selected from the same declaration. The scoped preview and first apply
reported two changed tasks. The repeated apply reported zero. No package
installation was necessary on Focal.

```sh
d=$(mktemp -d)
HOME=$d dotbot/bin/dotbot -c install.conf.yaml --only link
HOME=$d dotbot/bin/dotbot -c install.conf.yaml --only link
python3 - "$d/acl.json" <<'PY'
import yaml,json,sys
links=yaml.safe_load(open('install.conf.yaml'))[-1]['link']
json.dump([{'link':{k:v for k,v in links.items() if 'idrive-acl@' in k}}],open(sys.argv[1],"x"))
PY
dotbot/bin/dotbot -d "$PWD" -c "$d/acl.json" --only link
systemd-analyze --user verify config/systemd/user/idrive-acl@.service config/systemd/user/idrive-acl@.timer
ANSIBLE_CONFIG="$PWD/ansible/ansible.cfg" .hatch/bin/ansible-playbook -i ansible/inventories/local.yml ansible/laptop.yml --tags idrive_acl -e '{"laptop_manage_idrive":true}' --check --diff
set -e
ANSIBLE_CONFIG="$PWD/ansible/ansible.cfg" .hatch/bin/ansible-playbook -i ansible/inventories/local.yml ansible/laptop.yml --tags idrive_acl -e '{"laptop_manage_idrive":true}'
python3 - <<'PY'
import json, subprocess
for n in json.load(open('config/idrive-acl-roots.json')):
 unit=subprocess.check_output(['systemd-escape','--template=idrive-acl@.service','--',n],text=True).strip()
 subprocess.run(['systemctl','--user','start',unit],check=True)
PY
systemctl --user list-timers 'idrive-acl*' --no-pager
ANSIBLE_CONFIG="$PWD/ansible/ansible.cfg" .hatch/bin/ansible-playbook -i ansible/inventories/local.yml ansible/laptop.yml --tags idrive_acl -e '{"laptop_manage_idrive":true}'
```

All nine timers were scheduled for 16:30 EST. The first service runs wrote
nine mode-0600 manifests in the mode-0700 directory. All 112,684 entries
matched fresh captures. The largest was about 15 MB. Verification used:

```sh
python3 -B - <<'PY'
from tooling.idrive_acl import records,capture
import json,subprocess,pathlib
h=pathlib.Path.home()
for n in json.load(open('config/idrive-acl-roots.json')):
 m=h/'IDriveACLs'/(subprocess.check_output(['systemd-escape',n],text=True).strip()+'.acl')
 assert m.stat().st_mode&0o777==0o600
 data=records(m.read_bytes())
 assert data==records(capture(h/n)),n
 print(n,len(data))
PY
```

Offline checks passed with 65 Python tests, both shell fixture suites and
both profile syntax checks. Actual daily firing, live manifest upload, full
tree restore, disposable VM and Resolute desktop execution remain untested.

```sh
d=$(mktemp -d)
export ANSIBLE_LOCAL_TEMP=$d/local
./ansible/run --syntax-check --provision-idrive
./ansible/run-resolute --syntax-check --provision-idrive
XDG_DATA_HOME=$d/data ANSIBLE_REMOTE_TEMP=$d/remote ANSIBLE_LOCAL_TEMP=$d/local hatch run test
git diff --check
```

## Policy audit evidence

2026-12-16 on Focal, base `8019050dd74bfd98c874ee37e67e6c830a4eeb16`
with working tree changes. This section holds the sanitized results.
Validation passed. Both live modes returned 1 for one extra selection,
`key-recovery`. All 12 expected sources were selected. The latest online
summary reported success and zero failures. All nine snapshot checks passed.
The proposed 48-hour snapshot threshold allows one missed daily run.
Verify the 17:12 upload and exclusions manually. No selection was changed.

```sh
./tooling/idrive-policy --validate
./tooling/idrive-policy --check
./tooling/idrive-policy --diff
d=$(mktemp -d)
export ANSIBLE_LOCAL_TEMP=$d/local ANSIBLE_REMOTE_TEMP=$d/remote
./ansible/run --syntax-check --provision-idrive
./ansible/run-resolute --syntax-check --provision-idrive
XDG_DATA_HOME=$d/data hatch run test
ANSIBLE_CONFIG="$PWD/ansible/ansible.cfg" .hatch/bin/ansible-playbook -i ansible/inventories/local.yml ansible/laptop.yml --tags idrive_acl -e '{"laptop_manage_idrive":true}' --check --diff
git diff --check
```

Both syntax checks, both shell fixture suites, all 71 Python tests and
whitespace checks passed. The sandbox blocked the systemd bus. Repeating
the Focal preview in the desktop session reported zero changes and zero
failures. No VM apply, Resolute desktop test or new cloud restore was run.

### Key recovery policy follow-up

2026-12-16, same base `8019050dd74bfd98c874ee37e67e6c830a4eeb16` with
working tree changes. After confirmation of separate passphrase storage,
the policy includes the encrypted recovery folder. Repeated the three policy
commands, both syntax checks, Hatch suite and whitespace check above.
All passed, including 73 Python tests and both shell suites. All 13 selections
matched. Both encrypted archive signatures and digests passed. The sidecars
refer to obsolete temporary paths, so the checker uses only the digest and
reads the adjacent archive. No keys were decrypted. No new Ansible apply,
VM test, independent vault login or offline recovery test was performed.

### Script client retirement on Focal

2026-12-16, base `8019050dd74bfd98c874ee37e67e6c830a4eeb16` with working
tree changes. The active desktop binaries were under `/opt/IDriveForLinux`.
The old `~/idrive` tree and `/etc/idrivecron.pl` were already absent.
The 2021 service was failed and still enabled. After checking its executable
and state, `systemctl disable idrivecron.service` and
`systemctl reset-failed idrivecron.service` left it inactive and disabled.
This was a one-time repair on Focal. Avoid running it on a different machine
without identifying the service first.

The one-time verifier `python3 /tmp/tmp.hFRKaZuxHQ/clean.py` matched all 11
restored files to originals, test sources or Git history. With `--apply` it
removed those duplicates and five disposable source fixtures. No cloud
deletion was requested. The following checks and actions succeeded:

```sh
systemctl --user start idrive-acl@Documents.service
systemctl --user start idrive-backup-health.service
systemctl --user show idrive-backup-health.service -p Result -p ExecMainStatus
systemctl --user list-timers 'idrive*' --no-pager
~/.local/bin/idrive-backup-health
./tooling/idrive-policy --check
d=$(mktemp -d)
export ANSIBLE_LOCAL_TEMP=$d/local ANSIBLE_REMOTE_TEMP=$d/remote
./ansible/run --syntax-check --provision-idrive
./ansible/run-resolute --syntax-check --provision-idrive
XDG_DATA_HOME=$d/data hatch run test
ANSIBLE_CONFIG="$PWD/ansible/ansible.cfg" .hatch/bin/ansible-playbook -i ansible/inventories/local.yml ansible/laptop.yml --tags idrive_acl -e '{"laptop_manage_idrive":true}' --check --diff
git diff --check
```

Sanitized results here cover 74 Python tests, both shell suites, both syntax
checks, 10 user timers, desktop health exit 0 and Focal preview changed=0.
No new backup, cloud cleanup, VM apply or Resolute session test was performed.

## Migration validation on 2026-12-16

The following sanitized results cover revision
`da1035826b27d8b5ef3025659917b21f8b447c61` and the immediately preceding
focused commits. No credential material, VM disk or private log is part of
this record. The Focal laptop retained the existing 1.15.0 installation.

- `dpkg-deb -f` on the 1.16.0 download confirmed package, version and amd64.
  `sha256sum` returned `cd510740e31b9ded72db73a2bb9b138dd7115b072f7d65e6a23fd0b7a73d7b89`.
  The mutable vendor link had replaced the previous reviewed 1.15.0 download.
- The Focal preview at `61084c4` reported 15 successful tasks, zero changes
  and zero failures. A disposable Dotbot home preserved an existing
  conflicting unit. Only the three missing helper and optional unit links
  were applied to the active laptop after preview. `systemctl --user
  is-active idrive-snapshot.timer` returned inactive. Nine scheduled ACL
  captures succeeded at 16:30. The desktop audit matched 13 paths.
- `bash tests/test_gpg_backup.sh` passed using a disposable identity and
  writable tmpfs outside the sandbox at helper revision `b02ea63`. The
  moved archive passed its relative checksum test. No live secret key was
  exported. Previously created sidecars were preserved.
- The offline Hatch run passed 76 Python tests and both shell fixture suites.
  Both syntax checks passed. The subsequent installer fixes passed
  `bash tests/test_clean_install.sh`, including a repeat link and preservation
  of three stock files. `./verify-dotfiles-install` on an offline seed with
  the corrected installer preserved all nine shell files. ShellCheck passed
  on the installer, VM scripts, Focal wrapper and new shell helpers and tests.

```sh
d=$(mktemp -d)
export ANSIBLE_LOCAL_TEMP=$d/local ANSIBLE_REMOTE_TEMP=$d/remote
./ansible/run --syntax-check --provision-idrive
./ansible/run-resolute --syntax-check --profile full-recreation
XDG_DATA_HOME=$d/data hatch run test
bash tests/test_clean_install.sh
bash tests/test_gpg_backup.sh
bash -n bashrc
zsh -n zshrc
shellcheck -x install tests/test_clean_install.sh tests/test_gpg_backup.sh tests/test_idrive_acl.sh tests/test_idrive_snapshot.sh tooling/prepare-gpg-migration-backup tooling/idrive-snapshot ansible/vm-resolute/run ansible/vm-resolute/provision-guest.sh ansible/run
./tooling/idrive-policy --check
~/.local/bin/idrive-backup-health
ANSIBLE_CONFIG="$PWD/ansible/ansible.cfg" .hatch/bin/ansible-playbook -i ansible/inventories/local.yml ansible/laptop.yml --tags idrive_tools -e '{"laptop_manage_idrive":true}' --check --diff
git diff --check 8019050
```

The IDrive-only clean guest uses the [VM instructions](../ansible/README.md).
The first run at `16823d6` exposed stock shell conflicts when invoking Dotbot
directly. At `85204cc` the installer tried to create the same backup directory
for every file. Both runs stopped before installing IDrive. The corrected
installer creates the directory once per migration.

## Resolute IDrive replay on 2026-12-18

At `da1035826b27d8b5ef3025659917b21f8b447c61` both installer passes
and check mode succeeded. The laptop suspended during provisioning and
42 dependency downloads failed. The first apply stopped before convergence.

At `eefd72d815f9894677e4259712d0185f397352db` the following command
used a new disk and a cached base verified against Canonical's signed list.

```sh
umask 077
d=$(mktemp -d /tmp/resolute-idrive.XXXXXXXX)
DOTFILES_VM_BASE_IMAGE=/tmp/resolute-idrive.GwFpXMjL/vm-resolute-20261216-211758/ubuntu-26.04-server-cloudimg-amd64.img DOTFILES_VM_SCOPE=idrive DOTFILES_VM_EVIDENCE_ROOT="$d" systemd-inhibit --what=sleep:idle --mode=block --why="Resolute provisioning replay" ./ansible/vm-resolute/run >"$d/run.log" 2>&1
```

Sanitized evidence from `vm-resolute-20261219-034512` (UTC) is recorded
here. For future runs omit the cached image variable after cleanup.

| IDrive role | OK | Changed | Failed |
| --- | ---: | ---: | ---: |
| Preview | 21 | 7 | 0 |
| First apply | 29 | 9 | 0 |
| Repeat | 19 | 0 | 0 |

The guest installed 1.16.0, preserved a customized startup entry, ran the
scan ACL service and showed active scan and health timers. The optional
credential timer remained disabled. The runner exited 1 in the ACL fixture
after these checks. A diagnostic diff on the restarted guest showed only
the position of the private.txt record changed after relinking.

With the fixture from `636014909729cd09f028df2824d49164a180c679`,
`bash tests/test_idrive_acl.sh` passed locally and on that guest.
`bash tests/test_idrive_snapshot.sh` also passed there.
`shellcheck -x ansible/vm-resolute/run ansible/vm-resolute/provision-guest.sh`
and `shellcheck tests/test_idrive_acl.sh` passed locally. The complete
runner was not repeated after the test-only correction. Desktop login,
authenticated backups, in-place recovery of the interrupted install and
full laptop recreation remain outside this replay.

## PR #11 review validation on 2026-12-18 (EST)

Clean Ubuntu 26.04 Server replay at
`6012cb1798e7bf9c58c25448c4cdcfc4da2a4bd8` with an empty worktree diff.
This supersedes the earlier incomplete IDrive replay. Sanitized results from
`vm-resolute-20261219-042811` (UTC) are recorded here. The temporary guest
contains an SSH key and must stay out of Git.

```sh
umask 077
d=$(mktemp -d /tmp/resolute-review.XXXXXXXX)
DOTFILES_VM_SCOPE=idrive DOTFILES_VM_EVIDENCE_ROOT="$d" systemd-inhibit --what=sleep:idle --mode=block --why="Resolute PR 11 validation" ./ansible/vm-resolute/run >"$d/run.log" 2>&1
```

| IDrive role | OK | Changed | Failed |
| --- | ---: | ---: | ---: |
| Preview | 24 | 7 | 0 |
| First apply | 32 | 9 | 0 |
| Repeat | 22 | 0 | 0 |
| Credential timer opt-in | 21 | 1 | 0 |
| Credential timer opt-out | 24 | 2 | 0 |

The runner reached `RESOLUTE_IDRIVE_REPLAY_COMPLETE` and exited 0.
The guest preserved customized startup settings, ran the scan ACL service,
passed ACL and archive fixtures, enabled and started the optional timer,
then stopped and disabled it while retaining the Dotbot link. This test
used no account or live credentials. Full Desktop recreation, authenticated
1.16.0 backups, older-version restores and interrupted install recovery
remain separate checks.

At `749d5ffc749af8f9d12b89165a86423b9e1b8461` the commands below passed
79 Python tests, both shell fixtures, clean install, syntax and lint checks.
The additional real named user and default group rejection fixtures passed
locally with `bash tests/test_idrive_acl.sh` and in the clean guest above.
[GitHub offline validation](https://github.com/JustBob81/dotfiles/actions/runs/50443719067)
passed on the replay revision.

```sh
d=$(mktemp -d)
export ANSIBLE_LOCAL_TEMP=$d/local ANSIBLE_REMOTE_TEMP=$d/remote
./ansible/run --syntax-check --provision-idrive
./ansible/run-resolute --syntax-check --profile full-recreation
XDG_DATA_HOME=$d/data hatch run test
bash tests/test_clean_install.sh
shellcheck -x tests/test_idrive_acl.sh tests/test_idrive_snapshot.sh tooling/idrive-snapshot ansible/vm-resolute/{run,provision-guest.sh}
git diff --check origin/main
```

The read-only Focal check at `03b243b1d25d54203984094856d22528cb7ba0f8`
ran `capture` and `records` from `tooling/idrive_acl.py` in memory on all
nine roots. All parsed successfully. After accounting for systemd's
inactive `linked` state, `./tooling/idrive-policy --diff` flagged only the
nine pre-change manifests. Verify fresh scheduled captures and their upload
before relying on them for recovery.

## Focal online ACL round trip on 2026-12-19 (EST)

At `0bad1dd319645693ceed5ed77f2f6c028c5b175a`, the desktop 1.15.0
client selected all 13 expected paths. The initial audit flagged nine
legacy ACL manifests. Private copies of both generations and their
respective SHA-256 lists were retained outside Git. This section is the
sanitized evidence. The following commands summarize the local checks
with private paths represented by variables.

```bash
# $d is a new private directory. Use a fresh destination for each run.
preserve_acl_set() {
    local copy=$1
    mkdir -m 700 "$copy" &&
    cp -p -- "$HOME"/IDriveACLs/*.acl "$copy/" &&
    (cd "$copy" && sha256sum -- *.acl > SHA256SUMS && sha256sum --check --quiet SHA256SUMS) &&
    (cd "$HOME/IDriveACLs" && sha256sum --check "$copy/SHA256SUMS")
}
set -e
umask 077
preserve_acl_set "$d/legacy"
python3 - <<'CHECK'
import json, subprocess
roots = json.load(open("config/idrive-acl-roots.json"))
units = [subprocess.check_output(
    ["systemd-escape", "--template=idrive-acl@.service", "--", root],
    text=True).strip() for root in roots]
subprocess.run(["systemctl", "--user", "start", *units], check=True)
CHECK
preserve_acl_set "$d/current"
./tooling/idrive-policy --check
```

The bundled CLI's **Start backup** reported 407,421 considered, nine
modified files uploaded, 407,412 already present and zero failures.
**Restore now** retrieved only `scan.acl` into a private test directory
after manual device verification. The original restore selection was
reinstated and verified. The 5,053-byte download matched the pre-upload
copy exactly. The restored manifest itself arrived with mode 0777 and
was restricted to 0600 after checking it was a single-link owned file.

```bash
cmp "$m" "$d/current/scan.acl"
chmod 600 "$m"
digest=$(awk '$2=="scan.acl"{print $1}' "$d/current/SHA256SUMS")
# Private staging copy only. Never run chmod against the source.
mkdir -m 700 "$d/stage"
cp -a -- "$HOME/scan" "$d/stage/"
chmod -R 700 "$d/stage/scan"
./tooling/idrive_acl.py recover "$d/stage/scan" "$m" --sha256 "$digest"
./tooling/idrive_acl.py recover "$d/stage/scan" "$m" --sha256 "$digest" --apply
./tooling/idrive_acl.py recover "$d/stage/scan" "$m" --sha256 "$digest" --apply
diff -qr --no-dereference "$HOME/scan" "$d/stage/scan"
./tooling/idrive-policy --check
```

Preview found 37 differences across 37 entries. Apply verified every ACL
and mode, repeat found zero differences, and content comparison passed.
Only the manifest came from the cloud. The test used a local copy of the
data. Older versions and the other eight manifests were not restored.

**Scheduler follow-up remains open.** The audit passed after the manual
job, but the bundled CLI reported IDrive Cron stopped under Others →
Services. The disabled legacy `idrivecron.service` references the absent
`/etc/idrivecron.pl`. Do not enable that obsolete unit. Verify the desktop
scheduler and observe an unattended successful backup before relying
on automatic uploads. No service configuration was changed during this test.
