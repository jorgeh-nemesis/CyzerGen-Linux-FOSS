# ADR 0002 — Linux packaging format: portable tar.gz, not AppImage

- **Status:** accepted (Phase 5)
- **Applies to:** Cyzer Gen for Linux `v0.1.0-lab.1` (x86_64)
- **Related:** `scripts/package-linux.sh`, `packaging/linux/README.md`,
  `docs/qa/package-smoke.md`, `docs/adr/0001-storage-and-crypto.md`

## Context

Phase 5 asks for an experimental Linux artifact a non-developer can download,
extract, run and verify. The two realistic candidates were:

1. **Portable `.tar.gz`** with a launcher script, bundled private shared
   libraries (`lib/libwgpu_native.so`, `lib/libsodium.so.23`), desktop entry,
   AppStream metadata, icon and `SHA256SUMS`.
2. **AppImage** wrapping the same tree with a type-2 runtime and an
   `AppRun`/desktop integration.

Constraints specific to this app:

- The binary needs the **Vulkan loader and a Vulkan ICD** at run time
  (`wgpu-native`). In clean Ubuntu 24.04 containers the window only opens when
  `mesa-vulkan-drivers` is installed; without an ICD in
  `/usr/share/vulkan/icd.d`, GPU initialisation fails.
- The binary needs the desktop session's **Wayland or X11 sockets** and the
  **D-Bus session bus** for Secret Service (`libsecret` → keyring daemon). A
  sandboxed AppImage that intercepts or typoed the environment often breaks
  keyring or GPU access unless the user installs extra FUSE/AppImageLauncher
  integration.
- `libwgpu_native.so` is 9.3 MB and `libsodium.so.23` 355 KB; both are already
  bundled cleanly in the tar.gz (archive ~5.4 MB compressed with fonts). AppImage adds a
  runtime (~1–2 MB) plus FUSE mounting or self-extraction overhead for no
  functional gain.
- The project is at `lab` maturity with a single x86_64 target; distro-native
  packages (`.deb`, `.rpm`, Flatpak) are out of scope for this release.

## Decision

**Keep the portable `.tar.gz` as the supported Linux artifact. Reject
AppImage for `v0.1.0-lab.1`.**

- `scripts/package-linux.sh` produces a reproducible archive
  (`--sort=name`, fixed mtime, numeric 0:0 owner, `gzip -n`) with:
  - `bin/cyzer-gen` (the Blood binary)
  - `lib/libwgpu_native.so` (wgpu-native v29)
  - `lib/libsodium.so.23` (libsodium 1.0.18 ABI, vendored)
  - `cyzer-gen` POSIX launcher that prepends `lib/` to `LD_LIBRARY_PATH` and
    execs the binary
  - `.desktop`, AppStream metainfo, SVG icon under `share/`
  - `share/cyzer-gen/fonts/` — Inter + JetBrains Mono TTFs and OFL licenses
  - `SHA256SUMS` for every bundled file, plus an archive `.sha256`
- Runtime library dependencies that cannot be bundled portably (Wayland/X11
  client libraries, xkbcommon, xcb, harfbuzz/fontconfig/freetype, libGL,
  Vulkan loader + Mesa Vulkan ICD, libsecret/GLib) are documented per distro
  in `packaging/linux/README.md` and verified in clean Ubuntu 24.04 and Fedora
  42 containers (`docs/qa/package-smoke.md`).
- If a future release wants single-file distribution, AppImage can be
  revisited on top of the same staged tree and launcher, with explicit smoke
  tests for FUSE availability, Vulkan ICD discovery and Secret Service across
  Wayland and X11.

## Why not AppImage now

| Concern | tar.gz + launcher | AppImage |
|---|---|---|
| Vulkan driver discovery | Uses system loader/ICD normally | Same, but AppImage runtime env isolation can hide ICDs or `LD_LIBRARY_PATH` overrides |
| Wayland/X11 + D-Bus access | Direct, session sockets untouched | Requires FUSE (or `--appimage-extract`), can sandbox env; keyring/permissions need fiddling |
| Reproducibility / verification | Plain tar + `SHA256SUMS`, auditable | Adds ELF runtime + squashfs; verification must account for runtime |
| CI/container smoke | Just extract and run | Needs FUSE in container or extract flag; extra moving parts |
| Size | ~5.4 MB | ~6+ MB with runtime |

No functional requirement of Cyzer Gen (GPU window, text clipboard, PT-BR
input, keyring persistence, no network) is solved by AppImage that the tar.gz
does not already solve.

## Consequences

- Users install the short documented runtime package list, extract the archive,
  verify `SHA256SUMS`, and run `./cyzer-gen-0.1.0-lab.1-linux-x86_64/cyzer-gen`.
- Desktop-file installation is optional and manual for this lab build.
- The packaging format can be revisited after the Lab period without changing
  the app binary or runtime contract.

## Addendum (2026-12-30) — Fedora RPM added alongside the tarball

The owner asked for a working Fedora app in addition to the portable bundle.
The decision above is amended to add a **secondary Fedora-native RPM** while
keeping the reproducible `tar.gz` as the primary cross-distro artifact:

- `scripts/package-rpm.sh` stages the existing bundle (or builds it first),
  runs `rpmbuild -bb` against `packaging/fedora/cyzer-gen.spec`, and writes
  `dist/fedora/cyzer-gen-<version>.<dist>.<arch>.rpm` plus `.sha256`.
- The RPM installs `/usr/bin/cyzer-gen` (launcher), the binary under
  `/usr/libexec/cyzer-gen/`, private libs under `/usr/lib64/cyzer-gen/`, the
  bundled fonts under `/usr/share/cyzer-gen/fonts/`, and the desktop/metainfo/
  icon files. It declares public runtime packages and filters private
  `libsodium.so.23` / `libwgpu_native.so` out of automatic provides/requires.
- The binary's `RUNPATH=/usr/local/lib` is allowed through `check-rpaths` via
  `QA_RPATHS=$((0x0002))`; the launcher resolves private libraries through
  `LD_LIBRARY_PATH` and sets `CYZER_GEN_FONT_DIR`.
- Verified in a clean Fedora 42 container (`--network=none`): `rpm -ivh` rc=0,
  `ldd` resolves both private libs from `/usr/lib64/cyzer-gen`, X11 launch stays
  alive 8 s with a visible `Cyzer Gen` window. Details in
  `docs/qa/package-smoke.md` and `packaging/linux/README.md`.
- AppImage remains rejected. Flatpak and `.deb` remain future work; the
  tarball covers Ubuntu/Debian for this release.
