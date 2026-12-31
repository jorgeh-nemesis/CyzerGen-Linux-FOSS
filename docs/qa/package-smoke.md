# Package smoke test — clean environments (P5-04)

> **Revision note (2026-12-31).** The clean-container runs below were recorded
> on the 2026-12-30 packaging build (`660984e3…` / `447337b1…`). After the final
> desktop redesign, app-icon header asset and repository URL update, the
> artifacts were rebuilt as:
>
> - portable tarball `cyzer-gen-0.1.0-lab.1-linux-x86_64.tar.gz`, 5,696,825 bytes,
>   SHA-256 `800e9a47bdea37e32c7709696dd3fdb04fed6aeed8e34e06c5d6c2266a77ca9f`
> - Fedora RPM `cyzer-gen-0.1.0-lab.1.fc45.x86_64.rpm`, 4,057,971 bytes,
>   SHA-256 `a2db7e56130e762666c5b91e5a5c4acdf4f82bd1330f835248173b68419fba26`
> - `bin/cyzer-gen`, 1,989,616 bytes,
>   SHA-256 `8a2982383e16ce62dc4696f7fbd6ed13c88e3d9cf1f5c9559e81676189a6865c`
>
> The rebuilt bundle was verified on the host (`SHA256SUMS` all OK, brand asset
> present, launcher exports `CYZER_GEN_BRAND_DIR`, RPM file list includes the
> brand asset and updated metainfo) and the redesigned UI was exercised live
> under X11. A clean-container rerun against these exact final hashes has not
> been performed yet.

- **Date:** 2026-12-30 (clean containers); 2026-12-31 (final rebuild host checks)
- **Artifacts under clean-container test (2026-12-30):**
  - Portable tarball `cyzer-gen-0.1.0-lab.1-linux-x86_64.tar.gz`
    - size 5,674,539 bytes
    - SHA-256 `660984e330942fe1ce0f4612557a48f4a7e2b96f557631a7e2a15948c61d744e`
  - Fedora RPM `cyzer-gen-0.1.0-lab.1.fc45.x86_64.rpm`
    - size 4,042,481 bytes
    - SHA-256 `447337b11a7d59a5c5447d0455e188370947b15737992bb3a197182025e27dec`
- **Host for containers:** Fedora 45, Podman, Wayland `wayland-0` + Xwayland
  `:0`, `/dev/dri` passthrough.
- **Method:** clean distro images with only the documented runtime packages
  installed; no Blood toolchain, no build tree, **no network**
  (`podman run --network=none`). The final tarball was copied into each clean
  container, extracted under `/opt/new`, and verified with
  `sha256sum -c SHA256SUMS` before launch. Containers run with no Secret
  Service provider, so the app follows the documented volatile-mode path.

## Ubuntu 24.04.5 LTS

Image `localhost/cyzer-smoke-ubuntu24` is based on `docker.io/library/ubuntu:24.04`
with the documented runtime packages (no build tools, no Blood):

```text
PRETTY_NAME="Ubuntu 24.04.5 LTS"
libfontconfig1 2.15.0-1.1ubuntu2
libfreetype6 2.13.2+dfsg-1ubuntu0.2
libgl1 1.7.0-1build1
libharfbuzz0b 8.3.0-2ubuntu0.1
libsecret-1-0 0.21.4-1build3
libsodium23 1.0.18-1ubuntu0.24.04.1
libvulkan1 1.3.275.0-1build1
libwayland-client0 1.22.0-2.1build1
libxcb-randr0 1.15-1ubuntu2
libxcb1 1.15-1ubuntu2
libxkbcommon0 1.6.0-1build1
mesa-vulkan-drivers 25.2.8-0ubuntu0.24.04.5
```

| Check (2026-12-30 tarball) | Result |
|---|---|
| `sha256sum -c SHA256SUMS` after extraction | all files OK (including 8 fonts + 2 licenses) |
| Bundle font directory | 10 files (`share/cyzer-gen/fonts`) |
| Launch under X11 (`DISPLAY=:0`, read-only `XAUTHORITY`, `/tmp/.X11-unix`, `--device /dev/dri`, inner `timeout 6`) | `rc=124` (window stayed alive), stderr empty |
| Network during run | disabled (`--network=none`) |
| Secret Service | absent → volatile mode; no crash, window opens |

