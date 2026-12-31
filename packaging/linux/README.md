# Cyzer Gen (Lab) — Linux packaging

Experimental Linux artifacts for the native Linux build of Cyzer Gen:

1. **Portable bundle** — reproducible `tar.gz` with launcher and private
   libraries, built by `scripts/package-linux.sh`.
2. **Fedora RPM** — native package built from that bundle by
   `scripts/package-rpm.sh` (`rpmbuild` + `packaging/fedora/cyzer-gen.spec`).

Both artifacts bundle the same Blood binary, private runtime libraries and the
Inter / JetBrains Mono fonts used by the Android visual design. The UI carries
the desktop-native precision-instrument look: matte obsidian canvas, matte
cards, dark navigation rail at ≥900 px, Signal/Lumen green accents, frosted
result hero and lock/PIN sheets (`ui.Glass.Surface` + `ui.GlassRim`), and a
header with the official app icon beside an equal-size `CYZER` + green `GEN`
lockup. Real per-quad backdrop blur is Mac-only in `pkg/ui`; the frosted
surfaces approximate Haze with translucent fills, rim lighting, shadows and
blooms, so the bundle needs no extra runtime packages. Short viewports show a
vertical accent scroll pill with a fade at the top of the scrollable content
column. The app icon matches Android `app/src/main/ic_launcher-playstore.png`
(dark square, green password pill, three dark asterisks and pale cursor) and is
also bundled as a 96×96 RGBA runtime asset for the header.

## Build the portable bundle

```sh
# On this development machine the compiler lives in a mount namespace wrapper:
scripts/package-linux.sh
# or explicitly:
BLOOD=./toolchain/bin/blood-ns scripts/package-linux.sh
```

The script builds `app.main` with the pinned Blood toolchain, stages the binary
with `libwgpu_native.so`, the vendored `libsodium.so.23`, the eight bundled
fonts plus their OFL licenses and the app-icon RGBA asset
(`share/cyzer-gen/brand/cyzer-gen-icon.rgba`), writes the launcher, desktop
entry, AppStream metadata and icon, hashes every bundled file into
`SHA256SUMS`, then writes a reproducible `tar.gz` plus its `.sha256` file under
`dist/linux/`.

Why libsodium is vendored: the host Fedora toolchain installs `libsodium.so.26`
(requires `GLIBC_ABI_GNU2_TLS`), which cannot load on Ubuntu 24.04's glibc 2.39.
`app/vendor/libsodium/lib/libsodium.so.23` (Ubuntu 24.04 libsodium 1.0.18,
SHA-256 `fe00408090ea084504d7cb0130af56a22554fe299034b864551b65a64ca8a7b5`) is
linked through `lib_dirs` in `app/package.blood` and copied to `lib/` in the
bundle. The launcher prepends `lib/` to `LD_LIBRARY_PATH`, so the bundled copy is
used on both Ubuntu 24.04 and Fedora 42+.

Fonts come from `app/assets/fonts/` (`inter_{regular,medium,semibold,bold}.ttf`
and `jetbrains_mono_{regular,medium,semibold,bold}.ttf`, with `OFL-Inter.txt` and
`OFL-JetBrainsMono.txt`). The launcher exports `CYZER_GEN_FONT_DIR` pointing at
`share/cyzer-gen/fonts` and `CYZER_GEN_BRAND_DIR` pointing at
`share/cyzer-gen/brand`; the shell registers those files into `ui` face slots
16–23 at startup and uploads `cyzer-gen-icon.rgba` for the header. Resolution
order for fonts is `CYZER_GEN_FONT_DIR`, `app/assets/fonts`, `assets/fonts`,
then family-name fallback; the brand asset checks `CYZER_GEN_BRAND_DIR`,
`app/assets/brand`, `assets/brand`, falling back to a vector mark. Missing
assets never crash the UI.

Output layout:

```text
dist/linux/
  cyzer-gen-0.1.0-lab.1-linux-x86_64/
    cyzer-gen
    bin/cyzer-gen
    lib/libwgpu_native.so
    lib/libsodium.so.23
    share/applications/org.cyzer.gen.desktop
    share/metainfo/org.cyzer.gen.metainfo.xml
    share/icons/hicolor/scalable/apps/org.cyzer.gen.svg
    share/cyzer-gen/brand/cyzer-gen-icon.rgba
    share/cyzer-gen/fonts/inter_{regular,medium,semibold,bold}.ttf
    share/cyzer-gen/fonts/jetbrains_mono_{regular,medium,semibold,bold}.ttf
    share/cyzer-gen/fonts/OFL-Inter.txt
    share/cyzer-gen/fonts/OFL-JetBrainsMono.txt
    SHA256SUMS
  cyzer-gen-0.1.0-lab.1-linux-x86_64.tar.gz
  cyzer-gen-0.1.0-lab.1-linux-x86_64.tar.gz.sha256
```

