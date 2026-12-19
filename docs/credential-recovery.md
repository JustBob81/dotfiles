# Credential and secret recovery

This document describes what should be recreated, restored, or signed into on a
new laptop. Dotfiles may declare software, directories, permissions, and lookup
configuration. It must not contain password vault exports, private SSH/GPG keys,
tokens, or decrypted authentication files. Those are restored manually from
their appropriate secure source.

## Where each secret belongs

| Data | Recovery approach | Automated setup boundary |
| --- | --- | --- |
| Website passwords and browser autofill | LastPass vault; install the Firefox extension, then sign in and complete MFA | Ansible installs the removable extension policy only; it never signs in |
| Emacs service credentials | Optional `~/.authinfo.gpg`, for services Emacs needs | Dotfiles may configure Emacs `auth-source`; the encrypted file is restored separately |
| GitHub and SSH access | Prefer a new key per laptop; register its public key with GitHub and other services, then verify access before cloning private repositories | Ansible may create `~/.ssh`, install a reviewed `config`, and set permissions; it does not generate, upload, or copy private keys |
| GPG signing/encryption identity | Import the existing key only when continuity is required; otherwise create a new key and re-encrypt data | Never provision secret key material or passphrases from Ansible/Git |
| Codex and cloud CLI sessions | Sign in again on the new device | No token/session directories are copied or committed |

