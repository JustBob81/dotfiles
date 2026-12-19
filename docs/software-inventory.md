# Laptop software inventory and declarative coverage

## Scope and confidence

This is a read-only snapshot of the physical laptop, captured 2026-11-21. The
host is Ubuntu 20.04.6 LTS (Focal); it is separate from the Ubuntu 26.04
Resolute test VM. Package evidence came from `dpkg-query`, tool evidence from
the repository audit scripts and user-level tool managers, and Snap application
versions from the installed `/snap/*/current/meta/snap.yaml` files. The Snap
daemon did not return a fresh `snap list` during this inspection, so mounted
Snap versions are reported as observed but that interface needs rechecking.

The audit establishes broad application coverage, not every system package or
project dependency. Hardware drivers, services, project virtual environments,
IDrive restore testing, and all files under `~/mywd` still need separate review.
No software was installed or removed during this inventory.

## Focal follow-up on 2026-12-16

The read-only commands `./bootstrap-tools`, `./bootstrap-node-tools`,
`./bootstrap-r-tools` and `./bootstrap-ruby-tools --check` reported no
changes. `./bootstrap-developer-tools --check --developer --validation`
proposed ast-grep and watchexec. Resolute full-recreation already selects
those groups. The December APT history showed IDrive dependencies including
Redis, Nautilus integration, xdotool and Python utilities. Let the IDrive
package resolve these for the target distribution.

Review of user executables, startup entries, user units and desktop launchers
found the separate key-export helper, IDrive startup entry and generated
Wine and Chrome associations. The first two are now covered. Recreate
generated associations through their applications. The old standalone
`~/test.sh` has no established role in provisioning. See the
[configuration audit](config-recovery.md) for browser and desktop decisions.
This comparison covers the inspected areas. It cannot establish that every
historical customization on the laptop is reproducible.

<a id="declarative-tooling-that-currently-converges"></a>

## Declarative tooling status at inventory

| Tooling | Observed on laptop | Dotfiles coverage | Status |
| --- | --- | --- | --- |
| Python shared CLI tools | Declared Python 3.12.16; pipx 1.17.6; Hatch, PDM, Poetry, pip-tools, Pipenv, python-lsp-server, yamllint | `config/shared-python-tools.json`, `bootstrap-tools`, Ansible audit | Audit reported no changes. |
| Node | fnm 1.39.0; Node 14.18.3, 16.13.2, 26.13.1 default; pnpm 12.20.0 and declared global CLIs | `config/node-tools.json`, `bootstrap-node-tools`; project `.nvmrc` files found in `~/mywd` | Audit reported no changes. The Codex ACP Node 24.22.2 runtime is separate and declared with Emacs tooling. |
| Ruby | Mise 2026.11.4 and Ruby 4.0.9 | `config/mise-tools.json`, `config/mise/config.toml`, `bootstrap-mise-tools`, `bootstrap-ruby-tools` | Shared manager is provisioned before Ruby and Emacs consume it. APT RVM 1.29.12 remains installed despite the decision to retire it. |
| R | System R 4.4.2; CRAN renv 1.3.1; Rig launcher installed | `config/r-tools.json`, `bootstrap-r-tools`, `docs/r-tools.md` | Audit converges using system-R fallback. `rig list` has no managed R versions because portable Rig R is unsupported on this host's glibc 2.31. |
| Emacs/Codex/ACP | Emacs 31.1, standalone Codex, and codex-acp; shared Mise | Dotfiles provisions the separate private `~/.emacs.d` repository; see `docs/emacs-tools.md` and `docs/ruby-tools.md` | Previously validated in the Resolute VM. |
| Firefox LastPass extension | Firefox and managed extension policy | `config/firefox-extensions.json`, enabled with `--install-apps` or separately with `--provision-lastpass` | Extension policy was enabled and manually verified in the Resolute VM; account sign-in and MFA remain manual. |