Environment overrides for `scripts/package-linux.sh`:

| Variable | Default | Purpose |
|---|---|---|
| `BLOOD` | `toolchain/bin/blood-ns` if present, else `blood` | Compiler command |
| `VERSION` | `0.1.0-lab.1` | Bundle/release version string |
| `ARCH` | `uname -m` normalised to `x86_64` or `arm64` | Target architecture label |
| `OUT_DIR` | `<repo>/dist/linux` | Output directory |
| `WGPU_LIB` | toolchain `libwgpu_native.so` or `ldconfig` | Runtime wgpu library to bundle |
| `SODIUM_LIB` | `app/vendor/libsodium/lib/libsodium.so.23` | libsodium shared library to bundle |
| `SOURCE_DATE_EPOCH` | fixed release timestamp | Archive mtime for reproducible builds |

## Build the Fedora RPM

`rpmbuild` is required on the build machine (`sudo dnf install rpm-build`).
Run from the repository root:

```sh
# Builds the bundle first, then the RPM:
BLOOD=./toolchain/bin/blood-ns scripts/package-rpm.sh

# Or package the already-built bundle:
SKIP_BUNDLE=1 scripts/package-rpm.sh

# Package a specific existing tarball:
BUNDLE_TARBALL=dist/linux/cyzer-gen-0.1.0-lab.1-linux-x86_64.tar.gz \
    scripts/package-rpm.sh
```

The output filename includes the build host's RPM dist tag, e.g. on Fedora 45:

```text
dist/fedora/cyzer-gen-0.1.0-lab.1.fc45.x86_64.rpm
dist/fedora/cyzer-gen-0.1.0-lab.1.fc45.x86_64.rpm.sha256
```

The RPM installs with:

```sh
sudo dnf install ./dist/fedora/cyzer-gen-0.1.0-lab.1.fc45.x86_64.rpm
# or:
sudo rpm -ivh ./dist/fedora/cyzer-gen-0.1.0-lab.1.fc45.x86_64.rpm
```

Installed layout:

| Path | Contents |
|---|---|
| `/usr/bin/cyzer-gen` | POSIX launcher; sets `LD_LIBRARY_PATH`, `CYZER_GEN_FONT_DIR` and `CYZER_GEN_BRAND_DIR`, then execs the binary |
| `/usr/libexec/cyzer-gen/cyzer-gen` | Blood binary |
| `/usr/lib64/cyzer-gen/libwgpu_native.so` | Bundled wgpu-native v29 |
| `/usr/lib64/cyzer-gen/libsodium.so.23` | Bundled libsodium 1.0.18 ABI |
| `/usr/share/cyzer-gen/fonts/*.ttf`, `OFL-*.txt` | Inter + JetBrains Mono and licenses |
| `/usr/share/cyzer-gen/brand/cyzer-gen-icon.rgba` | 96×96 RGBA header app icon |
| `/usr/share/applications/org.cyzer.gen.desktop` | Desktop entry |
| `/usr/share/metainfo/org.cyzer.gen.metainfo.xml` | AppStream metadata |
| `/usr/share/icons/hicolor/scalable/apps/org.cyzer.gen.svg` | App icon |

The spec filters the private library directory out of automatic provides and
requires, so the package does not claim or depend on `libsodium.so.23` /
`libwgpu_native.so` as system sonames. `scripts/package-rpm.sh` passes
`QA_RPATHS=$((0x0002))` because the Blood binary carries
`RUNPATH=/usr/local/lib` and the launcher resolves the bundled libraries itself.
The RPM declares its public runtime dependencies (`libwayland-client`,
`libxkbcommon`, `libxcb`, `harfbuzz`, `fontconfig`, `freetype`, `mesa-libGL`,
`vulkan-loader`, `mesa-vulkan-drivers`, `libsecret`, `glib2`).

Environment overrides for `scripts/package-rpm.sh`:

