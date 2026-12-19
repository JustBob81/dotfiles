# System application policy

These application choices apply to the separate Ubuntu 26.04 Resolute profile.
They do not change the repaired Focal laptop or its database packages and
repositories. Package installation remains opt-in.

## Selected applications

| Group | Provisioning | Notes |
| --- | --- | --- |
| Firefox | Firefox Snap from Ubuntu's `latest/stable` channel | Included by `--install-apps` for general browsing. The LastPass extension policy is also applied; sign-in and MFA remain manual. Ubuntu's browser is distributed as a Snap. |
| Google Chrome | `google-chrome-stable` from Google's signed Stable APT repository | Included by `--install-apps` for project browser debugging. The key fingerprint is checked against Google's published Linux package key; Google's repository supplies browser updates. |
| Video meetings | Zoom Workplace 7.2.5.6661 from Zoom's versioned official DEB | Included by `--install-apps`. Ansible checks Zoom's signing-key fingerprint and validates the dpkg-sig-format signature and archive-member hashes with a local verifier, then checks the package name and exact version before installing. This avoids a dependency on `dpkg-sig`, which Resolute does not publish. The version and CDN path are pinned in `config/application-packages-resolute.json`; upgrades require reviewing the release/key and updating that manifest. APT does not automatically update this standalone DEB. Sign-in remains manual. |
| Image editor | Official GIMP Snap from the verified GIMP team publisher | Included by `--install-apps` on `latest/stable`; Snap updates follow the stable channel. |
| Music streaming | Spotify Snap from its verified publisher | Included by `--install-apps` on `latest/stable`; Spotify sign-in remains manual. |
| Video downloader | Parabolic (`org.nickvision.tubeconverter`) from Flathub's stable branch | Included by `--install-apps`; Flatpak comes from Ubuntu and Ansible adds the current user's Flathub remote only if absent, preserving a conflicting remote definition. The app and its GNOME runtime are installed for the user; the manifest includes its media tools. Updates use `flatpak update`; stable is not an exact version lock. Downloads remain in `~/Downloads`; app settings stay in Flatpak's per-user data. The Flathub manifest grants network access, Downloads access, and read-only access to supported browser profiles for cookie import. ClipGrab is retired from the new profile; no settings or downloads are migrated. An existing ClipGrab installation on the test VM is left untouched. |
| Remote desktop | Ubuntu `remmina` package with the RDP, VNC, and secret plugins | Included by `--install-apps` from Ubuntu's Resolute archive. Remmina connection profiles and saved credentials are user data; this setup does not create, transfer, or commit them. The secret plugin uses the system secret service. |
| E-book library manager | Calibre 9.19.0 from the official versioned Linux archive | Included by `--install-additional-apps` in a versioned user-owned directory. The detached GPG signature is checked against a pinned full publisher fingerprint. Updates require reviewing and pinning a new release. The library, settings, and device data are not migrated or committed; prior managed binaries are kept during updates. |
| Containers | Ubuntu `docker.io` and `docker-compose-v2` | Uses Ubuntu packages, avoiding a Docker vendor source. Docker starts its daemon; Docker data and access policy remain separate. |
| Keep-awake utility | Caffeine GNOME Shell extension 61 from GNOME Extensions | Included by `--install-apps` and Full Recreation. Version 61 declares GNOME Shell 50 compatibility. It is installed for the user and enabled in the current GNOME session; verify its Quick Settings toggle and suspend inhibition in the Wayland VM. The archive is version-pinned and its metadata is checked by GNOME Shell, but the GNOME Extensions download is not independently checksum-pinned. |
| Lightweight terminal | Foot from Ubuntu's Resolute archive | Optional through `--install-foot`; GNOME Terminal remains available and the default terminal. Foot is Wayland-native and lightweight; it does not provide a multiplexer. Full Recreation includes it as an additional terminal. |
| CLI convenience | Ubuntu `ripgrep`, `fd-find`, `jq`, `zoxide`, `eza`, and `bat` packages | Optional through `--install-cli-enhancements`; Full Recreation includes them. `fzf` and `fasd` remain in the base shell group and are not duplicated. Ubuntu exposes `fd-find` as `fdfind` and `bat` as `batcat`. |
| Clipboard piping | Ubuntu `wl-clipboard` plus user-local `pbcopy` and `pbpaste` wrappers | Optional through `--install-clipboard-tools`; Full Recreation includes it. The wrappers use the current Wayland clipboard and retain no history. They require an active graphical session. |
| Desktop appearance | GNOME system dark preference and Ubuntu `Yaru-dark` GTK theme | Included by `--install-apps` for the logged-in user. `config/gnome/appearance.json` declares `color-scheme=prefer-dark` and `gtk-theme=Yaru-dark`; the helper reports planned changes in check mode and applies them without `sudo`. GTK/libadwaita apps that follow the system appearance use dark mode. Applications with their own appearance controls may need separate settings. |
| Kubernetes client | `kubectl` from the official Kubernetes Snap | Snap follows its stable channel and updates automatically. Match its minor version to each cluster's supported version skew. `~/.kube` configuration and credentials are not managed. |
| Local Kubernetes | Minikube 1.39.0 upstream Linux binary, pinned by SHA256 | Included by `--install-apps`. Only the CLI is installed; no cluster or container images are created. Start a cluster explicitly with `minikube start --driver=docker`. The Docker driver avoids nested virtualization, but Docker access must be available to the user. Minikube's current guidance lists 2 CPUs, 2 GiB memory, and 20 GiB free disk as baseline requirements. |
| PostgreSQL | Ubuntu `postgresql` metapackage | Resolute selects its current supported major version. Package installation can create and start a local cluster. Database contents and migration are separate recovery work. |
| MongoDB | MongoDB Community 9.0 APT repository and `mongodb-org` | MongoDB documents Resolute support for 9.0.4 and newer. The repository is added only when requested and its signing key fingerprint is checked. Installing the server can start `mongod`; existing data is not migrated. |
| Haskell | Ubuntu `ghc`, `cabal-install`, and `haskell-stack` | Uses the Resolute archive versions. Project-specific compiler versions and packages remain project-managed. |
| API client | Bruno 4.3.0 from the official GitHub release `.deb`, pinned by SHA256 | Opts into `--install-apps`; no vendor APT repository or Snap publisher is trusted. Version updates require a reviewed version and checksum change. |
| Launcher | Ulauncher 6.0.0-beta35 from the maintainer's Resolute development PPA | Included by `--install-apps`. The exact beta package is pinned because it is the currently published Resolute build; Ulauncher v6 remains pre-release and its extension API may change. The stable Ulauncher PPA does not currently publish a Resolute package. Existing Albert configuration stays in dotfiles but is not copied into Ulauncher. On GNOME Wayland, the profile assigns Alt+Space to `gapplication launch io.ulauncher.Ulauncher` through a GNOME custom shortcut. |
| Alternate launcher | Albert | Explicit alternate via `--install-albert`; this replaces Ulauncher for that run. Albert is currently unavailable from its Ubuntu 26.04 OBS endpoint (HTTP 404), and the profile fails closed without adding its source or installing a package built for another Ubuntu release. Existing settings and web-search declarations remain preserved for when a supported Resolute package source is available. |
| Google Cloud CLI | Official `google-cloud-cli` Snap | Optional and independent of Kubernetes. Google sign-in and account configuration remain manual. |