That build's binary (`bin/cyzer-gen` SHA-256
`bc3576f2a3f2e41c48504f91036b0303c25e9e55cd75a874dacd6e233c485e48`) was
exercised under X11 and Wayland in this image: both launches `rc=124`, stderr
empty. Earlier runs of the same source on the prior revision gave Wayland idle
RSS ~108–119 MB / 7 threads, X11 ~118 MB / 7 threads; start-up to RSS > 50 MB
60–74 ms over 3 runs. The final archive was re-extracted and re-launched as
above after the resize, libsecret-shim and frosted-glass restyle revisions.

## Fedora 42

Image `localhost/cyzer-smoke-fedora42` is based on `docker.io/library/fedora:42`
with the documented runtime packages (no build tools, no Blood):

```text
PRETTY_NAME="Fedora Linux 42 (Container Image)"
fontconfig-2.16.0-2.fc42.x86_64
freetype-2.13.3-2.fc42.x86_64
glib2-2.84.4-1.fc42.x86_64
harfbuzz-10.4.0-2.fc42.x86_64
libsecret-0.21.7-4.fc42.x86_64
libsodium-1.0.21-3.fc42.x86_64
libwayland-client-1.24.0-1.fc42.x86_64
libxcb-1.17.0-5.fc42.x86_64
libxkbcommon-1.8.1-1.fc42.x86_64
mesa-libGL-25.1.9-1.fc42.x86_64
mesa-vulkan-drivers-25.1.9-1.fc42.x86_64
vulkan-loader-1.4.313.0-1.fc42.x86_64
```

### Portable tarball

| Check (2026-12-30 tarball) | Result |
|---|---|
| `sha256sum -c SHA256SUMS` after extraction | all files OK |
| Bundle font directory | 10 files |
| Launch under X11 (inner `timeout 6`) | `rc=124`, stderr empty |
| Network | disabled (`--network=none`) |
| Bundled libs resolve from `lib/` | `LD_LIBRARY_PATH=$PWD/lib ldd bin/cyzer-gen` resolves `libsodium.so.23` and `libwgpu_native.so` inside the bundle |

As on Ubuntu, the final rebuilt binary was launched under X11 in this image:
`rc=124`, stderr empty (Wayland launch was verified on the final binary in the
Ubuntu 24.04 container: `rc=124`, stderr empty; earlier Fedora 42 run of the
prior revision gave Wayland idle RSS 88,392 kB / 7 threads). Final archive
re-extraction and X11 launch were repeated after the resize, libsecret-shim and
frosted-glass restyle revisions.

### Fedora RPM — install and launch

The final RPM (filename `.fc45` because it was built on Fedora 45; the spec
emits `%{?dist}`) was copied into the clean Fedora 42 container with
`--network=none`, no keyring and no Blood toolchain, then installed with
`rpm -ivh`.

| Check | Result |
|---|---|
| `rpm -ivh /tmp/cyzer.rpm` | `RPM_INSTALL_RC=0`; installed `cyzer-gen-0.1.0-lab.1.fc45.x86_64` |
| `rpm -qpR` private sonames | no `libsodium.so.23` / `libwgpu_native.so` requirement; runtime deps are public Fedora package names |
| Installed layout (final rebuild adds `/usr/share/cyzer-gen/brand/cyzer-gen-icon.rgba`) | `/usr/bin/cyzer-gen`, `/usr/libexec/cyzer-gen/cyzer-gen`, `/usr/lib64/cyzer-gen/{libwgpu_native.so,libsodium.so.23}`, 10 font files under `/usr/share/cyzer-gen/fonts`, brand icon, desktop entry, metainfo, SVG icon |
| Launcher expansion | `LIBDIR=/usr/lib64/cyzer-gen`, `FONTDIR=/usr/share/cyzer-gen/fonts`, exec `/usr/libexec/cyzer-gen/cyzer-gen` |
| `LD_LIBRARY_PATH=/usr/lib64/cyzer-gen ldd /usr/libexec/cyzer-gen/cyzer-gen` | `libwgpu_native.so` → `/usr/lib64/cyzer-gen/libwgpu_native.so`; `libsodium.so.23` → `/usr/lib64/cyzer-gen/libsodium.so.23`; no `not found` |
| Launch under X11 (`timeout 8 /usr/bin/cyzer-gen`, inner) | `LAUNCH_RC=124`, stderr empty; host `wmctrl -l` showed the `Cyzer Gen` window during the run |
| Network during run | disabled (`--network=none`) |
| Secret Service | absent → volatile mode; no crash, window opens |
| `desktop-file-validate` on packaged desktop entry | rc=0; one non-fatal hint (`Categories` `Security` could be extended with `Settings`/`System`) |
| `appstreamcli validate --no-net` on packaged metainfo | rc=0, validation successful (homepage + developer fields added) |

