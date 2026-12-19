# Recovering desktop preferences

Use this checklist before replacing Focal and again after installing Resolute.
Leave the whole of `~/.config` unchecked in IDrive. Recover application data
selectively after installing the applications. Paths below are relative to
`~/.config` unless otherwise indicated.

## Desktop decisions

| Area | Focal observation | Resolute action |
|---|---|---|
| Default applications | `mimeapps.list` selects Brave for web links, PDF, images and mail links. | Select Firefox for web browsing in Settings. Keep Chrome for development. Choose PDF, image and mail handlers separately. Verify with the commands below. |
| Login applications | Albert, Caffeine indicator and IDrive have startup entries. Remmina is disabled. | Use the chosen launcher (Ulauncher by default) and the planned GNOME Caffeine extension. Check launcher availability after login. The IDrive role supplies a missing login entry and preserves local preferences. Check for duplicates in Startup Applications. Leave Remmina disabled. |
| GNOME | The inspected keyboard shortcut sections had no user overrides. Interface keys included GTK theme, input method and accessibility. | Use `config/gnome/appearance.json` and the existing launcher shortcut tooling. Verify Alt+Space, input and accessibility in the new session. Recreate any needed exceptions individually. |
| File manager | GTK bookmarks and XDG folders point to standard home locations. | Accept generated defaults. Recreate any later personal bookmarks manually. |
| Display and sound | Monitor and PulseAudio state are local to the hardware. | Reconfigure on the target laptop. |

These are review decisions. The repo does not currently enforce browser defaults
or all login applications. Before automating them, verify the installed desktop
IDs and startup mechanism on Resolute and preserve conflicting user choices.

## Developer settings

- Dotbot already links `direnv/direnvrc` and `gh/config.yml`. Authenticate GitHub
  again and review each project's direnv permissions. Exclude `gh/hosts.yml`
  and `direnv/allow`.
- Hatch uses local mode, isolated Python, MIT as the project template license,
  tests and src layout enabled, CI disabled. Verify these when creating a new
  project. Keep author identity and absolute data/cache paths local. Project
  environments remain defined by the repository's Hatch files.
- The only observed pnpm settings were automatic global shims for Bun, Yarn,
  Deno and Node. Use the reviewed runtime manifests and check executable paths
  before adding any overrides. Leave generated uv receipts local.
- Restore the private Emacs checkout separately. It owns the Codex ACP version
  link. Leave the superseded emacs-local checkout out of the rebuild.

## Application data

| Application | What to preserve |
|---|---|
| Calibre | Back up `~/Calibre Library` including its database. Separately review `calibre/conversion/` for custom presets. Record needed plugins and preferences privately. Reinstall trusted compatible plugins. Exclude SMTP configuration, plugin secrets, caches and viewer state from the general selection. |
| GIMP | Review `GIMP/2.10/filters/`, `internal-data/custom.ggr` under that version and any custom tool presets. Export wanted assets and import them into the target version. No populated custom brush or script directories were observed. |
| LibreOffice | Review `libreoffice/4/user/` for user-created macros, databases, templates and dictionaries. Basic and database files exist. Verify authorship before including them. Restore reviewed files separately with LibreOffice closed. |
| Remmina | Preferences exist. No saved profiles were seen in `~/.local/share/remmina`. Recreate connections privately if needed. |

Put reviewed, non-sensitive exports under a selected Documents folder or add
the specific files to the [IDrive selection](idrive-backups.md#selection-review).
Test an import before wiping Focal. File presence alone cannot establish which
presets are valuable. Keep browser profiles, account stores, history, dconf
databases, session state and caches out of Git and the general backup selection.

## Repeat the audit

Run locally in the graphical session. Compare with `install.conf.yaml`,
`config/` and [software inventory](software-inventory.md). Keep raw listings private.

```sh
find ~/.config -mindepth 1 -maxdepth 1 -printf '%f\n' | sort
find ~/.config/autostart -name '*.desktop' -printf '%f\n'
xdg-settings get default-web-browser
for type in x-scheme-handler/http x-scheme-handler/https application/pdf image/png x-scheme-handler/mailto; do
  xdg-mime query default "$type"
done
for section in desktop/wm/keybindings settings-daemon/plugins/media-keys desktop/interface shell/keybindings; do
  dconf list "/org/gnome/$section/"
done
command -v node pnpm hatch
```

## Evidence

2026-12-13, Focal, base revision `8019050dd74bfd98c874ee37e67e6c830a4eeb16`
with in-progress IDrive changes. The tables above are the sanitized evidence.
Reviewed the local files and links, including these read-only checks:

```sh
find ~/.config -mindepth 1 -maxdepth 1 -printf '%f %l\n' | sort
grep -HE '^(Hidden|X-GNOME-Autostart-enabled|Exec)=' ~/.config/autostart/*
grep -n config install.conf.yaml
```

The dconf loop above used a temporary XDG_RUNTIME_DIR for sandbox access.
No active settings were applied. Resolute VM, graphical login, application
imports, new scheduled backup and full recovery remain unverified.
