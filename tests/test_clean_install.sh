#!/usr/bin/env bash
# Rehearse a nonrecursive clone without network access or a real user profile.
set -euo pipefail
root=$(cd "$(dirname "$0")/.." && pwd)
work=$(mktemp -d)
trap 'rm -rf -- "$work"' EXIT
export HOME="$work/home" XDG_DATA_HOME="$work/home/.local/share"
export GIT_CONFIG_GLOBAL="$work/gitconfig" GIT_ALLOW_PROTOCOL=file
mkdir -p "$HOME"
git clone --quiet --no-hardlinks "$root" "$work/checkout"
for module in dotbot dotbot-sudo dotbot-snap dotbot/lib/pyyaml; do
    test -e "$root/$module/.git"
    if [[ $module == dotbot/lib/pyyaml ]]; then
        url=$(git config -f "$root/dotbot/.gitmodules" --get submodule.lib/pyyaml.url)
    else
        url=$(git config -f "$root/.gitmodules" --get "submodule.$module.url")
    fi
    git config --global "url.$root/$module.insteadOf" "$url"
done
# Include changes to the installer and link declarations before committing.
cp "$root/install" "$root/install.conf.yaml" "$work/checkout/"
for file in .profile .bashrc .bash_logout; do
    printf 'stock %s\n' "$file" > "$HOME/$file"
done
"$work/checkout/install" >/dev/null
for file in .profile .bashrc .bash_logout; do
    grep -Fxq "stock $file" "$XDG_DATA_HOME"/dotfiles-tools/backups/dotfiles-shell-startup/*/"$file"
    test -L "$HOME/$file"
done
"$work/checkout/install" >/dev/null
test -x "$HOME/.local/bin/prepare-gpg-migration-backup"
test -f "$HOME/.config/systemd/user/idrive-snapshot.timer"
test -L "$HOME/.config/systemd/user/idrive-acl@.service"
echo 'Clean clone, stock shell backup and repeat link passed'
