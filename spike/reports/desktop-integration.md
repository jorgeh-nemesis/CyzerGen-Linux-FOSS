# Phase 0 report — Linux desktop integration gaps and workarounds (P0-05)

- **Date:** 2026-12-30
- **Scope:** what the pinned `pkg/ui` + `pkg/ui/desktop` (Blood 0.0.27) offers
  on Linux, what the Linux host actually implements, and which gaps Cyzer Gen
  can avoid.

## What `pkg/ui` provides on Linux

Source: `toolchain/blood-src/pkg/ui/README.md`,
`toolchain/blood-src/pkg/ui/AGENTS.md`,
`toolchain/blood-src/pkg/ui/linux/AGENTS.md`, `toolchain/blood-src/pkg/ui/desktop/`.

| Surface | Linux status | Notes |
|---|---|---|
| Native GPU window (Wayland + X11 fallback) | **Implemented** | Wayland via `xdg-shell` (optional layer-shell), X11 fallback; `wgpu-native` v29 Vulkan renderer. Proven by spike and app launches. |
| Text input (keyboard) with xkb keymaps + dead keys | **Implemented** | PT-BR ABNT2 dead keys worked on both sessions (`spike/reports/input-clipboard.md`). |
| Wayland IME (`text-input-unstable-v3`) | **Not implemented** | No composed IME input; PT-BR does not need it. `pkg/ui/AGENTS.md` line 142. |
| Text clipboard write/read (`ui.Window` text calls) | **Implemented** | Spike proved copy/paste round-trip on Wayland and X11. |
| AT-SPI accessibility | **Compiled off** (`UI_LINUX_A11Y_ENABLED 0`) | No screen-reader tree on Linux. Not a v1 requirement; recorded gap. |
| Horizontal scroll events | Dropped on both Wayland and X11 | Screens use vertical scroll only. |
| `ui.desktop` file dialogs (`open_files`, `save_file`) | **`Unsupported` on Linux** | `desktop_stub.c` returns `.Unsupported`; Cyzer Gen does not need import/export files. |
| `ui.desktop` notifications (`notify`, dismissal, click polling) | **`Unsupported` on Linux** | In-app status line/toast replaces OS notifications. |
| `ui.desktop` credentials (`CredentialHost`) | Native Darwin Keychain only; Linux returns `Unsupported` | Cyzer Gen uses its own `libsecret` shim (`app/src/platform/libsecret_shim.c`) behind the `keyring.blood` service. |
| `ui.desktop` dock badge, URL open, reveal-file, clipboard files/PNG | **`Unsupported` on Linux** | Not used by Cyzer Gen. |
| Drag and drop | Window-level in `pkg/ui`, not used | No drag/drop feature. |

## Impact on Cyzer Gen and chosen workaround

| Potential need | Linux gap | Decision |
|---|---|---|
| Save/load passwords or settings to files | No portal/GTK file dialog in `ui.desktop` | **Not needed.** Settings and history live in the encrypted XDG store (ADR 0001); no import/export in v1 (`docs/SCOPE.md`). |
| "Copied to clipboard" feedback | No OS notifications | **In-app status line** (`Notice.Copied` / `Notice.ClipboardCleared`) + toast in the shell. |
| Secure key storage | `ui.desktop` credentials unavailable on Linux | **Own libsecret FFI shim** + volatile fallback when Secret Service is absent. Proven in P0-04. |
| Fingerprint unlock | No Linux desktop equivalent | **Replaced by PIN lock** (documented gap row in Settings). |
| Share / QR export | Android share sheet has no Linux counterpart | **Copy** and **Copy all history** buttons instead. |
| Screen-reader support | AT-SPI compiled off upstream | **Known limitation**, logged in `docs/BLOOD-UPSTREAM.md`; no native workaround in v1. |
| Wayland IME | No text-input protocol support upstream | Not required for PT-BR; logged upstream. |

## Conclusion

Cyzer Gen's surface deliberately avoids every `ui.desktop` feature that is
`Unsupported` on Linux: no file dialogs, no OS notifications, no dock badge,
no external URL opening, no file/PNG clipboard, no drag-and-drop. Native text
clipboard, xkb input and a GPU window are all present and were exercised in
the spike. The only must-have integration that `ui.desktop` cannot cover —
key storage — is supplied by a purpose-built `libsecret` shim. No portal/GTK
helper process is required.

**Verdict:** PASS — no blocking Linux desktop gap for Cyzer Gen v1.
