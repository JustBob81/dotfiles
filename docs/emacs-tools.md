# Emacs and Codex recovery

`config/emacs-tools.json` declares the complete private Emacs checkout, native
binaries and Snap policy. `bootstrap-emacs` uses system Python's standard library;
the Ansible `emacs_tools` role calls it as the laptop user. Auditing is the default.
Provisioning requires `--provision-emacs`; it does not imply general package
upgrades, shared Python provisioning, or authentication.

## Ownership and preservation

All Emacs configuration, local Lisp modules, adapter launcher, version manifest,
and temporary package patch remain in `~/.emacs.d`. Dotfiles only provisions them:

- `origin`: `git@github.com:JustBob81/emacs.d.git` (requires private Git access).
- `upstream`: `https://github.com/purcell/emacs.d.git`.
- Fresh clones retain full Git history and initially check out the reviewed
  `initial_revision` in detached HEAD state. Create a working branch manually
  before editing a fresh clone. Existing checkouts keep their HEAD, branch,
  local changes and history. Provisioning never fetches, resets or merges them.
- Missing remotes are added; differing existing URLs require manual resolution.
- The superseded emacs-local repository is historical only. It is neither read,
  cloned nor linked by this integration.

### Private Git access on a fresh machine

For a full laptop migration, follow the Resolute install runbook and authorize
the laptop's SSH public key with the GitHub account. That key already grants
access to the private `emacs.d` repository, so no additional deploy key is
needed. Keep the key loaded in the SSH agent for the Ansible preflight and clone.

For a temporary VM or a standalone Emacs install where you do not want to grant
general account access, use a repository-specific **read-only deploy key**:
create the key in the guest, display only its `.pub` file, and add it to the
private `emacs.d` repository (Repository Settings → Deploy keys; leave write
access disabled). Do not add the private key, `.ssh` directory, or GitHub
credentials to dotfiles or the VM seed. Do not overwrite an existing SSH key;
choose a separate filename or use an already authorized key.

For this restricted-access path, create a key with a distinct filename if the
default already exists, register only its public key as a read-only deploy key,
and verify it before provisioning. After the selected SSH key has read access,
run `./bootstrap-mise-tools --apply` before a direct `./bootstrap-emacs --apply`,
or use the Ansible `--provision-emacs` path, which provisions Mise first. If you
used a temporary deploy key, remove it from GitHub and delete the private key
from the guest after cloning if no further remote access is needed. Keep the VM
disk private while it contains the private Emacs checkout.

When the checkout is absent, both Ansible profiles run a bounded, noninteractive
`git ls-remote` preflight before making provisioning changes. `--check` reports
whether GitHub host-key trust, SSH authentication, and repository read access are
ready; it never prompts, creates a key, uploads a key, or changes GitHub settings.
The preflight distinguishes an untrusted host key, missing/unauthorized SSH
access, and unavailable network access, and prints the matching recovery steps. Run
`./bootstrap-emacs --check-repository-access` to inspect this prerequisite alone.
Keep the SSH agent loaded in the same terminal used to run Ansible, so the clone
can use the key after the preflight succeeds.
If Git is not installed yet, apply the Minimal profile first, then rerun the
Full Recreation check. The preflight stops before provisioning changes when it
cannot verify private repository access.

Conflicting destinations, broken links and different tool versions stop
application rather than being overwritten. Matching existing native tools are
adopted in place. The Emacs repository's `tools/install-local.py` owns links for
`~/.local/bin/codex-acp` and `$XDG_CONFIG_HOME/codex-acp/versions.env` (default
`~/.config`). Its conflict checks are preserved. No configuration sources or
installed packages are copied into dotfiles.

## Installation policy

Emacs is the classic Snap tracking `latest/stable`. The installed metadata was
31.1, classic, on November 16, 2026. An existing installation is preserved without
refresh; a different readable channel or confinement requires review. An unreadable
tracking channel produces a warning: verify `snap list emacs` locally. The opt-in
role ensures `git`, `patch`, and `snapd` are installed, and installs Emacs only if
missing. Snap service availability is required on a fresh machine.

