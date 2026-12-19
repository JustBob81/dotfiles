#!/usr/bin/env bash
set -euo pipefail
umask 077
tool=$(realpath "$(dirname "$0")/../tooling/idrive-snapshot")
export HOME
HOME=$(mktemp -d)
trap 'rm -rf -- "$HOME"' EXIT
cd "$HOME"
mkdir Documents restored
"$tool" --probe
dir=Documents/IDriveSnapshots
tar --acls --xattrs --no-same-owner -xzpf "$dir/permission-test.tar.gz" -C restored
[[ $(stat -c %a restored/sample) == 700 ]]
[[ $(stat -c %a restored/sample/item) == 600 ]]
[[ $(readlink restored/sample/link) == item ]]
[[ $(cat restored/sample/item) == 'IDrive permission test' ]]
if "$tool" --authinfo; then exit 1; fi
printf 'plaintext fixture' > .authinfo.gpg
if "$tool" --authinfo; then exit 1; fi
mkdir mocks
printf '%s\n' '#!/bin/sh' 'echo "PGP RSA encrypted session key"' > mocks/file
chmod +x mocks/file
export PATH="$HOME/mocks:$PATH"
"$tool" --authinfo
archive=$dir/encrypted-authinfo.tar.gz
[[ $(stat -c %a "$archive") == 600 ]]
[[ $(tar -tzf "$archive") == .authinfo.gpg ]]
touch -d @1 "$archive"
inode=$(stat -c %i "$archive")
"$tool" --authinfo
[[ $(stat -c %Y "$archive") -gt 1 ]]
[[ $(stat -c %i "$archive") == "$inode" ]]
printf 'updated' > .authinfo.gpg
printf '%s\n' '#!/bin/sh' 'exit 1' > mocks/tar
chmod +x mocks/tar
if "$tool" --authinfo; then exit 1; fi
[[ $(/bin/tar -xOzf "$archive") == 'plaintext fixture' ]]
mv mocks/tar mocks/disabled
"$tool" --authinfo
[[ $(tar -xOzf "$archive") == updated ]]
mv .authinfo.gpg original
ln -s original .authinfo.gpg
if "$tool" --authinfo; then exit 1; fi
echo 'Snapshot fixtures passed'
