#!/usr/bin/env bash
set -euo pipefail
mkdir -p "$HOME/vm-results" "$HOME/.dotfiles"
exec > >(tee "$HOME/vm-results/provision.log") 2>&1
phase() { printf '%s\n' "$1" | tee "$HOME/vm-results/phase"; }
trap 'printf "%s\n" "$?" > "$HOME/vm-results/exit-status"' EXIT

phase 'Verify fresh Ubuntu Resolute cloud image'
date -u
cat /etc/os-release
# shellcheck source=/etc/os-release
. /etc/os-release
test "${VERSION_CODENAME:-}" = resolute
python3 -c 'import sys; assert sys.version_info >= (3, 9), sys.version'
(cd /tmp && sha256sum --check dotfiles-snapshot.sha256)
tar -xzf /tmp/dotfiles-snapshot.tar.gz -C "$HOME/.dotfiles"
cd "$HOME/.dotfiles"

phase 'Install declared shared bootstrap prerequisite'
sudo apt-get update
sudo env DEBIAN_FRONTEND=noninteractive apt-get install -y direnv

phase 'Bootstrap project controller'
./bootstrap-tools --apply | tee "$HOME/vm-results/shared-tools-first.json"
./bootstrap-tools --apply | tee "$HOME/vm-results/shared-tools-repeat.json"
python3 - <<'PY'
import json
from pathlib import Path
report = json.loads((Path.home() / 'vm-results/shared-tools-repeat.json').read_text())
assert report['changed'] is False and report['changes'] == [], report
PY
export PATH="$HOME/.local/bin:$PATH"
command -v hatch | tee "$HOME/vm-results/hatch-command.txt"
./ansible/bootstrap-resolute | tee "$HOME/vm-results/controller-bootstrap.log"
./ansible/run-resolute --syntax-check | tee "$HOME/vm-results/syntax-check.log"

if [[ ${1:-baseline} == idrive ]]; then
    phase 'Check IDrive provisioning on a clean guest without account access'
    if dpkg-query -W idriveforlinux >/dev/null 2>&1; then exit 1; fi
    tar -xf /tmp/dotbot.tar
    tar -xf /tmp/pyyaml.tar
    .hatch-resolute/bin/python dotbot/bin/dotbot -c install.conf.yaml --only link
    export ANSIBLE_CONFIG="$PWD/ansible/resolute.cfg"
    play=(.hatch-resolute/bin/ansible-playbook -i ansible/inventories/local.yml
          ansible/resolute.yml --tags idrive_tools -e '{"laptop_manage_idrive":true}')
    "${play[@]}" --check --diff | tee "$HOME/vm-results/check.log"
    phase 'Install IDrive and inspect the user timers'
    "${play[@]}" | tee "$HOME/vm-results/apply-first.log"
    test -x /opt/IDriveForLinux/idriveforlinux
    entry="$HOME/.config/autostart/idriveforlinux.desktop"
    test -s "$entry"
    printf '\n# Keep local startup preferences\n' >> "$entry"
    sha256sum "$entry" > "$HOME/startup.sha256"
    phase 'Check IDrive convergence and preserve a modified startup file'
    "${play[@]}" | tee "$HOME/vm-results/apply-repeat.log"
    grep -Eq 'localhost .*changed=0 .*unreachable=0 .*failed=0' "$HOME/vm-results/apply-repeat.log"
    sha256sum -c "$HOME/startup.sha256"
    systemctl --user is-active idrive-backup-health.timer
    if systemctl --user is-enabled --quiet idrive-snapshot.timer; then exit 1; fi
    mkdir -p "$HOME/scan"
    systemctl --user is-active idrive-acl@scan.timer
    systemctl --user start idrive-acl@scan.service
    test -s "$HOME/IDriveACLs/scan.acl"
    bash tests/test_idrive_acl.sh
    bash tests/test_idrive_snapshot.sh
    phase 'RESOLUTE_IDRIVE_REPLAY_COMPLETE'
    exit 0
fi

phase 'Check mode against fresh Resolute'
printf '\n' | ./ansible/run-resolute --check | tee "$HOME/vm-results/check.log"

phase 'First package-baseline application'
printf '\n' | ./ansible/run-resolute --apply --install-packages | tee "$HOME/vm-results/apply-first.log"

phase 'Repeat package-baseline application and verify convergence'
printf '\n' | ./ansible/run-resolute --apply --install-packages | tee "$HOME/vm-results/apply-repeat.log"
python3 - <<'PY'
from pathlib import Path
import re
text = (Path.home() / 'vm-results/apply-repeat.log').read_text()
assert re.search(r'localhost\s*:\s*ok=\d+\s+changed=0\s+unreachable=0\s+failed=0', text), text[-4000:]
PY
phase 'RESOLUTE_PROFILE_REPLAY_COMPLETE'
df -h /