| Variable | Default | Purpose |
|---|---|---|
| `BLOOD` | passed through to `package-linux.sh` | Compiler command when building the bundle |
| `VERSION` | `0.1.0-lab.1` | Bundle/RPM version string |
| `ARCH` | `uname -m` | Bundle/RPM architecture |
| `BUNDLE_TARBALL` | unset | Existing tarball to package |
| `SKIP_BUNDLE` | `0` | `1` reuses the existing tarball under `dist/linux/` |
| `OUT_DIR` | `<repo>/dist/fedora` | RPM output directory |
| `SOURCE_DATE_EPOCH` | fixed release timestamp | RPM build timestamp |

Clean-install evidence (Fedora 42 container, `--network=none`, no keyring, from
the 2026-12-30 packaging build), final-rebuild host checks and metadata
validation results (`desktop-file-validate`, `appstreamcli validate --no-net`)
are recorded in [`../../docs/qa/package-smoke.md`](../../docs/qa/package-smoke.md).

## Verify and run (portable bundle)

```sh
# Verify the archive hash and the per-file manifest.
( cd dist/linux && sha256sum -c cyzer-gen-0.1.0-lab.1-linux-x86_64.tar.gz.sha256 )
tar -xzf dist/linux/cyzer-gen-0.1.0-lab.1-linux-x86_64.tar.gz -C /tmp
( cd /tmp/cyzer-gen-0.1.0-lab.1-linux-x86_64 && sha256sum -c SHA256SUMS )

# Launch without Blood on PATH; the launcher finds libwgpu_native.so beside it.
env -i HOME="$HOME" XDG_RUNTIME_DIR="$XDG_RUNTIME_DIR" \
    WAYLAND_DISPLAY="$WAYLAND_DISPLAY" DISPLAY="$DISPLAY" \
    PATH=/usr/bin:/bin /tmp/cyzer-gen-0.1.0-lab.1-linux-x86_64/cyzer-gen
```

## Runtime requirements

The artifacts contain the compiled app, `libwgpu_native.so`,
`libsodium.so.23` and the fonts. Install these runtime packages on the target
machine (Ubuntu 24.04 names shown; Fedora 42 equivalents in parentheses; the
RPM declares the Fedora packages automatically):

- `libwayland-client0` (`libwayland-client`), `libxkbcommon0` (`libxkbcommon`),
  `libxcb1` + `libxcb-randr0` (`libxcb`)
- `libharfbuzz0b` (`harfbuzz`), `libfontconfig1` (`fontconfig`),
  `libfreetype6` (`freetype`)
- `libgl1` (`mesa-libGL`), `libvulkan1` (`vulkan-loader`) and
  `mesa-vulkan-drivers` (GPU/software Vulkan ICD for the `ui` host)
- `libsecret-1-0` (`libsecret`), `libglib2.0-0t64` (`glib2`) for Secret Service
- A running Wayland or X11 session with a working GPU/Vulkan or GL stack
- A Secret Service provider (e.g. gnome-keyring) for persistent key storage;
  without one the app stays usable in documented volatile mode

`libsodium23` is **not** required on the target: the bundled `libsodium.so.23`
is loaded first via `LD_LIBRARY_PATH` (`ldd` in the bundle shows the `lib/`
path). Inter and JetBrains Mono do **not** need to be installed system-wide;
the bundled TTFs are loaded through `CYZER_GEN_FONT_DIR`. Clean Ubuntu 24.04 and
Fedora 42 container smoke results plus Fedora 42 RPM install/launch evidence
are recorded in [`../../docs/qa/package-smoke.md`](../../docs/qa/package-smoke.md).

## Desktop integration (optional for tar.gz)

For a per-user install of the portable bundle, copy:

```sh
install -Dm755 cyzer-gen                  ~/.local/bin/cyzer-gen
install -Dm644 share/applications/org.cyzer.gen.desktop ~/.local/share/applications/org.cyzer.gen.desktop
install -Dm644 share/icons/hicolor/scalable/apps/org.cyzer.gen.svg \
    ~/.local/share/icons/hicolor/scalable/apps/org.cyzer.gen.svg
install -Dm644 share/metainfo/org.cyzer.gen.metainfo.xml \
    ~/.local/share/metainfo/org.cyzer.gen.metainfo.xml
```

The bundle is labelled experimental/Lab until Blood reaches 1.0 and the release
gate in `PLAN.md` Phase 6 is signed off.