The LastPass Firefox extension comes from Mozilla Add-ons. Its installation is
declared through Firefox policy, but LastPass login and MFA are interactive
steps ([LastPass instructions](https://community.lastpass.com/kb/articles/39-install-and-log-in-to-the-lastpass-browser-extension%EF%BB%BF)).
The extension being installed does not restore browser history, cookies, or a
Firefox profile.

## Emacs `auth-source`

Emacs `auth-source` reads `~/.authinfo.gpg` by default, alongside other supported
backends ([GNU Emacs Authentication manual](https://www.gnu.org/software/emacs/manual/html_node/emacs/Authentication.html)).
Use this file only for credentials Emacs itself needs, such as a service token or
TRAMP login; keep the full website-password collection in LastPass. Treat the
unencrypted authinfo text as secret and never print it into terminal logs, shell
history, screenshots, or Git.

`~/.authinfo.gpg` needs its decryption material: a matching secret key if it is
encrypted to a public-key recipient, or the passphrase if it is symmetrically
encrypted. The GPG key used for commit signing may not have an encryption-capable
key or subkey; inspect its capabilities before relying on public-key encryption.
Choose one of these migration paths while the old laptop is still available:

1. **Preserve the GPG identity:** make a protected backup of its secret key and
   revocation certificate, store that backup separately from the encrypted
   authinfo file, and keep the key passphrase recoverable through an independent
   channel. Import and test the backup on a disposable profile before relying on
   it. GnuPG recommends protecting the secret-key backup and revocation
   certificate ([GnuPG manual](https://www.gnupg.org/gph/en/manual.pdf)).
2. **Rotate the identity:** create a new GPG key on the new laptop, decrypt the
   old authinfo file on a trusted machine, re-encrypt it to the new key, and
   verify decryption before retiring the old key. Do not put the plaintext
   intermediate in the dotfiles checkout or backup set.

For symmetric encryption, preserve and recover the file's passphrase separately
from the ciphertext; use a public-key recipient if you want key-based decryption
and multi-recipient recovery.

Back up the encrypted `~/.authinfo.gpg` ciphertext (for example, through the
reviewed IDrive backup set) and test restoring it. The reviewed cloud copy
of `~/key-recovery/` holds independently encrypted GPG archives and checksums.
Keep the archive passphrase in LastPass. Verify access to the vault and MFA
from another device without relying on this laptop or the encrypted files.
Keep a separate offline recovery copy and test it before retiring Focal.
Never include unencrypted key exports or the archive passphrase in IDrive.

## Create a portable recovery archive

After Dotbot links the commands, use `~/.local/bin/prepare-gpg-migration-backup`
from a terminal as the desktop user. The older standalone home script is
outside repository management. Prefer the linked command. It asks for the
full primary fingerprint, requires a matching revocation certificate and
tests both signing and decryption of the existing encrypted authinfo file.
No Ansible play or timer exports keys.

The helper stages plaintext only under the tmpfs runtime directory, tests
the recovered secret key in an isolated GPG home and publishes encrypted
output in `~/key-recovery`. Keep the archive passphrase in a separate vault.
Copy each new archive with its matching checksum file to the offline USB.
From the destination directory, run `sha256sum --check ./ARCHIVE.gpg.sha256`
with the new sidecar name. Compare the digest against a separate trusted
copy and test recovery before relying on it.

Older sidecars contain obsolete temporary paths. Leave those pairs intact.
Use the verified relative `SHA256SUMS` file on the December 16 USB or the
policy checker for those pairs. A digest alone cannot prove key usability.

Run `bash tests/test_gpg_backup.sh` in a session with a working GPG agent
and writable tmpfs. It creates its own short-lived identity and encrypted
fixture. The offline Hatch suite stays independent of GPG agent access.

## SSH keys

For GitHub, server, and cloud access, generate a distinct SSH key on the new
laptop and add its public key to the relevant account before cloning private
repositories or using SSH remotes. Verify GitHub access with
`ssh -T git@github.com`. This avoids carrying old private keys to every machine
and makes revocation per-device. SSH-agent handles key use; `authinfo.gpg` is
not a format for private key files.

If a specific SSH identity must be preserved, transfer it only in a separately
encrypted backup, restore it manually, set the private-key file to mode `0600`
and its `.ssh` directory to `0700`, then verify the identity before deleting
temporary copies. Keep public keys, private keys, and `known_hosts` distinct:
public keys can be registered, private keys stay secret, and host keys should be
verified rather than blindly copied from an untrusted source.

The Resolute test VM used a temporary, read-only GitHub deploy key for the private
`emacs.d` clone. Remove that deploy key from GitHub and delete the VM's private
key when it is no longer needed. Never put it in the DOTFILES seed ISO.

## Before reinstalling

The [migration readiness checklist](ubuntu-resolute-laptop-install-runbook.md#gate-ready-to-erase-focal)
requires independent recovery of credentials while the existing laptop is
still available. Verify account access and MFA recovery from another trusted
device; verify the IDrive encryption credential against an actual restore;
test GPG decryption and GitHub access without printing secrets. Confirm
encrypted authinfo and necessary key recovery copies are usable outside the
disk being replaced. Record only success/failure and the validation scope.

## Fresh-machine checklist

1. Restore the dotfiles checkout and install the declared packages and tools.
2. Apply the Firefox LastPass extension policy, open Firefox, sign in to LastPass,
   and complete MFA. Confirm the extension is enabled.
3. Either create new SSH/GPG identities or restore protected key backups through
   the manual recovery path above. Register new public keys with their services.
4. Restore `~/.authinfo.gpg` ciphertext and verify Emacs can use a non-sensitive
   test credential without displaying its secret.
5. Sign in again to Codex and other cloud tools. Do not copy their local token or
   session directories from the old machine.
6. Restore a sample file from IDrive and separately confirm recovery access to
   the encryption key/passphrase needed for secret backups.

These secret-transfer steps have not yet been rehearsed on a fresh laptop. The
Resolute VM verified LastPass extension installation/use and Emacs/Codex
provisioning, but did not restore the user's GPG key, authinfo file, or long-lived
SSH identities.

### Offline USB verification, 2026-12-16

Focal, base `8019050dd74bfd98c874ee37e67e6c830a4eeb16` with working tree
changes. The former 4 GB Lubuntu installer became a dedicated GPT/ext4
volume labeled `RECOVERY`. The separate Ubuntu installer was unchanged.
The one-time command was `/usr/bin/python3 /tmp/tmp.sTuoElqyRq/usb.py format`.
This was destructive setup for that device only. Do not rerun it to verify
or refresh backups.

After unmounting and remounting, both encrypted archives matched their
sources byte for byte. The private directory was 0700 and files were 0600.
Inside `key-recovery/`, `sha256sum --check --status SHA256SUMS` passed using
relative filenames. The volume was unmounted and checked with
`lsblk -e7 -o NAME,SIZE,FSTYPE,LABEL,MOUNTPOINT`. This entry is the sanitized
evidence. The archives are encrypted individually. No passphrase, archive
contents or key material is stored in this guide. Refresh the offline copy after changing keys.

### Offline credential rehearsal, 2026-12-16

Focal base `8019050dd74bfd98c874ee37e67e6c830a4eeb16` with working tree
changes. This entry is the sanitized record of a one-time test. Device names
and the temporary script path below are historical. Check the device identity
again before any future mount.

- `udisksctl mount -b /dev/sdb1 --options ro` mounted RECOVERY. Both encrypted
  archives matched the portable SHA-256 list and local copies.
- `cmp ~/.authinfo.gpg ~/idrive-restore-test/.authinfo.gpg` passed.
- `/usr/bin/python3 /tmp/tmp.WKYES9wPrs/rehearse.py` decrypted the December 13
  archive, verified the four expected members and imported the secret key
  into an empty temporary GnuPG home on tmpfs. Primary and subkey fingerprints
  matched the archived public key and a copy of the local public keyring.
  Corresponding keygrips existed locally. GPG reported successful decryption
  of the restored credential file to `/dev/null`. The temporary agent stopped
  and the temporary home was removed.
- `udisksctl unmount -b /dev/sdb1` succeeded. The December 7 archive was
  checksum-verified only. Signing, ownertrust import, revocation and a
  Resolute desktop rehearsal were outside this test.
