# Phase 0 report — relocatable Linux bundle for the hello window (P0-06)

- **Date:** 2026-12-30
- **Host:** Fedora Linux 45, x86_64, GNOME Wayland + Xwayland.
- **Script:** `spike/hello-ui/package-linux.sh`.

## What the script does

Stages the compiled `spike/hello-ui/hello_ui` binary with the runtime library
it needs beside it, writes a relocatable launcher, checksums every file and
packs a reproducible `tar.gz`:

```text
dist/spike-hello-ui/hello-ui-linux-x86_64/
  hello-ui                  launcher: sets LD_LIBRARY_PATH to lib/, execs bin/
  bin/hello-ui              compiled spike binary
  lib/libwgpu_native.so     wgpu-native v29 runtime from the toolchain
  SHA256SUMS
dist/spike-hello-ui/hello-ui-linux-x86_64.tar.gz
dist/spike-hello-ui/hello-ui-linux-x86_64.tar.gz.sha256
```

The archive is built with sorted entries, fixed mtime (`SOURCE_DATE_EPOCH`,
default `1798588800`), numeric 0:0 ownership and `gzip -n`, matching the
production `scripts/package-linux.sh`.

## Measured output

| Item | Size (bytes) | SHA-256 |
|---|---:|---|
| `hello-ui-linux-x86_64.tar.gz` | 3,980,893 | `8016f779675fc6fe9d49416dab62569eb32b3112900445046fe46f44ff1f5570` |
| `bin/hello-ui` | 1,526,240 | `843970a257dcaa9720bcaaafddf20fb1b10bc05870079abaa0dc6ed8afe9d30a` |
| `lib/libwgpu_native.so` | 9,330,952 | `be0d8270dd9d78e1039eeb413ee21be8a89776a752e56d6b0f57eefbbc2d749c` |
| `hello-ui` launcher | — | `2647d0912ef44610d270cadb12171def611a22d4e78a66406d74d4a85af16731` |

## Run without the Blood toolchain on PATH

```sh
env -i PATH=/usr/bin:/bin HOME=/tmp/hello-spike-home \
  XDG_RUNTIME_DIR="$XDG_RUNTIME_DIR" WAYLAND_DISPLAY="$WAYLAND_DISPLAY" \
  DISPLAY="$DISPLAY" timeout 5 \
  ./dist/spike-hello-ui/hello-ui-linux-x86_64/hello-ui
```

Result: `rc=124` (still running when `timeout` fired), stderr empty — the
window opened using only the bundle's libdir plus system libraries. `PATH`
holds no Blood install and no `~/.blood` directory. `ldd` with the launcher's
`LD_LIBRARY_PATH` resolves `libwgpu_native.so` from the bundle's `lib/`.

## Linkage and runtime floor

`readelf -d bin/hello-ui` `NEEDED`:

```
libm.so.6  libwayland-client.so.0  libxkbcommon.so.0  libxcb.so.1
libxcb-randr.so.0  libwgpu_native.so  libharfbuzz.so.0
libfontconfig.so.1  libfreetype.so.6  libc.so.6
```

- **glibc floor:** highest versioned symbol required is `GLIBC_2.38`
  (Ubuntu 24.04 ships glibc 2.39; Fedora 42 ships 2.41). This matches the
  production binary.
- **Bundled:** `libwgpu_native.so` (bundled).
- **System runtime packages** (Ubuntu 24.04 names; Fedora equivalents in
  parentheses):
  - `libwayland-client0` (`libwayland-client`), `libxkbcommon0`
    (`libxkbcommon`), `libxcb1` + `libxcb-randr0` (`libxcb`)
  - `libharfbuzz0b` (`harfbuzz`), `libfontconfig1` (`fontconfig`),
    `libfreetype6` (`freetype`)
  - `libgl1` (`mesa-libGL`), `libvulkan1` (`vulkan-loader`),
    `mesa-vulkan-drivers` (software/GPU Vulkan ICD — without an ICD the
    window fails to create)
  - a Wayland or X11 session

The production app additionally bundles `libsodium.so.23` and needs
`libsecret-1-0` / `libglib2.0-0t64` (`libsecret` / `glib2`) plus a Secret
Service provider for persistent storage; see `packaging/linux/README.md`.

## Conclusion

The spike proves a self-contained relocatable tar.gz layout with a launcher,
checksums and no toolchain dependency works for a Blood `ui` binary. This
layout is what `scripts/package-linux.sh` productionised for Cyzer Gen.

**Verdict:** PASS.
