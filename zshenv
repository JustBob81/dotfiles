# .zshenv is read by every zsh process, including shell commands and scripts.
# Keep it limited to inexpensive environment variables and PATH entries.
if [ -d "$HOME/.local/bin" ]; then
    PATH="$HOME/.local/bin:$PATH"
fi

export RIG_MODE=user

# Keep shared Node CLI tools independent of individual fnm installations.
export PNPM_HOME="${XDG_DATA_HOME:-$HOME/.local/share}/laptop-tools/pnpm-home"
export PATH="$PNPM_HOME/bin:$PATH"

# Add krew to Path
export PATH="${KREW_ROOT:-$HOME/.krew}/bin:$PATH"

export PIPENV_VENV_IN_PROJECT=1
export GPGKEY=C139069E66B8E5C6
if [ -d "$HOME/.yarn/bin" ]; then export PATH="$PATH:$HOME/.yarn/bin"; fi
