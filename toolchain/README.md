# Blood toolchain on this machine (Phase 0 record)

Host: Fedora Linux 45 (Workstation Edition), x86_64, GNOME Wayland session with Xwayland (`:0`).
The agent shell runs inside a Flatpak sandbox; commands that need a compiler, a display or
D-Bus are run on the host with `flatpak-spawn --host`.

## Pinned compiler

| Item | Value |
|---|---|
| Blood | `0.0.27 (#b574eb11, store vintage #b6a0044a)` — installed with `curl -fsSL https://blood-lang.org/install.sh \| sh` into `~/.blood/toolchains/v0.0.27`, symlinked from `~/.blood/bin/blood` |
| Clang | `clang version 23.1.8 (Fedora 23.1.8-2.fc45)` from the Fedora 45 `clang` + `llvm-libs 23.1.8` RPMs, extracted (no root) under `toolchain/` |
| wgpu-native | `v29.0.1.1` (git tag in `opt/wgpu-29/wgpu-native-meta/`) — `libwgpu_native.so` and `libwgpu_native.a` under `toolchain/usr-local/lib` |
| devel headers | Fedora 45 RPMs in `toolchain/rpms/` (dbus, fontconfig, freetype, harfbuzz, libX11, libxcb, libxkbcommon-x11, xorg-proto, wayland/xkbcommon/dbus/libxkbcommon from the sysroot set) |
| sysroot | `toolchain/sysroot/` — extracted Fedora 45 rootfs bits used only as header/library source |

`toolchain/VERSION` holds the `blood --version` output (evidence for P0-01).

## Why a namespace wrapper exists

The host has **no system Clang** and **no `-devel` packages** for Wayland/XCB/xkbcommon/dbus, and
we have no root. Blood's external-package policy (`allow_ffi` packages such as `pkg/ui`) checks
every header in Clang's depfile must resolve to either the package root or a standard system
header root (`/usr/include`, `/usr/local/include`, `/usr/local/lib/clang`, …).

`toolchain/bin/blood-ns` runs Blood inside a private `bwrap` mount namespace where:

| Namespace path | Comes from |
|---|---|
| `/usr/include` | `toolchain/merged/include` (host `/usr/include` + extracted devel headers) |
| `/usr/local` | `toolchain/usr-local` (`clang`/`clang-23`, `lib/clang/23/include`, `include/webgpu`, `lib/libwgpu_native.so`, devel `.so` symlinks for wayland-client / xkbcommon / dbus-1) |
| everything else | host, read-only bind of `/` |

`BLOOD_CC` is set to `/usr/local/bin/clang` inside the namespace (the shim in `bin/blood-cc` was
the first attempt and is kept for reference only; it cannot satisfy the depfile check because its
"system" paths do not exist on the host).

```sh
# build / check / test / run Spike from the host
cd ~/Cyzer/cyzer-gen-linux/spike/hello-ui
~/Cyzer/cyzer-gen-linux/toolchain/bin/blood-ns check
~/Cyzer/cyzer-gen-linux/toolchain/bin/blood-ns test
~/Cyzer/cyzer-gen-linux/toolchain/bin/blood-ns run hello_ui.main
```

Running the produced binary outside the namespace needs `libwgpu_native.so` reachable
(`LD_LIBRARY_PATH=toolchain/usr-local/lib` or the Phase 0 bundle in `spike/hello-ui/package-linux.sh`).

## Host notes

- `WAYLAND_DISPLAY=wayland-0`, `DISPLAY=:0`, `XDG_RUNTIME_DIR=/run/user/1000`, GNOME Shell + Xwayland.
- No screenshot CLI; Wayland screenshots were taken through the `org.freedesktop.portal.Screenshot`
  portal, X11 (Xwayland) screenshots through ImageMagick `import -window <id>`.
- `sudo` needs a password (not available to the agent).
