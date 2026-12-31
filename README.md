# Cyzer Gen for Linux

Native Linux desktop port of **Cyzer Gen 1.4.0** (Android), written in
[Blood](https://blood-lang.org) with `pkg/ui` and a GPU-rendered window.
Local-only password/passphrase generator with live entropy, presets, history,
PIN lock and a PT-BR (default) / English UI. The desktop-native "precision
instrument" redesign uses a matte obsidian canvas (`#0B0E0D`), layered matte
cards (`#141917`), a dark navigation rail (`#0E1211`), Signal green (`#00CF6A`
/ Lumen `#5BE38C`) and frosted surfaces only for the result hero and lock/PIN
sheets, with bundled Inter + JetBrains Mono faces. The header shows the Cyzer
Gen app icon beside an equal-size `CYZER` + green `GEN` lockup.

The default window is 1000×700 and resizable down to 420×520. At 900 px and
wider the shell switches to a left navigation rail and a two-column generator
workbench (controls left, result/recent right); narrower widths keep the top
tabs and single-column form. Sliders, tabs, lock/wizard overlays and scrolling
follow the live viewport. The shipping app has **no network
capability** (no `.Net` in `app/package.blood`) and uses only local storage.

## Download

Prebuilt artifacts are attached to the GitHub prerelease:

**https://github.com/jorgeh-nemesis/CyzerGen-Linux-FOSS/releases/tag/v0.1.0-lab.1**

- **Portable tarball (recommended for most distros, including Linux Mint 22):**
  `cyzer-gen-0.1.0-lab.1-linux-x86_64.tar.gz` — bundles the binary, private
  libs, fonts and brand icon; requires x86_64, glibc ≥ 2.38, Wayland/X11 and
  Vulkan plus the runtime packages below.
- **Fedora RPM:** `cyzer-gen-0.1.0-lab.1.fc45.x86_64.rpm` — convenience package
  for Fedora; installs the same binary and assets from the tarball.

```sh
# Portable tarball
curl -LO https://github.com/jorgeh-nemesis/CyzerGen-Linux-FOSS/releases/download/v0.1.0-lab.1/cyzer-gen-0.1.0-lab.1-linux-x86_64.tar.gz
sha256sum -c cyzer-gen-0.1.0-lab.1-linux-x86_64.tar.gz.sha256
tar -xzf cyzer-gen-0.1.0-lab.1-linux-x86_64.tar.gz
cd cyzer-gen-0.1.0-lab.1-linux-x86_64
sha256sum -c SHA256SUMS
./cyzer-gen
```

```sh
# Fedora RPM
curl -LO https://github.com/jorgeh-nemesis/CyzerGen-Linux-FOSS/releases/download/v0.1.0-lab.1/cyzer-gen-0.1.0-lab.1.fc45.x86_64.rpm
sudo dnf install ./cyzer-gen-0.1.0-lab.1.fc45.x86_64.rpm
```

Project plan and task tracking: [`PLAN.md`](PLAN.md).
Baseline scope and deliberate desktop gaps: [`docs/SCOPE.md`](docs/SCOPE.md).

## Layout

```
workspace.blood          workspace manifest (pins toolchain 0.0.27)
app/
  package.blood          package manifest (entry app.main, caps, ui deps)
  src/
    app.blood            pure app state, tabs, lock/unlock, history contract
    i18n.blood           PT-BR + English catalogs (94 keys)
    domain/              character_pools, entropy, options, word_list,
                         password_generator, parity fixtures tests
    ui/                  screens, PIN wizard/lock, shell, clipboard/storage controllers
    platform/            libsodium FFI, Secret Service keyring, encrypted store,
                         PIN vault, lockout, clipboard, history
  assets/fonts/          bundled Inter + JetBrains Mono TTFs and OFL licenses
  vendor/libsodium/      vendored libsodium 1.0.18 (`libsodium.so.23`) ABI for linking
fixtures/
  domain_vectors.json    Android-derived parity vectors (tools/generate_fixtures.py)
scripts/
  check.sh               local check + test + progress gate
  update-progress.py     evidence-driven PLAN.md checkbox updater
toolchain/               host-specific pinned compiler record and wrapper
spike/                   Phase 0 feasibility spikes (hello-ui, reports)
```

## Prerequisites

- Linux x86_64 with a Wayland or X11 session and Vulkan/GPU support.
- [Blood](https://blood-lang.org) **0.0.27** — the workspace pins this
  version with `toolchain: "0.0.27"`.
  Install the installer, then let the workspace pin select the toolchain:

  ```sh
  curl -fsSL https://blood-lang.org/install.sh | sh -s -- --version 0.0.27
  export PATH="$HOME/.blood/bin:$PATH"
  blood --version   # blood 0.0.27
  ```

- System build libraries for `pkg/ui` (Debian/Ubuntu names):

  ```sh
  sudo apt-get install -y --no-install-recommends \
    clang lld pkg-config \
    libwayland-dev libxkbcommon-dev libdbus-1-dev \
    libsecret-1-dev libglib2.0-dev \
    libfontconfig-dev libfreetype-dev libharfbuzz-dev \
    libx11-dev libxcb1-dev libxi-dev libxrandr-dev \
    libgl1-mesa-dev libvulkan-dev
  ```

  On Fedora: `clang lld pkgconf-pkg-config wayland-devel libxkbcommon-devel
  dbus-devel libsecret-devel glib2-devel fontconfig-devel freetype-devel
  harfbuzz-devel libX11-devel libxcb-devel libXi-devel libXrandr-devel
  mesa-libGL-devel vulkan-loader-devel`.

- Runtime: a working Wayland or X11 compositor with Vulkan/GL, and the bundled
  `lib/libwgpu_native.so` plus `lib/libsodium.so.23`. Runtime package names for
  Ubuntu 24.04 and Fedora are listed in
  [`packaging/linux/README.md`](packaging/linux/README.md).

On this development machine the compiler lives in a private mount namespace
(no system Clang/devel packages); use the wrapper `toolchain/bin/blood-ns`
instead of `blood` — see [`toolchain/README.md`](toolchain/README.md).

## Commands

Run from the repository root.

```sh
# Type, syntax and capability check of every workspace member
blood check

# Native test suite (domain, i18n, app state, parity fixtures)
blood test

# Run a single test by name
blood test 'app.domain.password_generator.character class guarantee'

# Build the native binary
blood build app.main -o cyzer-gen

# Run the GUI app (needs a display; not run in headless CI)
blood run app.main

# Local gate: check + test + PLAN.md progress verification
scripts/check.sh
# or with the namespace wrapper on this machine:
BLOOD=./toolchain/bin/blood-ns scripts/check.sh

# Update PLAN.md checkboxes/summary from evidence on disk (never tick by hand)
python3 scripts/update-progress.py
python3 scripts/update-progress.py --check

# Regenerate the Android parity fixtures
python3 tools/generate_fixtures.py
```

## Packaging

Linux release artifacts are produced by `scripts/package-linux.sh` (portable
`tar.gz`) and `scripts/package-rpm.sh` (Fedora RPM built from that bundle). The
bundle contains the binary, `libwgpu_native.so`, `libsodium.so.23`, the bundled
Inter/JetBrains Mono fonts with OFL licenses, a launcher script, desktop entry,
AppStream metadata, icon matching Android `ic_launcher-playstore.png`, per-file
`SHA256SUMS` and archive sha256. Run from the repository root:

```sh
scripts/package-linux.sh
# or on this machine:
BLOOD=./toolchain/bin/blood-ns scripts/package-linux.sh

# Fedora RPM (needs rpm-build; reuses the bundle built above):
SKIP_BUNDLE=1 scripts/package-rpm.sh
```

The portable result lands under `dist/linux/`:

```text
cyzer-gen-0.1.0-lab.1-linux-x86_64/
  bin/cyzer-gen
  lib/libwgpu_native.so
  lib/libsodium.so.23
  cyzer-gen                 # launcher: sets LD_LIBRARY_PATH, CYZER_GEN_FONT_DIR, execs bin/
  share/applications/org.cyzer.gen.desktop
  share/metainfo/org.cyzer.gen.metainfo.xml
  share/icons/hicolor/scalable/apps/org.cyzer.gen.svg
  share/cyzer-gen/brand/cyzer-gen-icon.rgba  # runtime header icon (96×96)
  share/cyzer-gen/fonts/    # 8 TTFs + 2 OFL license files
  SHA256SUMS
```

The Fedora RPM lands under `dist/fedora/` (`cyzer-gen-0.1.0-lab.1.fc45.x86_64.rpm`
on the Fedora 45 build host) and installs with
`sudo dnf install ./dist/fedora/cyzer-gen-0.1.0-lab.1.fc45.x86_64.rpm`.

Both run without Blood on `PATH`. See `packaging/linux/README.md` for the
runtime packages, installed RPM layout, verification commands and environment
overrides. The release remains experimental/Lab until Phase 6 sign-off in
`PLAN.md`.

## Flags and configuration

- **Capabilities**: `app/package.blood` grants `.Random`, `.Fs`, `.Env` and
  `.Clock` for local generation/storage, plus the fixed `ui`/`ui.app` FFI
  deps. `.Net` is intentionally absent; the zero-network guard in Phase 3
  enforces this in scripts and CI.
- **Locale**: PT-BR is the default; English is selectable in Settings
  (`app.Language.En`). Copy keys live in `app/src/i18n.blood`.
- **Data location**: XDG config/data under `$XDG_CONFIG_HOME/cyzer-gen` and
  `$XDG_DATA_HOME/cyzer-gen` (see Phase 3 storage ADR).

## Testing notes

- `blood test` must be invoked from the repository root so parity tests can
  read `fixtures/domain_vectors.json`.
- Domain tests inject deterministic randomness through the `RandomSource`
  service; production wires `RandomSource.Os` over `std.sys.Random`
  (getentropy) with no seeded stream.
- Visual and manual accessibility checks (PT-BR input, dead keys, clipboard,
  screen reader) are tracked as manual tasks in `PLAN.md`. Live PT-BR X11
  captures cover the wide desktop at 1000×700: generator, result, recent,
  NIST, history, settings (`docs/qa/cyzer-gen-linux-desktop-*-ptbr.png`), plus
  the narrow generator/resize views (`cyzer-gen-linux-generator-ptbr.png`,
  `scroll-small.png` at 429×531 and `scroll-tall.png` at 560×860) and
  the lock/wizard overlay (`cyzer-gen-linux-lock-frosted.png`). Headless tests
  cover narrow/wide breakpoint, rail navigation, two-column generator,
  recent-preview click and action priority. Full locale/scaling/long-secret
  visual QA remains P4-09.
