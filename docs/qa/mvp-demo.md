# Complete app wiring and demo record (P4-10)

- **Date:** 2026-12-30
- **Entry point:** `app/src/main.blood` → `app.ui.shell.run()`
- **Build:** `blood build app.main -o cyzer-gen` (or via
  `scripts/package-linux.sh`).

## What is wired in the shipping entry point

`main.blood` provides the four host layers around `app.ui.shell.run`:

1. `std.sys.Host` — OS randomness, clock, filesystem, environment.
2. `app.platform.crypto_ffi.Sodium` — libsodium through the C shim
   (`randombytes_buf`, SHA-256, Argon2id, XChaCha20-Poly1305).
3. `app.platform.keyring.Keyring.Live` — libsecret / Secret Service with the
   `org.cyzer.gen` / `store-key-v1` schema.
4. `ui.WindowHost` — the native Wayland/X11 GPU window host.

`app.ui.shell.run()` then:

- Opens the `ui.app.Runner` window (`Cyzer Gen`, default 1000×700, min size 420×520 via shell).
- On start: `keyring.get_or_create()` → 32-byte key; on success loads
  `$XDG_CONFIG_HOME/cyzer-gen/store.bin` via `storage_controller.load_state`
  and applies language, options, PIN verifier, lockout counters, auto-clear
  seconds and persisted history. Missing store starts fresh. Corrupt / bad-auth
  / unsupported-version files are quarantined to `.corrupt` with a
  `StorageUnavailable` notice. Without a keyring the app runs in volatile mode
  with the same notice.
- Routes every message through `handle`: generator actions call
  `controller.generate_current` (libsodium RNG), copy writes the native
  clipboard and arms the auto-clear manager, history/settings/PIN actions
  update `AppState` through the domain/UI controllers.
- Registers a 500 ms `clipboard_tick` timer that advances
  `ClipboardManager.tick`, clearing the clipboard when the deadline passes and
  the content still matches our SHA-256 digest.
- Persists state on every message that changes `doc_from_state(s)` (language,
  options, PIN record, lockout store, auto-clear seconds, history), rewriting
  the encrypted store atomically.
- Renders all four tabs and the lock overlay: Generator, NIST, History,
  Settings; PIN setup/change/disable wizard; lock screen with countdown;
  status/toast line.

The RNG used for password/passphrase generation is `RandomSource.Os`
(`provider` in `shell.run`), which reads from the same libsodium
`randombytes_buf` service; no seeded or test stream exists in the shipping
build.

## Evidence: automated end-to-end coverage

The full suite passes 150/150, including:

- **Domain parity:** pinned Android vectors, generator invariants via
  `pkg/verify` property tests (length, membership, required classes,
  passphrase word membership/format).
- **State/lock/history:** `app_tests` (lock wipes secret/history; option bounds;
  presets; last-class guard), `history_tests`, `storage_controller_tests`
  (persisted history survives lock/unlock; empty session history does not
  overwrite disk before unlock; auto-clear seconds persisted; PIN record and
  lockout round-trip; keyring-unavailable volatile mode).
- **Platform:** `crypto_ffi_tests` (Argon2id/XChaCha20-Poly1305/SHA-256 KATs,
  tamper failures), `pin_vault_tests` (create/verify, malformed records,
  parameter rehash), `lockout_tests` + `lockout_verify_tests` (exponential
  schedule, boot/reboot clocks, rollback cap, monotonicity), `clipboard_tests`
  (copy/paste fake, 45 s clear, ownership rule, reschedule, clear_now),
  `keyring_tests`, `secure_store_tests`.
- **Headless UI flows:** `ui/ui_tests` and per-screen tests (tab navigation,
  presets, mode switching, generate/copy state, language switch, PIN
  setup/unlock/lockout, disabled controls, wizard steps, and live viewport
  resize regressions for tabs/backdrop/lock card/sliders).
- **Zero-network:** `scripts/check-no-network.sh` passes on every gate run.

## Manual GUI walkthrough status

Per the owner's instruction for this pass ("no need to take screenshots, just
write code"), no manual GUI click-through or screenshot session was performed
in this final pass. The demo path — generate → copy → history → clear → enable
PIN → lock → unlock → change PIN → exit — is exercised through the headless UI
and storage/controller tests, and the packaged binary was launched in clean
Ubuntu 24.04 and Fedora 42 containers (stayed alive under Wayland and X11 with
no network, see `docs/qa/package-smoke.md`). A hands-on visual walkthrough
remains a manual QA item alongside P4-09.