Optional native development, developer CLI, validation, and screenshot utility
groups are described in [`developer-tooling.md`](developer-tooling.md). They are
not part of the observed Focal inventory; they are selections for the Resolute
profile and its full-recreation option.

## Application decisions and coverage

| Area | Laptop evidence (2026-11-21) | Decision | Declarative coverage / remaining work |
| --- | --- | --- | --- |
| Browsers | Chrome 157, Firefox 136, Chromium 85 APT package plus Chromium 157 Snap, Brave 1.99 | Keep Chrome for project developer tools and Firefox for everyday browsing and LastPass; omit Brave and Chromium from the new setup. | Resolute `--install-apps` provisions Chrome from Google's signed Stable APT source and Firefox from Ubuntu's stable Snap. It also applies the LastPass extension policy; sign-in/MFA remain manual. Chromium and Brave stay excluded. |
| Docker and Compose | Docker CE 24.0.2 from an old Bionic-targeted vendor package set; Compose v1 1.25 and Compose plugin v2 2.18 | Keep Docker and Compose. | Resolute profile declares Ubuntu `docker.io` and `docker-compose-v2`; Focal Docker CE/Compose installation is not reconciled with that future choice. Review daemon/data migration separately. |
| Kubernetes | `kubectl` APT package 1:592.0.0; Minikube 1.6.2 | Keep Kubernetes and include Minikube for local experiments and learning. | Resolute `--install-apps` installs `kubectl` Snap and the checksum-verified Minikube 1.39.0 binary. It does not create a cluster; starting one requires Docker and separate disk, memory, and CPU capacity. Kubernetes credentials are intentionally out of scope. |
| Google Cloud | `google-cloud-sdk` 467 and `google-cloud-cli` 592 packages observed; `gcloud` available | Keep optional. | Resolute has an explicit optional Google Cloud Snap switch, not included in the default app install. Host APT package/source overlap remains to be reviewed. Sign-in is manual. |
| PostgreSQL | PostgreSQL 10 and 12 packages, plus contrib | Keep PostgreSQL. | Resolute profile declares Ubuntu's `postgresql` metapackage under `--install-apps`. Focal versions and database contents are not migrated. |
| MongoDB | Focal MongoDB 5.0.34 and tools installed | Keep MongoDB. | Resolute opt-in installs MongoDB Community 9.0; the package installed successfully in the VM. Host Focal MongoDB 5.0 and its data remain separate. |
| Haskell | GHC 8.8.1, cabal-install 2.4, Stack, and old `haskell-platform` | Keep Haskell. | Resolute declares GHC, Cabal, and Stack under `--install-apps`; the obsolete `haskell-platform` package is not part of that profile. |
| RVM / Python pyenv | RVM package 1.29.12; pyenv executable and Python 3.9.2, 3.10.0, 3.10.4 remain installed | Exclude RVM and pyenv from the new setup; use Mise for Ruby and Hatch/project environments for Python | Replacement tooling is declared. Old-host cleanup is outside this migration inventory. |
| Python projects | WaterRA is the only project selected to retain. Its Pipfile requires Python 3.9; the migrated environment currently uses Hatch-managed 3.9.25. The original patch release was not recorded. | Retain WaterRA under the Python 3.9 minor line and its Pipenv lockfile; do not claim an exact original patch version or provision environments for retired projects. | The outdated `advent_code_2020`, `advent_code_2021`, `cosmicpython`, `dagster`, `dagster_sandbox`, and `mytest` directories were archived and then deleted at the user's request. WaterRA source and its Pipfile/lockfile remain outside dotfiles and must be covered by a verified backup. |
| Albert, Caffeine | APT Albert 0.17.6; Caffeine 2.9.4 | Keep Albert as an optional launcher; Ulauncher is the default. Replace legacy Caffeine with the GNOME Shell extension for Resolute Wayland. | Ulauncher beta status is documented, with GNOME app search as fallback. Albert can be selected with `--install-albert`, but its current OBS Ubuntu 26.04 endpoint returns 404, so provisioning fails closed. Caffeine extension 61 is declared for GNOME 50 and enabled as part of the Resolute desktop profile; verify the toggle and suspend behavior in the VM. |
| ClipGrab | APT ClipGrab 3.8.10 package built for Bionic | Retire ClipGrab; use Parabolic instead. | Resolute `--install-apps` provisions Parabolic from Flathub's stable branch in the user's Flatpak installation. Flatpak installs its GNOME runtime and media tooling; app updates use `flatpak update`, with no exact version lock. Downloads go to `~/Downloads`; settings stay in Flatpak's per-user data and are not imported from ClipGrab. Existing ClipGrab files and settings are preserved on the test VM and are not copied to a fresh laptop. |
| GIMP, Spotify | GIMP Snap 3.2.8; Spotify Snap 1.2.95 | Keep both. | Resolute `--install-apps` installs GIMP and Spotify from their verified Snap publishers on `latest/stable`; Spotify sign-in remains manual. |
| Postman / Bruno | Postman Snap 9.31.30 installed; no Bruno installation found | Replace Postman with Bruno, using the official pinned `.deb` and SHA256 checksum. | Resolute `--install-apps` provisions Bruno 4.3.0 from the official GitHub release asset. Its release page reports the matching SHA256. Validate launch and import/workspace behavior in the VM before considering Postman retired there. The old host Postman is untouched. |
| Thunderbird | Thunderbird 115.18 and locale packages installed | Exclude from the new setup. | Host leftovers are not part of this migration inventory. |
| Wine | Wine 8.0.1, WineHQ packages, Winetricks, and `~/.wine` data present | Exclude Wine from the new setup. | Host leftovers are not part of this migration inventory. |
| Calibre, TeX Live, Pandoc | Calibre installed under `/opt/calibre`; TeX Live full 2019; Pandoc 2.5 | Keep; TeX and Pandoc support Emacs writing workflows. | Pandoc and a practical LaTeX/XeTeX/LuaTeX package set are part of the main Resolute desktop package group for Emacs writing and export. This does not reproduce the old full TeX Live installation or all of its documentation. Calibre 9.19.0 is installed from its versioned upstream archive into `~/.local/opt/calibre/9.19.0`; its detached GPG signature is checked against the pinned publisher fingerprint. The managed launcher and desktop entry are user-local. Calibre library, settings, and device data remain user data and are not migrated. Bump the manifest version after reviewing a release; older managed binaries are preserved for manual cleanup. |
| Remmina | APT Remmina 1.4.25 with RDP/VNC/secret plugins | Keep. | Resolute `--install-apps` installs Remmina and the Ubuntu archive's RDP, VNC, and secret plugins. Connection profiles and saved credentials remain user data and are not copied or committed. |
| Brother printer/scanner support | Focal has Brother `HL-L2460DW` PPDs, `HL-L2460DW` driver 4.1.0, legacy `HL-L2300D` drivers 3.2.0, and `brscan5` 1.2.2. | Keep HL-L2460DW; retire HL-L2300D. Scanner is probably DS-740D, pending confirmation from its label. | No Brother-specific provisioning is in the Resolute profile yet. Test printer discovery and printing on the physical laptop after migration; use Brother's Linux `.deb` driver if needed. Brother lists Linux support and a 64-bit Debian scanner driver for the [DS-740D](https://support.brother.com/g/b/downloadtop.aspx?c=us&lang=en&prod=ds740d_all) (version 1.7.0-0, June 2026). Do not copy old CUPS queue configuration. If confirmed, pin and test the scanner package in the Resolute VM, then verify actual scanning on the laptop. |