The RPM layout was also extracted with `rpm2cpio | cpio` on the host and checked
with the same `sha256sum`/`ldd`/metadata tools; results matched the container
install.

## Visual QA evidence

- `docs/qa/cyzer-gen-linux-desktop-{generator,result,recent,nist,history,settings}-ptbr.png`
  — live X11 captures of the redesigned UI at 1000×700 with the app-icon header,
  equal-size `CYZER` + green `GEN` lockup, matte card surfaces, frosted result
  hero/recent preview and wide rail + two-column generator. Narrow PT-BR
  captures at 560×860 and 429×531 are `cyzer-gen-linux-generator-ptbr.png`,
  `cyzer-gen-linux-scroll-tall.png` and `cyzer-gen-linux-scroll-small.png`;
  `cyzer-gen-linux-lock-frosted.png` and
  `cyzer-gen-linux-desktop-lock-ptbr.png` cover the frosted lock/PIN sheet.
  The Android baseline screens are
  `~/AndroidStudioProjects/Cyzer Gen/assets/screenshots/cyzer-gen-generator.png`
  and `cyzer-gen-nist-unlock.png`; the desktop icon mirrors
  `app/src/main/ic_launcher-playstore.png`.
- Window was confirmed via `DISPLAY=:0 wmctrl -l` (`Cyzer Gen`) and captured with
  ImageMagick `import`/`magick import -window <id>`. Wayland screen capture was
  not scripted; the app was launched under X11 for the capture.

## What this smoke does and does not prove

**Proven:**

- The 2026-12-30 tarball extracts and verifies with `SHA256SUMS` on clean
  Ubuntu 24.04 and Fedora 42; its RPM installs from scratch on clean Fedora 42
  with no network and private libs/fonts resolve from the package paths. The
  2026-12-31 rebuild was verified on the host for hashes, layout and launch;
  clean-container rerun is pending.
- No Blood toolchain or build dependencies required.
- Binary, soname resolution, X11 window creation and Vulkan (software)
  rendering initialisation survive startup with no network and no keyring
  daemon on the 2026-12-30 build; that binary also survived Wayland launch in
  the clean Ubuntu 24.04 container.
- AppStream metadata validates cleanly; desktop entry validates with only a
  category hint.
- The final tarball's PT-BR generator screen was visually captured live under
  X11 on the 2026-12-30 build (Android dark/green frosted-glass iteration at
  that time); the final 2026-12-31 redesign captures are listed above and live
  in `docs/qa/`.

**Not proven in the containers (honest gap):**

- Interactive click-through (generate, copy, open history, switch language,
  enable PIN, lock/unlock, exit) was **not** scripted in the container; the
  container check is launch-liveness + checksum + no-network. Those flows are
  covered by 150 native tests including headless UI flows, wide/narrow
  responsive layout, resize regressions and
  persistence tests, and the host launches. A full manual visual matrix across both locales,
  fractional scaling, long secrets and lock/wizard/settings screens was not
  performed; generator plus lock/wizard captures are recorded and settings/NIST
  were inspected live on the same source, but the full matrix remains open.
- Live Secret Service persistence inside a container with a real keyring daemon
  was not exercised (containers have no keyring by design here).
