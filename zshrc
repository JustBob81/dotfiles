if [[ -z "${ADOTDIR:-}" ]]; then
  managed_antigen_home="${XDG_DATA_HOME:-$HOME/.local/share}/dotfiles-tools/antigen"
  if [[ -r "$managed_antigen_home/.dotfiles-managed" ]]; then
    export ADOTDIR="$managed_antigen_home"
  else
    export ADOTDIR="$HOME/.antigen"
  fi
fi

# Prefer the Ubuntu-managed Antigen package. Keep the old checkout as a
# fallback for existing installations where the package has not been applied.
if [[ -r /usr/share/zsh-antigen/antigen.zsh ]]; then
  source /usr/share/zsh-antigen/antigen.zsh
elif [[ -r "$HOME/antigen/antigen.zsh" ]]; then
  source "$HOME/antigen/antigen.zsh"
fi
if (( $+functions[antigen] )); then
  antigen init "$HOME/.antigenrc"
fi

source "$HOME/.dotfiles/tooling/disable-rvm-shell.sh"
export MISE_GLOBAL_CONFIG_FILE="$HOME/.dotfiles/config/mise/config.toml"
if [ -x "$HOME/.local/bin/mise" ]; then
  eval "$("$HOME/.local/bin/mise" activate zsh)"
fi

# Keep kube-ps1 available as a per-shell toggle, but start with its status
# hidden. Run `kubeon` in this shell to show context and namespace; `kubeoff`
# hides it again.
if (( $+functions[kube_ps1] && $+functions[kubeoff] )); then
  setopt prompt_subst
  PROMPT='$(kube_ps1)'$PROMPT
  kubeoff
fi

# fzf-tab already supplies fzf completion integration through Antigen. Keep
# fasd optional so a missing package does not produce shell startup errors.
if (( $+commands[fasd] )); then
  eval "$(fasd --init auto)"
fi

# fnm's multishell setup is only needed for interactive work. Avoid creating
# runtime symlinks for noninteractive zsh commands (including shell-command).
unset NVM_DIR
if [[ -x "$HOME/.local/bin/fnm" ]]; then
  export FNM_DIR="${XDG_DATA_HOME:-$HOME/.local/share}/fnm"
  eval "$("$HOME/.local/bin/fnm" env --use-on-cd --shell zsh)"
fi

if [[ -o interactive && -t 0 ]]; then
  export GPG_TTY="$(tty)"
fi

# Use Ubuntu's packaged versions of these plugins on Resolute.
if [[ -r /usr/share/zsh-autosuggestions/zsh-autosuggestions.zsh ]]; then
  source /usr/share/zsh-autosuggestions/zsh-autosuggestions.zsh
fi
if [[ -r /usr/share/zsh-syntax-highlighting/zsh-syntax-highlighting.zsh ]]; then
  source /usr/share/zsh-syntax-highlighting/zsh-syntax-highlighting.zsh
fi

if [ -x /opt/IDriveForLinux/bin/idrive ]; then
    alias idrive='/opt/IDriveForLinux/bin/idrive'
fi
