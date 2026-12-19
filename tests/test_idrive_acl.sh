#!/usr/bin/env bash
set -euo pipefail
umask 077
tool=$(realpath "$(dirname "$0")/../tooling/idrive_acl.py")
work=$(mktemp -d)
trap 'rm -rf -- "$work"' EXIT
cd "$work"
reject() {
    if "$@" >/dev/null 2>&1; then echo "Unexpected success: $1" >&2; exit 1; fi
}
"$tool" probe source
reject "$tool" probe source
mkdir stage
cp -R source/sample stage/
setfacl -Rb stage/sample
setfacl -k stage/sample
chmod -R 777 stage/sample
hash=$(sha256sum source/permissions.acl | cut -d' ' -f1)
recover=("$tool" recover stage/sample source/permissions.acl --sha256 "$hash")
reject "$tool" recover stage/sample source/permissions.acl --sha256 invalid --apply
"${recover[@]}"
[[ $(stat -c %a stage/sample/private.txt) == 777 ]]
mv stage/sample/readme.txt stage/saved
mkdir stage/sample/readme.txt
reject "${recover[@]}" --apply
rmdir stage/sample/readme.txt
mv stage/saved stage/sample/readme.txt
mkdir -m 755 source/sample/empty
"$tool" snapshot source/sample source/typed.acl
touch stage/sample/empty
reject "$tool" recover stage/sample source/typed.acl --sha256 "$(sha256sum source/typed.acl | cut -d" " -f1)" --apply
[[ $(stat -c %a stage/sample/empty) == 600 ]]
unlink stage/sample/empty
rmdir source/sample/empty
mkdir named
setfacl -m "u:$(id -u):r" named
reject "$tool" snapshot named named.acl
setfacl -b named
setfacl -m "d:g:$(id -g):r" named
reject "$tool" snapshot named named.acl
[[ ! -e named.acl ]]
for entry in 'user:12345:r--' 'default:group:12345:r--'; do
    sed "0,/^user::/s/^user::rwx/$entry\\nuser::rwx/" source/permissions.acl > named.acl
    reject "$tool" recover stage/sample named.acl --sha256 "$(sha256sum named.acl | cut -d' ' -f1)" --apply
done
sed '/^# type:/d' source/permissions.acl > legacy.acl
reject "$tool" recover stage/sample legacy.acl --sha256 "$(sha256sum legacy.acl | cut -d' ' -f1)" --apply
mv stage/sample/private.txt stage/outside
reject "${recover[@]}" --apply
ln -s ../outside stage/sample/private.txt
reject "${recover[@]}" --apply
unlink stage/sample/private.txt
ln stage/outside stage/sample/private.txt
reject "${recover[@]}" --apply
[[ $(stat -c %a stage/outside) == 777 ]]
unlink stage/outside
chmod 755 stage
reject "${recover[@]}" --apply
chmod 700 stage
"${recover[@]}" --apply
"${recover[@]}" --apply
[[ $(stat -c %a stage/sample/executable.txt) == 750 ]]
[[ $(stat -c %a stage/sample/private.txt) == 600 ]]
diff -r source/sample stage/sample
"$tool" snapshot stage/sample stage/permissions.acl
# Recursive getfacl follows directory order, which can change after relinking.
python3 - <<'CHECK'
from pathlib import Path

def blocks(directory):
    return sorted((Path(directory) / "permissions.acl").read_bytes().split(b"\n\n"))

if blocks("source") != blocks("stage"):
    raise SystemExit("Restored ACL records differ")
CHECK
cp stage/permissions.acl before-rejection.acl
ln -s private.txt stage/sample/link
reject "$tool" snapshot stage/sample stage/permissions.acl
cmp before-rejection.acl stage/permissions.acl
echo 'ACL fixtures passed'