`./ansible/run-resolute --check --install-apps` previews Remmina, Parabolic,
containers, PostgreSQL, Haskell, `kubectl`, Minikube, Bruno, and Ulauncher.
Add `--apply` to install them.
The default launcher is Ulauncher. Albert can be selected explicitly with
`--install-albert`; its current Resolute source is unavailable, so that choice
stops with a clear error until upstream publishes a supported package.
MongoDB and Google Cloud remain separate opt-ins:

```sh
./ansible/run-resolute --check --install-mongodb
./ansible/run-resolute --apply --install-mongodb

./ansible/run-resolute --check --install-google-cloud
./ansible/run-resolute --apply --install-google-cloud
```

The two supported setup profiles are:

```sh
./ansible/run-resolute --check --profile minimal
./ansible/run-resolute --check --profile full-recreation
./ansible/run-resolute --apply --profile full-recreation
```

`minimal` provisions the base package and shell setup. `full-recreation` adds
the selected desktop and additional applications, Emacs/IDrive support, Foot,
the CLI convenience set, Wayland clipboard piping, and the shared Python,
Node, Ruby, and R tool bootstraps, plus the local validation tools. It does not install the alternate Albert
launcher, MongoDB, or Google Cloud by default; those remain explicit choices.
Existing individual flags remain available and can be combined with either
profile. Google Cloud credentials, database contents, IDrive sign-in and backup
selection, application sign-ins, and personal application data remain manual.

