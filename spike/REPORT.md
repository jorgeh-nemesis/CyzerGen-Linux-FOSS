# Phase 0 GO / NO-GO feasibility report

- **Date:** 2026-12-30
- **Project:** Cyzer Gen for Linux (Blood 0.0.27 native `pkg/ui` port)
- **Host used for spikes:** Fedora Linux 45, x86_64, GNOME Wayland (`wayland-0`)
  + Xwayland (`:0`), Intel Core i5-8350U, kernel 7.3.11-300.fc45.x86_64.

## Summary table

| Task | Verdict | Evidence |
|---|---|---|
| P0-01 — Install and pin Blood toolchain | **PASS** | `toolchain/VERSION`, `toolchain/README.md`: Blood `0.0.27 (#b574eb11, store vintage #b6a0044a)`, Clang 23.1.8, wgpu-native v29.0.1.1. Workspace pins `0.0.27`. |
| P0-02 — Minimal native `ui` window on Linux | **PASS** | `spike/hello-ui/run.log`: `blood-ns check` ok, `blood-ns test` `1 passed`, `blood-ns run` opened the window and stayed alive 10 s (`rc=124`). |
| P0-03 — PT-BR input, dead keys, clipboard on Wayland + X11 | **PASS** | `spike/reports/input-clipboard.md` + `spike/hello-ui/shots/*.png`: accented text, ABNT2 dead-key composition (`á é í ó ú ç ã õ â ê ô À Ç Ã Õ`) and copy/paste worked on both sessions. Selection not separately screenshotted; Wayland IME and AT-SPI are upstream gaps. |
| P0-04 — Native crypto and keyring via FFI | **PASS with noted limitation** | `spike/reports/storage-keyring.md`, `spike/ffi-probe/run.log`: libsodium 1.0.18 / `.so.23` linked via C shim; 16 FFI/keyring tests pass; KATs for Argon2id, XChaCha20-Poly1305, SHA-256; Argon2id PIN KDF median 81.5 ms. Host `secret-tool store`/`clear` ok, `lookup` inconclusive — live keyring round-trip not claimed; volatile fallback documented and clean-container runs exercised it. |
| P0-05 — Linux desktop integration gaps and workarounds | **PASS** | `spike/reports/desktop-integration.md`: `ui.desktop` returns `Unsupported` on Linux for dialogs/notifications/credentials/etc.; Cyzer Gen needs none of them, uses in-app feedback + own libsecret shim. |
| P0-06 — Relocatable bundle for the hello window | **PASS** | `spike/hello-ui/package-linux.sh`, `spike/reports/packaging.md`: tar.gz `8016f779…`, ran with no Blood on `PATH` (`rc=124`), glibc floor `GLIBC_2.38`. |
| P0-07 — GO / NO-GO feasibility report | **PASS (this file)** | Decision below. |

## Key findings

1. **Blood 0.0.27 + `pkg/ui` can host a native GPU desktop app on Linux.**
   Wayland and X11 both work; `blood build app.main` produces a standalone
   binary. The only build quirk is that package entry builds target
   `app.main` from the workspace root (or `blood build` inside `app/`).
2. **PT-BR is clean.** Accents, ABNT2 dead keys and clipboard round-trip work
   under both sessions. Wayland lacks IME and AT-SPI upstream; neither blocks
   Cyzer Gen.
3. **Production crypto and key storage are feasible without Blood crypto.**
   A narrow C shim over libsodium 1.0.18 (vendored `.so.23`, bundled in the
   release) covers Argon2id, XChaCha20-Poly1305, SHA-256 and random bytes. A
   second shim over libsecret reaches Secret Service; absence degrades to
   volatile mode instead of failing.
4. **Packaging is solid as a tar.gz.** Bundling `libwgpu_native.so` and
   `libsodium.so.23` with a launcher and `SHA256SUMS` runs on clean Ubuntu
   24.04 and Fedora 42 containers without the toolchain. AppImage is optional
   and not required.
5. **Known upstream limits** (logged in `docs/BLOOD-UPSTREAM.md`): no Linux
   IME, AT-SPI compiled off, horizontal scroll dropped, `ui.desktop` Linux
   stub, and no `libsodium` dev package assumption on Ubuntu 24.04 (solved by
   vendoring).

## Decision

**GO** — proceed with the native Blood + `pkg/ui` Linux port. Neither fallback
(Blood core as a `staticlib` behind a non-Blood shell, or pausing desktop
until Blood matures) is needed.

Residual items carried forward, not blockers:

- Live keyring lookup walkthrough in a real desktop session (unit-tested with
  fake + FFI linked + volatile fallback proven in containers).
- Manual PT-BR visual QA of the final app (P4-09, skipped in this pass per
  owner request to avoid screenshots/manual GUI).
- AppImage was evaluated in Phase 5 and rejected in favour of the tar.gz
  bundle (`docs/adr/0002-linux-packaging.md`).
