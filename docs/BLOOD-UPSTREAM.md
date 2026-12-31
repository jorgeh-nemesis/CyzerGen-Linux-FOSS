# Blood upstream issues and pinned toolchain record

- **Pinned compiler:** `blood 0.0.27 (#b574eb11, store vintage #b6a0044a)`,
  installed from the official installer into `~/.blood/toolchains/v0.0.27`.
- **Workspace pin:** `workspace.blood` declares the `0.0.27` toolchain
  requirement; `toolchain/VERSION` records the exact `--version` output.
- **Host build wrapper:** `toolchain/bin/blood-ns` runs Blood in a private
  mount namespace with the extracted Clang 23.1.8 / wgpu-native v29 / headers
  under `toolchain/` (host has no system Clang/devel packages in this sandbox).
- **Build entry quirk:** `blood build` at the workspace root fails for this
  workspace; use `blood build app.main -o <out>` from the root or run
  `blood build` inside `app/`. `scripts/package-linux.sh` and README document
  the working form.

## Issues / workarounds logged while building Cyzer Gen

| # | Area | Issue observed with Blood 0.0.27 | Workaround in this repo | Suggested upstream change |
|---|---|---|---|---|
| 1 | `pkg/ui` Linux desktop | `ui.desktop` returns `Unsupported` on Linux for file dialogs, notifications, credentials, dock badge, URL open, reveal-file, clipboard files/PNG (`desktop_stub.c`; `pkg/ui/README.md` line 246). | Cyzer Gen avoids all of them; own `libsecret` shim for key storage; in-app status line for feedback. | Implement xdg-desktop-portal / libsecret backends or document `Unsupported` per call in README table. |
| 2 | `pkg/ui` Wayland input | No `text-input-unstable-v3` IME support on Wayland (`pkg/ui/AGENTS.md` line 142). | PT-BR works through xkb dead keys; document no IME. | Add text-input protocol or state it as a known platform gap in `ui` docs. |
| 3 | `pkg/ui` Linux accessibility | AT-SPI compiled off (`UI_LINUX_A11Y_ENABLED 0`). | Accepted gap; no screen-reader claims. | Optional AT-SPI build flag / accessibility tree export. |
| 4 | `pkg/ui` input | Horizontal scroll events dropped on Wayland and X11. | UI uses vertical scroll only. | Forward axis events on Linux. |
| 5 | Build/package | Blood rejects symlinks inside packages, so a normal `libsodium.so -> libsodium.so.23` vendor link fails check/build. | Keep `libsodium.so` as a regular file copy beside `libsodium.so.23`. | Allow or clearly diagnose symlinked native libs in package dirs. |
| 6 | Build entry | Root `blood build` fails (needs member entry `app.main` or cwd `app/`). | Use `blood build app.main -o ...`; package script does this. | Accept `blood build` at workspace root when a default member/entry is unambiguous. |
| 7 | Packaging / libc | Toolchain links against host `libsodium.so.26` (Fedora) requiring `GLIBC_ABI_GNU2_TLS`, absent on Ubuntu 24.04 glibc 2.39. | Vendored Ubuntu 24.04 `libsodium.so.23` (libsodium 1.0.18) in `app/vendor/libsodium/lib`; bundle it and prepend `lib/` in launcher. | Provide a way to pin/override FFI library paths per target, or link statically when a static libsodium is present. |
| 8 | Containers | Clean Ubuntu 24.04 without `mesa-vulkan-drivers` fails window creation (no Vulkan ICD at `/usr/share/vulkan/icd.d`); stderr is the generic "no Wayland or X11 display" message from `shell_linux.c` even when a display socket exists. | Install `mesa-vulkan-drivers` in documented runtime deps and smoke image. | Improve error message to distinguish missing Vulkan ICD from missing display. |
| 9 | `pkg/ui` tests | Test verdict cache disabled for packages with native link inputs (`note: test verdict cache disabled for app: native link inputs could not be proved`), so every test run recompiles/link-checks. | Accepted; test runs remain ~3.4 s. | Allow cache keying on C source/lib inputs. |
| 10 | `stdlib` JSON defaults | `StoreDoc` field `auto_clear_seconds` needs `@derive(std.Json)` default handling for older files. | Default `= 45` on the struct field works; verified by `storage_controller_tests`. | No change required; recorded for future schema migrations. |

## Toolchain / adapter facts

- **UI host:** `pkg/ui` Linux Wayland (xdg-shell, optional layer-shell) with X11
  fallback; `wgpu-native` v29 Vulkan renderer.
- **FFI grants used:** `app/package.blood` grants `ui` and `ui.app` with
  `allow_ffi` and the `blood_ui_live_relayout_cb` callback; app-level FFI
  symbols are the `cyzer_*` shim functions only.
- **Capabilities:** `[.Random, .Fs, .Env, .Clock]`; test caps `[.Fs, .Env, .Clock]`.
- **Verification:** every workaround above is exercised by
  `BLOOD=./toolchain/bin/blood-ns scripts/check.sh` and the clean-container
  smoke tests in `docs/qa/package-smoke.md`.

## Upgrade checklist for the next Blood version

1. Read `blood guide` / `pkg/ui` changelog for Linux host and `ui.app` API
   changes; diff `pkg/ui/desktop` Linux status.
2. Re-check whether symlinked vendor libs are allowed and whether
   `blood build` at workspace root is accepted.
3. Re-run `scripts/check.sh`, rebuild the bundle, re-run clean Ubuntu/Fedora
   container smoke, and update this table if any issue is fixed.
