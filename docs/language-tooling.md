# Language tooling

Use the tracked manifests in `config/` for exact versions, sources and checksums.
The examples and migration observations below describe the reviewed profile;
consult those manifests before updating pins. Ubuntu owns system interpreters;
project managers own project lockfiles. Directory entry must not download or
install tools. See [update management](update-management.md) for pin changes.

| Language | Runtime manager | Project dependency ownership |
| --- | --- | --- |
| Python | Standalone Python and Hatch | Hatch, Pipenv, PDM, Poetry or pip-tools by project |
| Node.js | fnm | Project npm/pnpm/Yarn lockfile |
| Ruby | Mise | Bundler/Gemfile.lock |
| R | Rig (matching system R fallback on Focal) | CRAN renv |

## Python, pipx, Hatch and project environments

### Ownership

- Ubuntu owns `/usr/bin/python3` and the `direnv` package.
- `config/shared-python-tools.json` declares the independent Python archive,
  checksum, install location, pipx version, and shared application versions.
- pipx owns shared Python applications: Hatch, PDM, Poetry, pip-tools, Pipenv,
  python-lsp-server, and yamllint are available as user commands to all projects.
- Hatch owns the private Python 3.9 distribution used by WaterRA.
- Hatch owns each project's `.hatch` virtual environment.
- direnv selects the project environment and unloads it on leaving the directory.

The bootstrap does not require uv, pipx, Hatch, PDM, Poetry, or Ansible. It uses
the installed Ubuntu Python standard library. It never uses sudo or installs system packages.
The Ansible role calls the same bootstrap, avoiding two provisioning implementations.

### Current profile and provenance