## Additional selected applications

The user confirmed these should be included in the new setup: Audacity, MusicBrainz
Picard, Zoom, Asunder, LibreOffice, and Simple Scan. The main
`--install-apps` group provisions Zoom Workplace from Zoom's versioned official
DEB after verifying the pinned Zoom key fingerprint and dpkg-sig signature
format, including the signed hashes of the package's archive members. The local
verifier is used because Resolute does not publish the `dpkg-sig` package Zoom
documents. Its current reviewed version is 7.2.5.6661. This is a pinned
package, not an APT update source; upgrades require updating the versioned URL
in the manifest.
The optional
`--install-additional-apps` group provisions Audacity from its official,
versioned, SHA256-verified AppImage; Picard from the Flathub stable branch; and
Asunder, LibreOffice, and Simple Scan from Ubuntu's Resolute archive. Pandoc and
a selected TeX Live engine/package set are in the main desktop package group.
The TeX set includes recommended LaTeX,
additional LaTeX packages, XeTeX, LuaTeX, pictures, and common fonts; it is much
smaller than `texlive-full` and does not install the old full documentation set.
Audacity's AppImage requires the Ubuntu FUSE 2 compatibility package. Picard's
Flathub build is community packaged and is not marked verified by Flathub, though
the MusicBrainz download page lists Flathub as a supported Linux distribution
channel.

