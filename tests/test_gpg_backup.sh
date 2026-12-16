#!/usr/bin/env bash
# Test only with a synthetic identity and a temporary home on tmpfs.
set -euo pipefail
umask 077
helper=$(realpath "$(dirname "$0")/../tooling/prepare-gpg-migration-backup")
if [[ ! -w /dev/shm || $(findmnt -n -o FSTYPE -T /dev/shm) != tmpfs ]]; then
    echo 'Requires writable tmpfs for disposable GPG identity' >&2
    exit 77
fi
work=$(mktemp -d /dev/shm/gpg-test.XXXXXXXX)
export HOME="$work" GNUPGHOME="$work/.gnupg" XDG_RUNTIME_DIR="$work"
cleanup() {
    gpgconf --homedir "$GNUPGHOME" --kill gpg-agent || true
    rm -rf -- "$work"
}
trap cleanup EXIT
mkdir "$GNUPGHOME"
command gpg --batch --pinentry-mode loopback --passphrase '' --quick-generate-key 'Disposable Test <test@example.invalid>' rsa2048 sign,encr 1d 2>/dev/null
fpr=$(command gpg --batch --with-colons --list-secret-keys 2>/dev/null | awk -F: '$1=="fpr" {print $10}')
printf 'test only\n' | command gpg --batch -r "$fpr" --encrypt -o "$HOME/.authinfo.gpg"
# Test pinentry without touching the user's agent or putting a password in argv.
head -c 32 /dev/urandom | base64 > "$work/test-pass"
gpg() {
    command gpg --batch --no-tty --pinentry-mode loopback --passphrase-file "$HOME/test-pass" "$@"
}
export -f gpg
ln -s "$work" "$work/key-recovery"
if bash "$helper" "$fpr" 2>/dev/null; then exit 1; fi
unlink "$work/key-recovery"
bash "$helper" "$fpr" </dev/null
mkdir "$work/moved"
cp "$work"/key-recovery/* "$work/moved/"
cd "$work/moved"
sha256sum --check --status ./*.sha256
test "$(stat -c %a ./*.gpg)" = 600
test "$(stat -c %a ./*.sha256)" = 600
test -z "$(find "$work" -maxdepth 1 \( -name '.gpg-archive.*' -o -name 'gpg-key-migration.*' \) -print)"
echo 'Isolated GPG recovery and portable checksum passed'