The reviewed profile is Linux x86_64, CPython 3.12.16, Hatch-managed Python 3.9,
pipx 1.17.6, Hatch
1.18.2, PDM 2.29.7, Poetry 2.5.1, pip-tools 7.7.0, Pipenv 2026.10.4,
python-lsp-server 1.15.0, and yamllint 1.38.0. These are explicit version
decisions, not rolling
requests for the latest release. Their declared command names are in the
manifest because some package names differ from their commands (`pip-tools`
provides `pip-compile` and `pip-sync`; `python-lsp-server` provides `pylsp`).
The PDM, Poetry, pip-tools, Pipenv, and python-lsp-server pins were checked
against their upstream [PDM changelog](https://pdm-project.org/en/latest/dev/changelog/),
[Poetry release history](https://github.com/python-poetry/poetry/releases),
and [PyPI release records for pip-tools](https://pypi.org/project/pip-tools/),
[Pipenv](https://pypi.org/project/pipenv/),
[python-lsp-server](https://pypi.org/project/python-lsp-server/), and
[yamllint](https://pypi.org/project/yamllint/).
The relocatable Python archive and SHA-256 come from the upstream
[python-build-standalone release assets](https://github.com/astral-sh/python-build-standalone/releases/expanded_assets/20261026).
The source is the same distribution previously downloaded by uv. Archive checksums
are verified before extraction; paths and links are checked before extraction.

The historical `~/.local/share/dotfiles-tools/python/...` location is deliberately
retained as the declared persistent location because existing tools depend on it.
The directory name does not make it a project virtual environment. On a fresh
installation the bootstrap recreates it directly; uv is not involved. Existing
interpreters with the matching version are adopted, not overwritten or claimed
to have undergone a new archive-integrity check.

pipx itself gets a separate versioned environment under
`~/.local/share/laptop-tools/pipx-1.17.6`. Its shared command is published to
`~/.local/bin/pipx`, setting `PIPX_HOME`, `PIPX_BIN_DIR`, and
`PIPX_DEFAULT_PYTHON` before invoking pipx. The existing `~/.local/pipx` application
home is retained so older application environments remain visible. Every managed
application environment uses the declared standalone Python; unrelated pipx
environments remain untouched. Pyenv initialization has been removed from shell
startup and fresh setup. The existing `~/.pyenv` checkout and its Python versions
are retained as an inert local recovery copy. All managed pipx apps now use the
declared standalone Python. WaterRA is the only Python project selected for the
fresh-laptop setup. Its Pipenv environment was migrated to Hatch-managed Python
3.9.25; the Pipfile requires Python 3.9, and the original patch release was not
recorded, so this does not claim exact interpreter reproduction. Its former
pyenv environment remains in the laptop-tools backup directory. The earlier
`advent_code_2021` migration is historical only; that project and the other
outdated Pipenv projects are excluded from the setup plan. Their source
directories were archived and then deleted at the user's request.

`XDG_DATA_HOME`, when set, determines the data-directory prefix. Backups are
stored under that prefix's `laptop-tools/backups`. A pre-existing pipx launcher
or managed app command is backed up before replacement; an existing managed
application environment is backed up before a required reinstall. Unrelated pipx
apps are neither reinstalled nor removed. Their old interpreter/shared-pip
dependencies require separate review.

### Fresh laptop sequence

The bootstrap covers Linux x86_64. On a fresh Resolute laptop follow
[installation](installation.md) and the separate `ansible/bootstrap-resolute`
controller; the commands below show the common user-tool bootstrap and the
controller bootstrap. Do not use the Focal playbook on Resolute.

```sh
sudo apt-get install git python3 ca-certificates direnv
# Clone this repository, then enter it.
./bootstrap-tools              # audit only: no downloads or installs
./bootstrap-tools --apply      # user-local Python, pipx, CLIs and project runtimes
export PATH="$HOME/.local/bin:$PATH"
./ansible/bootstrap-resolute   # Resolute only; creates .hatch-resolute
# Review .envrc and its helper before authorizing.
direnv allow
./ansible/run-resolute --syntax-check
./ansible/run-resolute --check
```

The normal shell also needs its direnv hook. Existing dotfiles include the hook
through Antigen; a fresh shell can temporarily enable it with
`eval "$(direnv hook bash)"` or `eval "$(direnv hook zsh)"`, matching the shell.
Until the shell is configured, `hatch run syntax` and `hatch run preview` work
without depending on automatic activation. The earlier manual uv installation
and project `.venv-ansible` are not required for this sequence.

### Existing Focal laptop preview and application

```sh
./bootstrap-tools
./ansible/run --check --provision-tools
./ansible/run --apply --provision-tools
./ansible/run --apply --provision-tools
```

The default Ansible run audits shared tools only. `--provision-tools` opts into
provisioning; check mode reports proposed drift but never invokes bootstrap
application. `--install-packages` remains a separate option. If `direnv` is
missing, install the declared system prerequisite through APT first (or opt into
Ansible's package role); the bootstrap stops before user-tool provisioning.

The existing laptop's managed pipx applications now match policy: Hatch 1.18.2,
PDM 2.29.7, Poetry 2.5.1, pip-tools 7.7.0, Pipenv 2026.10.4,
python-lsp-server 1.15.0, and yamllint 1.38.0, all using the declared Python
3.12.16. The audit reports no changes and no missing system packages. When a
managed app's interpreter changes, the bootstrap backs up its environment and
command links, uninstalls that pipx environment, and recreates it with the declared
Python; pipx `--force` alone would not change the interpreter. Fresh-machine
archive download/extraction passed on the corrected Focal guest; see
[validation](validation.md#focal-clean-replay). Combined Resolute Full
Recreation remains outstanding.

For WaterRA, `layout_pipenv` reads `python_version` from the Pipfile and sets
`PIPENV_PYTHON` to the matching Hatch-managed runtime. Run
`./bootstrap-tools --apply` before entering WaterRA on a fresh machine.
Hatch selects the patch release within each declared Python minor line; the
WaterRA Pipfile pins Python 3.9, not the interpreter patch version or archive
hash. With the pinned Hatch release, the 3.9 distribution currently resolves to
Python 3.9.25. The original WaterRA patch release is unknown, so pinning 3.9.25
now would create false precision rather than improve historical reproducibility.
Existing environments are left as they are. If a project
environment is missing, direnv reports that and
does not install project dependencies on directory entry; create and sync it
explicitly after reviewing the lockfile.

One compatibility edge is known on the current profile: Pipenv 2026.10.4 bundles
a pip runner requiring Python 3.10+, so `pipenv sync` cannot install a Python 3.9
environment. For a locked Python 3.9 project, use its selected Hatch interpreter
to create `.venv`, export locked requirements with hashes using
`pipenv requirements --dev --hash`, and install them with that environment's pip
and `--require-hashes`. This preserves the lockfile and uses pip compatible with
Python 3.9. This was used to migrate `waterRA`; `pip check` passed. Historical migration only: the Python
3.10 `advent_code_2021` lock included `lazy-object-proxy==1.6.0`, which builds
from source on that interpreter. Its legacy build expects `pkg_resources`,
removed from setuptools 82, so sync requires a temporary build constraint such
as `setuptools<82` via `PIP_BUILD_CONSTRAINT`. This was used for the migration;
`pip check` passed. Neither migration changed its Pipfile or lockfile. Previous
and failed venvs are preserved under
`~/.local/share/laptop-tools/backups/python-project-venvs/` (or the equivalent
`XDG_DATA_HOME` location).

WaterRA's Pipfile and lockfile remain in its project directory; they are not
copied into dotfiles. A fresh restore needs those project files as well as this
repository. The `advent_code_2021` build-constraint note above records its prior
migration only; it is not part of fresh-machine provisioning.

On 2026-11-28, WaterRA's restored `Pipfile`, `Pipfile.lock`, and `tweets.sql`
were checked against the originals; the lockfile and 2 GB SQL file hashes
matched. A separate venv built from the restored Pipfile and lockfile using the
current Hatch-managed Python 3.9 distribution installed successfully, and
`pip check` reported no broken requirements. The interpreter reported Python
3.9.25, but the historical patch release is unknown. Pip 23.0.1 emitted a
non-fatal `wrapt` legacy `setup.py install` deprecation warning; a future pip
version may require using the PEP 517 build path. This check validates a clean
dependency rebuild, not a complete restore of WaterRA's 7.8 GB tree.

Existing incompatible Python directories, conflicting compatibility aliases, and
incomplete pipx environments stop provisioning for inspection. Failed package
downloads can leave an incomplete new tool environment, but launchers are not
published until their tool installation is verified. Backups support recovery of
previous launchers and managed application environments; other tools remain
untouched.

### Boundaries

This does not perform OS upgrades, apt repository changes, project dependency
installation on directory entry, secret enrollment, or data restores. It does
not remove uv or any older interpreter/environment: retain them until dependents
are inventoried. Python archive checksums and top-level package versions are
pinned; transitive PyPI dependencies are not yet a full locked artifact set.
Runtime updates require a reviewed manifest change and compatibility validation.

The Focal controller retains Ansible Core 2.19 to support its system Python
3.8. The separate Resolute profile uses `.hatch-resolute` with Ansible Core
2.21; keep the controller constraints isolated rather than widening the Focal
environment.


## Node.js version management

`config/node-tools.json` declares fnm, the Node versions currently required by
projects in `~/mywd`, pnpm, and the shared Node command-line tools. `bootstrap-node-tools`
audits by default and provisions only when called with `--apply`. The fnm 1.39.0
Linux archive is downloaded from the official GitHub release and checked against
its published SHA-256 before installation. Each verified fnm version is stored
in an immutable versioned directory under the XDG data directory. The
`~/.local/bin/fnm` symlink is switched atomically only after the archive and
binary version pass verification; failed downloads leave the old command
usable. Conflicting non-symlink commands are backed up before replacement.

The existing `.nvmrc` files select Node 14.18.3 and 16.13.2. fnm reads those
files when entering a project. Outside a project with a version file, fnm uses
the declared default, Node 26.13.1. On November 18, 2026, the Node release
table lists 26.13.1 as the newest LTS. This patch is pinned for repeatable
setup; update the manifest after reviewing a newer LTS release. See the [Node
release table](https://nodejs.org/en/about/previous-releases) and [fnm shell
setup and `.nvmrc` support](https://github.com/Schniz/fnm).

Run the audit and apply from the dotfiles checkout:

```sh
./bootstrap-node-tools
./bootstrap-node-tools --apply
```

The standalone pnpm 12.20.0 binary is installed under
`$XDG_DATA_HOME/laptop-tools/pnpm-home` (default `~/.local/share/laptop-tools/pnpm-home`).
Its official installer and checksum are verified with pnpm's published OpenPGP
signature and pinned release key before execution. The installer then verifies
the requested pnpm release. Global CLIs are installed by exact top-level version
into pnpm's isolated global package directories and their commands are exposed
through `$PNPM_HOME/bin`. pnpm itself is installed into a temporary directory,
verified, then retained in a versioned runtime and atomically published at
`$PNPM_HOME/bin/pnpm`; failed downloads or installer runs leave the prior
command intact. Dangling managed command shims are backed up and recreated on
apply. The set preserves the existing installed npm and Yarn
global commands; `jsonlint` remains only in the old NVM default list because it
was not installed in the audited environment.

The shell setup uses fnm for Node selection and no longer sources NVM. Existing
`.nvmrc` files still work: the direnv `use_fnm` helper and the temporary
`use_nvm` compatibility alias both select Node through fnm without installing
versions on directory entry. Existing `~/.nvm` files and global packages are
preserved for rollback; the legacy `nvm/default-packages` file is retained as an
archive and is no longer linked by the active install profile. The old Yarn
global directory also remains intact, with pnpm's commands taking precedence.

Package versions are pinned at the top level. pnpm's global package metadata and
transitive dependency lock live in user data rather than the repository, so
fresh-machine provisioning does not guarantee identical transitive npm package
versions. Review and refresh those pins deliberately when updating the tool set.
Global package installation streams output to the terminal so pnpm can show any
build-script approval prompts. The two approvals recorded during migration,
`core-js` and `yarn`, are declared beside their packages and passed explicitly
with pnpm's `--allow-build` option. Other package scripts remain blocked unless
they are reviewed and added to the manifest.

Node 26's official Linux binaries may require `libatomic1`; the package is
declared in the Ubuntu base groups. The Node manager script does not install
system packages, change `/usr/bin/node`, or alter project lockfiles. The current
Node 14 and 16 project pins are retained for compatibility even though those
release lines are end-of-life; review and update each project independently.

## Ruby version management

Mise replaces RVM for Ruby version selection. The Mise executable is provisioned
independently of Ruby and Emacs/Codex. `config/mise/config.toml` is the
tracked global policy: it selects Ruby 4.0.9 outside projects, recognizes
project `.ruby-version` files and Ruby versions declared in Gemfiles, and turns
off automatic installs. Directory changes never download runtimes.

Ruby 4.0.9 is the current stable CRuby release as of November 18, 2026, according
to the [official Ruby download page](https://www.ruby-lang.org/en/downloads/).
Mise uses precompiled Linux x86_64 CRuby builds when available and verifies
their GitHub artifact attestations. On this laptop's glibc 2.31, Mise selects
its compatible no-YJIT build. See [Mise's Ruby documentation](https://mise.jdx.dev/lang/ruby.html).

Audit and install explicitly:

```sh
./bootstrap-mise-tools
./bootstrap-mise-tools --apply
./bootstrap-ruby-tools
./bootstrap-ruby-tools --apply
```

The bootstrap only installs the declared Ruby version under the Mise data
directory. It does not remove `~/.rvm`, alter system Ruby, install gems, or
modify project files. Existing RVM Ruby 2.5.1 remains on disk as a rollback
copy. Ubuntu's `/etc/profile.d/rvm.sh` still runs for login shells; the shared
shell helper removes its RVM function, environment variables, and PATH entries
before Mise activation. The system package and files remain available for
recovery. Projects needing an older Ruby should declare and review that version
with a project `.ruby-version` or Gemfile `ruby` directive, then run `mise install`
explicitly.

`ruby` in the global config is an exact Ruby release, but there is no committed
`mise.lock`; if Mise republishes its binary for the same Ruby version, a future
installation may use that newer build. Ruby gems and Bundler dependency graphs
remain project-managed through each project's Gemfile and lockfile. No Ruby
project markers were found in the reviewed `~/mywd` tree, so no project runtime
or gem dependencies were changed in this milestone.

Open a new shell after applying the dotfiles links, then verify:

```sh
command -v ruby
ruby --version
mise ls --installed ruby
```

The command should resolve through Mise and report Ruby 4.0.9. The legacy RVM
checkout is preserved for recovery; remove it only after confirming no personal
scripts or projects depend on it.

## R versions and project packages

Rig manages R installations; the CRAN `renv` package manages each project's R
package library and lockfile. The old `~/.renv` checkout is the unrelated
`renv-installer` shim manager, not the CRAN package. Dotfiles no longer clone
or initialize that manager. Its checkout, its R 4.0.2 files, and the system
`r-base-core` installation remain on disk for recovery.

`config/r-tools.json` pins Rig 0.11.1, its official Ubuntu package checksum,
the initial default R 4.4.2, and CRAN renv 1.3.1. R 4.4.2 matches the active
system R version, so this migration avoids a runtime upgrade while the existing
R projects are reviewed. CRAN's current release is R 4.6.2; move the default in
a separate change after checking project compatibility. See the [R release
page](https://www.r-project.org/) and [CRAN renv package](https://cran.r-project.org/web/packages/renv/).

Audit and provision explicitly:

```sh
./bootstrap-r-tools
./bootstrap-r-tools --apply
```

The bootstrap installs Rig under user-owned data directories. On glibc 2.34 or
newer it uses Rig user mode for R and installs CRAN renv into that R version's
user library. On older glibc, it keeps the matching system R selected and
installs the pinned CRAN renv into a user library; it does not try to install
an incompatible portable R build. This is the path for the current Ubuntu 20.04
Focal laptop (glibc 2.31, system R 4.4.2). `use_rig` selects a project R from
Rig when installed, or uses the system R only when its full version exactly
matches the project declaration. Thus Focal can use package isolation with
renv, but cannot install multiple user-mode R versions. The Ubuntu 26.04
Resolute profile uses Rig user mode. Rig's portable builds require glibc 2.34;
Rig itself can run on older glibc, but that does not make those R builds
compatible. See [Rig's user-mode guide](https://rig.r-lib.org/tutorial-user.html),
[mode tradeoffs](https://rig.r-lib.org/admin-vs-user-mode.html), and [Posit's
portable R requirements](https://github.com/rstudio/r-builds#portable-builds-experimental).

The fallback does not use sudo, add an APT repository, remove system R, copy
packages, or modify R projects. The existing system R is 4.4.2 and its site
library currently has only base packages, so there are no additional system
packages to migrate. On Focal, a project requiring another R version must wait
for an OS upgrade or a separately reviewed system-managed R installation.

### Project setup

For a project using R, add `use_rig` to its `.envrc`. It reads an exact version
from `.R-version`, or from `R.Version` in `renv.lock`, and puts that already
installed Rig version first on PATH. It does not install R when entering a
directory. If neither marker exists, the default R remains selected.

Initialize package isolation in a reviewed project directory, then commit its
lockfile and activation files:

```sh
R -q -e 'renv::init()'
R -q -e 'renv::snapshot()'
```

To recover a project's runtime on a fresh machine, read its lockfile's R
version, install that version explicitly, then allow direnv and restore packages:

```sh
R_VERSION=$(/usr/bin/python3 -c 'import json; print(json.load(open("renv.lock"))["R"]["Version"])')
rig add "$R_VERSION" --user --without-path --without-pak
direnv allow
R -q -e 'renv::restore()'
```

On glibc below 2.34, these runtime installation commands are not supported by
the portable R build; use a matching system R or upgrade the OS first.

CRAN `renv` isolates and restores package versions but does not switch R by
itself; `use_rig` connects its recorded R version to Rig. The helper requires
that version to be installed and never downloads on `cd`. Project `.Rprofile`,
`.R-version`, and `renv.lock` files are project-owned and should be reviewed
before committing. The global Git ignore excludes generated R history and
libraries while leaving `renv.lock` trackable.

No existing project was initialized or edited. The reviewed `~/mywd` tree has
R scripts but no `.R-version`, `.Rprofile`, or `renv.lock` files. Those projects
need individual package and runtime inventories before adopting renv. Top-level
R and renv versions are pinned, but Rig's portable R builds and package binary
repositories can be updated upstream; project lockfiles pin R and package
metadata, not every system library or build tool needed by native packages.