Calibre is provisioned by the optional `--install-additional-apps` flow from
the exact upstream release archive and detached signature. Its upstream
recommends the bundled binary over distribution packages. The profile installs
it in a versioned user directory, avoiding the vendor installer’s system-wide
post-install behavior. It pins the release and full GPG fingerprint, but does
not pin transitive OS libraries or the Calibre user library/settings. Updates
require reviewing the release and changing the manifest; they do not happen
automatically. Older versioned application directories are retained so an
update does not delete the previous binary.

Focal uses IDrive Desktop 1.15.0. Fresh installs use the shared reviewed
package manifest. Dotbot and Ansible manage desktop startup, permission
snapshots and local backup freshness checks. Account setup, upload schedule,
selection and exclusions remain interactive. Verify the desktop job format
and restore a sample after migrating. See [IDrive backup setup](idrive-backups.md).

## Data-bearing service follow-up (2026-11-28)

- Docker reported no containers and no named volumes. The `flatris` and `pipenv`
  Compose definitions are present in `~/mywd`, but neither has a created or
  running container. This accounts for Docker-managed state only; it does not
  back up or classify those source directories.
- PostgreSQL clusters `10/main` and `12/main` were started for read-only catalog
  queries, then stopped. Each contained only the built-in `postgres` database
  (excluding templates); their data directories were 39 MB and 40 MB. No
  user-created PostgreSQL database was found to migrate.
- `/var/lib/mongodb` measured 4 KB, and no MongoDB process was running. No
  MongoDB data migration was identified. MongoDB remains in the Resolute
  software profile because the user chose to keep the application.
- Keep the Resolute database package installation; do not migrate the old
  PostgreSQL clusters or MongoDB data based on the evidence above. Recheck if
  the laptop is used for database work before the OS migration.
- `~/mywd/waterRA` has no `.git` repository. It contains `Pipfile` and
  `Pipfile.lock`, about 107,762 files, and occupies 7.8 GB, including large
  irreplaceable-looking data files such as `tweets.sql` (2.1 GB) and
  `newtweets2.json` (1.8 GB). On 2026-11-28, `Pipfile.lock` and `tweets.sql`
  were restored from IDrive to a separate directory and their SHA-256 hashes
  matched the originals. This validates those two files, not the full 7.8 GB
  project or every backup-set selection. The `.venv` and `.mypy_cache` can be
  recreated; preserve the source and research data in at least one verified
  backup copy.

<a id="recommended-completion-order"></a>

## Remaining inventory and restoration work

Follow the [installation runbook](ubuntu-resolute-laptop-install-runbook.md#gate-ready-to-erase-focal)
for migration ordering. The WaterRA sample restores recorded above do not
replace a complete restore of the selected source and datasets, plus rebuilding
the Python 3.9 environment from its project lockfile. Recheck any database or
container state created since 2026-11-28. Validate required Brother printer and
scanner functionality and other peripherals not present during the physical
live-USB pass. Keep application inventory and data restoration separate from
the combined clean-VM Full Recreation provisioning test.