These operations can download packages and start local services. They do not
upgrade Ubuntu, migrate Focal databases, restore database contents, configure
cloud credentials, or import Kubernetes credentials. The package names and
source versions are declared, but the latest package revisions in Ubuntu,
MongoDB's 9.0 series, Ulauncher development builds, and Snap stable channels can
change over time. Ulauncher extension data is not managed. Albert's user
configuration seed deliberately excludes its input-history database and
monitor-specific window coordinates. Albert also stores the input history
locally when its window closes; that runtime data is not part of dotfiles.

On GNOME Wayland, the launcher shortcut is owned by GNOME. Ansible configures
Alt+Space to run `gapplication launch io.ulauncher.Ulauncher` when the default
Ulauncher choice is selected. This activates Ulauncher through its desktop
application ID even when it is not already running. The helper can adopt the
known Ulauncher-created Ctrl+Space binding and move it to Alt+Space; other
custom bindings remain protected.
If provisioning runs without the logged-in session bus, run
`./tooling/launcher-gnome-shortcut.py --launcher ulauncher --apply` from a GNOME
terminal. The helper preserves unrelated custom shortcuts and refuses to take
Alt+Space if another custom shortcut already uses it. Ubuntu's GNOME default
assigns `Alt+Space` to the window menu, so the helper removes only that default
binding. If a supported Albert package becomes available, its optional setup
uses the same helper with `--launcher albert`.

The full-recreation profile also creates a user-scoped `Screenshot` application
entry that opens GNOME's interactive screenshot UI through the XDG Desktop
Portal. The portal mediates the request with GNOME Shell; calling Shell's
internal screenshot D-Bus method directly is denied to ordinary applications.
This keeps the built-in Resolute capture tool searchable in Ulauncher without
installing the legacy standalone `gnome-screenshot` package. The launcher uses
the small `tooling/gnome_screenshot_portal.py` client and the desktop package
group installs its `python3-gi` dependency.
GNOME custom-shortcut management is described in the [GNOME keyboard
guide](https://help.gnome.org/gnome-help/keyboard-shortcuts-set.html), and
Albert documents the Wayland limitation in its [FAQ](https://albertlauncher.github.io/faq/).

The former [X Window Switcher](https://github.com/albertlauncher/albert-plugin-python-x-window-switcher)
plugin used `wmctrl` and supported X11 only. Ubuntu 26.04's GNOME session is
Wayland-only; there is no “Ubuntu on Xorg” login choice, so that plugin is not
part of the carried setup.

On the current Focal installation, Docker CE/Compose, PostgreSQL 12,
MongoDB 5.0, GCloud, kubectl, and Haskell are retained as observed state. This
profile does not replace those versions or relocate their data. In particular,
MongoDB's existing Focal 5.0 repository remains outside this Resolute policy.

For the physical laptop's observed software, prior keep/retire decisions, and
remaining coverage gaps, see [the software inventory](archive/software-inventory.md).


## Migration-specific decisions

The [historical software inventory](archive/software-inventory.md) records the
November 2026 Focal baseline. Preserve data and settings independently of
package installation. Brave, Chromium, Thunderbird, Wine, ClipGrab, old RVM
and pyenv are intentionally excluded from fresh installation. Confirm Brother
HL-L2460DW printer support and the scanner model (likely DS-740D); no
Brother-specific provisioning is declared. Test actual peripherals after
migration. Recheck container and database data if used since the inventory;
see [validation evidence](validation.md#data-bearing-service-follow-up-2026-11-28).
