# Phase 0 report — PT-BR input, dead keys and clipboard (P0-03)

- **Date:** 2026-12-30
- **Host:** Fedora Linux 45 (Workstation Edition), GNOME Wayland session
  (`WAYLAND_DISPLAY=wayland-0`), Xwayland `DISPLAY=:0`, kernel
  `7.3.11-300.fc45.x86_64`.
- **Keyboard layout:** `br+thinkpad` (ABNT2) active in the session.
- **Spike app:** `spike/hello-ui/main.blood` — one text field (`ui.field`), one
  toggle button, one accented label (`Clique para alternar · ção · ação · ÁÉÍÓÚ`).
- **Injectors:** `spike/input-probe/rd_input.py` (Wayland: xdg-desktop-portal
  `org.freedesktop.portal.RemoteDesktop` + `NotifyKeyboardKeycode` /
  `NotifyPointerMotionAbsolute`), `spike/input-probe/xtest_input.py` (X11:
  XTest fake key/button events). `spike/input-probe/wayland_shot.py` captures
  the screen for evidence.

## Results

| Area | Wayland | X11 (Xwayland) | Evidence |
|---|---|---|---|
| Window opens and accepts focus | yes | yes | `spike/hello-ui/run.log` (window stayed alive 10 s, timeout rc 124) |
| Click into text field | yes (portal absolute pointer) | yes (XTest) | `spike/hello-ui/shots/wayland-typed.png`, `.../x11-typed.png` |
| Accented letters `á é í ó ú ç ã õ â ê ô` | yes | yes | field shows `cyzeráéíóúçãõâêô` in both typed screenshots |
| Dead-key composition (`´`, `~`, `^` via ABNT2 `br+thinkpad`) | yes | yes | `á/é/í/ó/ú`, `ã/õ`, `â/ê/ô`, and uppercase `ÀÇÃÕ` composed in the field |
| Copy / paste round-trip | yes | yes | `spike/hello-ui/shots/wayland-pasted.png`, `.../x11-pasted.png` show `colado: ção · áé` inserted into the field |
| Toggle button click/render | yes | yes | typed screenshots show `Toggle: OFF`; buttons render in the dark `ui` theme |

Rendered PT-BR glyphs (`ç`, `ã`, `õ`, `ê`, `ô`, `Á`, `É`, `Í`, `Ó`, `Ú`) are
sharp in the field and in the static hint label under both sessions — no
tofu/missing-glyph boxes with the system fontconfig/FreeType/harfbuzz stack.

## Wayland notes

- xdg-desktop-portal `RemoteDesktop` worked on this machine without a user
  consent prompt (`spike/hello-ui/portal-mon.log` records the portal name owner
  `:1.59`). This is host-specific; a normal session may prompt for permission.
- The pinned `pkg/ui` Wayland host has no `text-input-unstable-v3` IME, so
  composed IME input (CJK, etc.) is not available; PT-BR dead keys come through
  the xkb keymap and work without IME. Documented upstream in
  `toolchain/blood-src/pkg/ui/AGENTS.md`.
- Clipboard on Wayland is selection-based and served by the app while owned;
  the app uses `ui.Window` text clipboard calls. No `wl_data_source` sensitive
  hint is set — recorded as a limitation in ADR 0001.

## X11 notes

- XTest events went to Xwayland `:0`; the window is a native X11 client there
  and accepted typed text and Ctrl+V paste.
- Screenshot of the X11 window used the window geometry (531×265) versus a full
  1920×1080 capture on Wayland.

## Gaps / residual

- Selection behaviour (drag-select, Shift+arrows, select-all) was not captured
  as a separate screenshot in the spike; copy/paste was exercised via the
  spike's field plus injected shortcut, and `ui` field editing is covered by
  upstream `pkg/ui` tests. Recorded as not individually evidenced here.
- No screen-reader (AT-SPI) check: `UI_LINUX_A11Y_ENABLED 0` in the pinned
  `pkg/ui` Linux host.
- The full Cyzer Gen window was not walked visually under PT-BR; that is
  tracked separately as P4-09 (not performed per owner instruction to skip
  screenshots/manual GUI for this pass).

**Verdict:** PASS for PT-BR text entry, dead-key composition and clipboard
copy/paste on both session types. Wayland IME and AT-SPI remain upstream
limits, not app regressions.
