# Optional developer tooling

The Resolute profile keeps the minimal install small and exposes broader
developer tools through named opt-in groups. `--profile full-recreation` selects
all groups described here.

## Native development packages

`--install-native-development` installs these packages from Ubuntu Resolute:

- `build-essential` supplies the GCC compiler, C/C++ standard build tools, and
  `make`.
- `clangd` provides C/C++ navigation and diagnostics through Emacs Eglot.
- `clang-format` provides the formatter already called by the Emacs C module.
- `cmake`, `ninja-build`, and `pkg-config` provide common native build metadata
  and build tools.
- `gdb` provides source-level debugging.

`clang-format` and `clangd` use Ubuntu's unversioned defaults. Resolute currently
publishes the 21.x defaults; projects that enforce another formatter version
should pin it in their own build or CI environment. CMake projects should emit
`compile_commands.json` for clangd. Bear, ccache, clang-tidy, Valgrind, strace,
and perf remain project-driven additions rather than base dependencies.

## Shared developer CLI tools

`--install-developer-cli` installs:

- **ast-grep 0.51.3**, invoked as `ast-grep`. The archive also contains the
  `sg` alias; provisioning extracts only `ast-grep`, so it does not shadow
  Ubuntu's separate `/usr/bin/sg` command.
- **watchexec 2.8.0**, a file watcher that reruns a chosen command. Its pinned
  x86-64 musl release is self-contained.
- **hyperfine** is part of `--install-cli-enhancements`, alongside the existing
  ripgrep, fd-find, jq, bat, eza, zoxide, and fzf group.

ast-grep and watchexec are pinned standalone upstream releases. The installer
validates their archive SHA-256, extracts only the named executable, installs
it below `~/.local/share/dotfiles-tools/developer-tools/<tool>/<version>/`, and
publishes a symlink in `~/.local/bin`. Old managed versions remain available.
A pre-existing command is preserved and accepted when it reports the declared
version; a different version is preserved and reported as a conflict.
`config/update-sources.json` reports newer release candidates; it never changes
the pins automatically.

## Validation and screenshot tools

`--install-validation-tools` includes actionlint 1.7.12, matching the pinned
version in CI. The local pre-commit hook runs it on changed GitHub Actions YAML.
The binary is SHA-256 checked against the same release archive digest used by
CI.

`--install-screenshot-tools` installs ImageMagick and Tesseract OCR from Ubuntu.
ImageMagick is useful for cropping/resizing screenshots before sharing them;
Tesseract can extract text when the screenshot is the only record. Neither is
required for provisioning or ordinary Emacs work.

## Pins and update policy

The release versions, URLs, archive types, members, and SHA-256 values live in
`config/developer-tools.json`. The Resolute full-recreation profile includes
the native development group, these developer CLI tools, validation tools, and
screenshot tools; the minimal profile does not. To update one, review upstream
release notes and supported assets, update the version/URL/checksum together,
run `./update-check`, validate Ansible syntax and profile check mode, then apply
and confirm a second apply converges in the disposable Resolute VM.

The [ast-grep release](https://github.com/ast-grep/ast-grep/releases/tag/0.51.3)
publishes binaries but no checksum file alongside the release assets; its
pinned archive hash was cross-checked against two third-party release catalogs
that identify the bytes as matching GitHub's release. Recheck that provenance
when updating the pin. Watchexec publishes a checksum sidecar; the pinned
archive hash was cross-checked against its release catalog. [Actionlint's
release](https://github.com/rhysd/actionlint/releases/tag/v1.7.12) hash matches
this repository's CI declaration. These top-level archive hashes do not pin
Ubuntu package dependencies or any project dependencies.