Standalone Codex 0.167.0 is exposed at `~/.local/bin/codex`, independently of
NVM and system Node. Fresh provisioning downloads the complete native release
package, including its helper binaries and sandbox resources, verifies the pinned
archive and executable SHA-256, and keeps the layout intact. Shared Mise is
provisioned independently by `bootstrap-mise-tools` and consumed here for the ACP
runtime. Managed Codex downloads live under `$XDG_DATA_HOME/emacs-tools` (default
`~/.local/share/emacs-tools`). Existing matching installations retain their current
locations. The Codex archive checksum was
checked against the release asset metadata; these pins require explicit review
when updating versions.

Node and adapter versions are read as data exclusively from emacs.d's
`tools/codex-acp/versions.env`. They are deliberately not duplicated in this policy.
Provisioning runs the equivalent of these commands from `~/.emacs.d`:

```sh
python3 tools/install-local.py
. "${XDG_CONFIG_HOME:-$HOME/.config}/codex-acp/versions.env"
MISE_NO_CONFIG=1 ~/.local/bin/mise install \
  "node@$NODE_VERSION" \
  "npm:@agentclientprotocol/codex-acp@$CODEX_ACP_VERSION"
```

Cold package.el installation is bounded at 900 seconds; steady-state startup
validation remains bounded at 300 seconds. Timeouts retain diagnostic output and
terminate the startup process group.

The implementation removes inherited `MISE_*` overrides before provisioning and
sets `MISE_NO_CONFIG=1` and `CODEX_PATH=~/.local/bin/codex`. The existing launcher
selects the isolated runtime, ignores project/global Mise configuration and
preserves the caller's working directory. No shell activation, global Mise
configuration, NVM changes, or system Node changes are needed.

Emacs startup lets package.el/MELPA install agent-shell and its Emacs dependencies.
The adapter is the npm package; the Emacs package is never installed through npm
or Mise. After installation the provisioner inspects the per-Emacs package folder.
Only agent-shell 20261107.1445 on Emacs 31+ qualifies for the repository's temporary
four-warning patch. It checks the patch in forward/reverse dry-run mode and invokes
the version-guarded `tools/agent-shell/apply-fixes.el` only when patching or
recompilation is needed. Different/multiple package versions produce a review
warning; they are preserved without applying the old patch or downgrading. Inspect
newer source for upstream fixes and run regression tests. Modified supported
source that matches neither patch state is a conflict. Connectivity did not depend
on this warning patch.

## Apply and verify

From dotfiles in a normal terminal:

```sh
./bootstrap-emacs                         # audit only
./ansible/run --syntax-check
./ansible/run --check --provision-emacs
./ansible/run --apply --provision-emacs
./ansible/run --apply --provision-emacs    # expect changed=0
./bootstrap-emacs --validate
```

For an existing Snap, the user-only `./bootstrap-emacs --apply` is also available.
It refuses to install the privileged Snap itself. Authentication is a separate
manual step: run `~/.local/bin/codex` and sign in as prompted. Never put credentials
in policy, inventory, environment files tracked in Git, or this repository. See
[the official Codex CLI instructions](https://learn.chatgpt.com/docs/codex/cli).
After sign-in:

```sh
./bootstrap-emacs --validate-acp
```

This probe sends only ACP `initialize` and `session/new`, then closes the process;
it never sends a model prompt. Session creation can create local runtime/session
state, which stays outside Git. In Emacs, visit a project and use `M-x agent-shell`
or `C-c C-a`. Confirm the project directory and authenticated connection.
`C-c a` remains Org agenda.

The requested regression commands, from `~/.emacs.d`, are:

```sh
sh tests/test-startup.sh
emacs -Q --batch -l early-init.el -l init.el \
  -l tests/init-sessions-tests.el \
  -l tests/agent-shell-compat-tests.el \
  --eval '(setq kill-emacs-hook nil)' \
  -f ert-run-tests-batch-and-exit
```

The validation wrapper first verifies the Snap launcher and additionally runs the
startup shell script with `sh -e`: invoking it with plain `sh` bypasses its shebang's
`-e`, allowing a failed Emacs launch to print “Startup successful.” A zero exit
from that plain shell command alone is insufficient evidence.

## Recovery limits

See [validation evidence](validation.md#emacscodex-evidence) for the recorded VM
results and the scope of private Git access, ACP and ERT tests. Top-level
selections are declared, not a lock of Snap, MELPA or transitive runtime
packages. Preserve Custom settings, histories, sessions, data and credentials
separately. Review the agent-shell patch guard before changing its pin; do not
downgrade merely to apply an old patch. For recovery of credentials use
[credential recovery](credential-recovery.md).
