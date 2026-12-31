# Feature parity matrix — Linux v0.1.0-lab.1 vs Android Cyzer Gen 1.4.0

Baseline: Android Cyzer Gen 1.4.0 (Kotlin + Jetpack Compose) at
`~/AndroidStudioProjects/Cyzer Gen`. Linux target: native Blood 0.0.27 +
`pkg/ui`. See `docs/SCOPE.md` for the frozen scope decisions and
`docs/adr/0001-storage-and-crypto.md` for storage decisions.

Status legend: **Implemented** (parity), **Adapted** (same intent, different
Linux mechanism), **Dropped** (Android-only / not applicable).

## Domain and generator

| Android feature | Linux status | Implementation / tests | Notes |
|---|---|---|---|
| Character pools (lower/upper/digits/symbols, 88-char full, URL-safe `-._~`, similar `il1Lo0O`) | Implemented | `app/src/domain/character_pools.blood`, `character_pools_tests.blood` | Same byte-for-byte pools. |
| Random password generator with one guaranteed char per enabled class + shuffled pool | Implemented | `domain/password_generator.blood`, `password_generator_tests.blood`, `domain/verify_tests.blood` | Production randomness via `RandomSource.Os` → libsodium `randombytes_buf` (`platform/crypto_ffi.blood`), tests inject deterministic RNG. |
| Exclude similar characters (default on) | Implemented | `domain/character_pools.blood`, `domain/options.blood` | All seven chars filtered from pool and guarantee. |
| Passphrase mode with 2,053-word list, 1–16 words, `-` separator, optional capitalization | Implemented | `domain/word_list.blood`, `domain/word_list_tests.blood`, `domain/password_generator.blood` | List ported verbatim; entropy `words * log2(2053)`. |
| Entropy calculation and strength labels/colors (`Weak <40`, `Fair <60`, `Strong <80`, `VeryStrong >=80`) | Implemented | `domain/entropy.blood`, `entropy_tests.blood`, `ui/theme.blood` | Boundary vectors pinned. |
| Four presets (`NIST_STRONG`, `MEMORABLE`, `PIN_ONLY`, `URL_SAFE`) | Implemented | `domain/options.blood`, `options_tests.blood`, `domain/parity_tests.blood` | Field values match Android `GeneratorViewModel.applyPreset`. |
| Last enabled character class cannot be disabled | Implemented | `app/src/app.blood`, `app/src/app_tests.blood` | Guard returns unchanged options. |
| Option bounds (length/word count) | Implemented | `domain/options.blood`, `options_tests.blood` | Same clamping/validation. |
| Android-derived parity fixtures | Implemented | `fixtures/domain_vectors.json`, `domain/parity_tests.blood`, `tools/generate_fixtures.py` | Pool sizes, entropy, presets, strength boundaries, word list samples, lockout delays. |

## History and clipboard

| Android feature | Linux status | Implementation / tests | Notes |
|---|---|---|---|
| Recent history newest first, cap 5, clear-all keeps current result | Implemented | `platform/history.blood`, `history_tests.blood`, `app/src/app.blood`, `app_tests.blood`, `ui/history_screen.blood` | Same list policy. |
| Lock wipes current secret and history | Implemented | `app/src/app.blood` (`lock_session`), `app_tests.blood`, `ui/storage_controller_tests.blood` | `saved_history` restores after PIN unlock when store is available. |
| History persistence | Adapted | `platform/secure_store.blood`, `ui/storage_controller.blood`, `ui/storage_controller_tests.blood` | Android keeps history in-memory/EncryptedSharedPreferences; Linux persists encrypted history when keyring is available, session-only otherwise. |
| Copy password with auto-clear (45 s), replace timer on new copy, ownership check | Adapted | `platform/clipboard.blood`, `clipboard_tests.blood`, `ui/controller.blood` | Linux uses `ui.Window` text clipboard; no sensitive flag; background reads may be restricted; best-effort clear on Wayland/X11. |
| Clear on lock/logout | Implemented | `ui/shell.blood`, `ui/controller.blood` | Calls `clear_now`. |
| Copy all / share / QR | Adapted | `ui/history_screen.blood` | Explicit copy buttons; Android share sheet and QR export dropped. |

## Lock, PIN and security

| Android feature | Linux status | Implementation / tests | Notes |
|---|---|---|---|
| PIN rules 4–6 digits | Implemented | `platform/pin_vault.blood`, `pin_vault_tests.blood` | ASCII digits only. |
| PIN verifier hashed at rest | Adapted | `platform/pin_vault.blood`, `platform/sodium_shim.c` | Android BCrypt cost 12; Linux Argon2id13 (ops 2, 64 MiB, 16-byte salt, 32-byte tag) via libsodium. Constant-time compare; versioned record; `needs_rehash`. |
| Exponential lockout (5th failure 30 s, double to 30 min) persisted across restarts | Implemented | `platform/lockout.blood`, `lockout_tests.blood`, `lockout_verify_tests.blood` | Same policy; monotonic clock within boot, wall clock across reboot, rollback capped at 30 min. Persisted in encrypted store. |
| Lock screen with PIN dots, countdown, denial feedback | Implemented | `ui/lock_screen.blood`, `ui/pin_controller.blood`, `ui/pin_tests.blood` | Incremental PIN pad and wizard. |
| PIN setup / change / disable wizards requiring current PIN | Implemented | `ui/pin_wizard.blood`, `ui/pin_controller.blood`, `ui/shell.blood`, `ui/pin_tests.blood` | Enforces verify-before-change/disable. |
| Encrypted preferences (language, options, PIN record, lockout, history) | Adapted | `platform/secure_store.blood`, `platform/keyring.blood`, `secure_store_tests.blood`, `keyring_tests.blood`, `ui/storage_controller.blood` | XChaCha20-Poly1305 AEAD file, key in Secret Service (libsecret), volatile fallback when no keyring. No plaintext at rest. |
| Fingerprint / biometric unlock | Dropped | `ui/settings_screen.blood` (row explains unavailable) | Replaced by PIN lock on Linux. |
| Android Keystore / EncryptedSharedPreferences / BCrypt | Adapted | ADR 0001 | libsodium + libsecret; no Blood crypto. |
| Secure window (`FLAG_SECURE`) | Dropped | `docs/SCOPE.md` | No portable Linux equivalent; app never calls screenshot APIs and does not log secrets. |

## UI and copy

| Android feature | Linux status | Implementation / tests | Notes |
|---|---|---|---|
| Tabs: Generator, NIST, History, Settings | Implemented | `ui/shell.blood`, `ui/shell_tests.blood`, `ui/ui_tests.blood` | Full navigation wired, no placeholders; tab labels compact to 12 pt and indicator math follows viewport width. Content column enables top scroll fade and wheel/trackpad scrolling. |
| Cyzer Gen desktop theme (colors, type scale, spacing, radii, strength colors, layered matte/frosted surfaces) | Implemented | `ui/theme.blood`, `ui/art.blood`, `ui/controls.blood`, `ui/*_screen.blood` | Ported to `ui.Style` values: obsidian canvas `#0B0E0D`, matte cards `#141917`, rail `#0E1211`, Paper text `#F1F4EF`, Signal `#00CF6A`, Lumen `#5BE38C`; matte rounded cards with frosted result hero and lock/PIN sheets (`ui.Glass.Surface` + `ui.GlassRim`), custom green switch/slider, flat tabs with accent indicator, app-icon header with equal-size `CYZER` + Signal `GEN` lockup. Linux approximates Android Haze backdrop blur with translucent fills, sheen/wash, rims, shadows and blooms because real per-quad backdrop blur is Mac-only in `pkg/ui`. |
| Android typography (Inter + JetBrains Mono) | Implemented | `app/assets/fonts/`, `ui/shell.blood`, `ui/theme.blood` | Eight bundled TTFs plus OFL licenses registered into face slots 16–23 via `CYZER_GEN_FONT_DIR`; Inter for body/buttons/tabs, JetBrains Mono for secret, counters, PIN keypad and two-tone lock/wizard wordmark. |
| Android launcher icon | Implemented | `packaging/linux/icons/org.cyzer.gen.svg` | Matches `app/src/main/ic_launcher-playstore.png`: dark rounded square, green password pill, three dark asterisks and pale cursor. |
| PT-BR default + English catalogs | Implemented | `i18n.blood`, `i18n_tests.blood` | All Android string keys exist in both catalogs; parity/empty tests. |
| Generator screen (mode toggle, length/word controls, class toggles, preset buttons) | Implemented | `ui/generator_screen.blood`, `generator_screen_tests.blood` | Controls disable per mode. |
| Result card (secret display, entropy, strength meter, Generate/Copy) | Implemented | `ui/result_card.blood`, `result_card_tests.blood` | Copy feedback via status notice. |
| NIST guidance tab | Implemented | `ui/nist_screen.blood`, `ui/screens_tests.blood` | Three existing items in both locales. |
| Settings (language, auto-clear, PIN, wipe, fingerprint-unavailable row) | Implemented / Adapted | `ui/settings_screen.blood`, `ui/screens_tests.blood` | Auto-clear now 10–120 s slider (Android fixed 45 s); Android-only rows removed. |
| In-app status/toast feedback | Implemented | `ui/shell.blood`, `app/src/app.blood` | Replaces OS notifications (not available in `ui.desktop` on Linux). |
| Headless UI tests | Implemented | `ui/ui_tests.blood`, `ui/*_tests.blood` | `ui.Window.headless` coverage for nav, presets, modes, generate/copy, language, PIN setup/unlock/lockout, disabled states. |
| Manual PT-BR visual QA (scaling, narrow window, screenshots) | **Partial** | `docs/qa/cyzer-gen-linux-desktop-*-ptbr.png`, `docs/qa/cyzer-gen-linux-generator-ptbr.png`, `docs/qa/cyzer-gen-linux-lock-frosted.png`, `docs/qa/cyzer-gen-linux-scroll-small.png`, `docs/qa/cyzer-gen-linux-scroll-tall.png`, `docs/qa/package-smoke.md` | Live X11 captures at 1000×700 show the PT-BR wide generator (empty, result, recent preview), NIST, history and settings with the app-icon header, equal-size `CYZER GEN`, matte cards and frosted result/overlays. Narrow captures at 560×860 and 429×531 show the top-tab layout and scroll indicator when content overflows; lock/wizard captures verify the frosted sheet/keypad. Full manual matrix (125%/fractional scaling, long-secret overflow, complete accessibility pass) not performed, so P4-09 remains unchecked. |
| Resizable desktop window | Implemented | `ui/shell.blood`, `ui/art.blood`, `ui/controls.blood`, `ui/generator_screen.blood`, `ui/settings_screen.blood`, `ui/shell_tests.blood`, `ui/generator_screen_tests.blood`, `ui/screens_tests.blood` | Default 1000×700, minimum 420×520; breakpoint at 900 px switches between narrow top tabs and wide rail + two-column generator. Backdrops, tabs, lock card, sliders and overflowing content reflow live; non-fullscreen tabs scroll with wheel/trackpad and show a pass-through accent scroll pill that hides when content fits. Headless tests cover default size, wide/narrow keys, rail navigation/language, two-column layout, recent-preview click and action priority; live X11 verified at 429×531, 560×860, 900×700 and 1000×700. |
| Complete app wiring / demo | Implemented in code; manual walkthrough not performed | `app/src/main.blood`, `ui/shell.blood`, `ui/storage_controller.blood`, `docs/qa/mvp-demo.md` | Real libsodium RNG, keyring, encrypted store, clipboard auto-clear, PIN/lockout wired and tested headlessly; manual GUI click-through not performed per owner instruction. |

## Android-only features dropped on Linux

| Android feature | Status | Reason |
|---|---|---|
| Fingerprint biometrics (`BiometricPrompt`, hardware keystore) | Dropped | No Linux desktop equivalent; PIN replaces it. |
| Android Autofill service | Dropped | Android accessibility/autofill framework only. |
| Quick Settings tile / app shortcuts | Dropped | Android launcher integration only. |
| Share sheet / QR code export | Dropped | Explicit copy buttons replace both. |
| `FLAG_SECURE` secure window | Dropped | No portable Wayland/X11 flag; app avoids screenshot APIs and secret logging. |
| Play Store / APK packaging and Android lifecycle | Dropped | Replaced by Linux tar.gz bundle and Fedora RPM. |
| Android Keystore / BCrypt / EncryptedSharedPreferences | Adapted | Replaced by libsodium + Secret Service per ADR 0001. |

## Linux packaging and operations

| Item | Status | Evidence |
|---|---|---|
| Relocatable tar.gz + launcher + bundled libs/fonts + `SHA256SUMS` | Implemented | `scripts/package-linux.sh`, `packaging/linux/README.md`, `docs/qa/package-smoke.md` |
| Fedora RPM (`cyzer-gen-0.1.0-lab.1.fc45.x86_64.rpm`) | Implemented | `scripts/package-rpm.sh`, `packaging/fedora/cyzer-gen.spec`, `packaging/linux/README.md`; installed and launched in clean Fedora 42 container (`docs/qa/package-smoke.md`) |
| Clean Ubuntu 24.04 / Fedora 42 launch smoke (Wayland + X11, no network) | Implemented | `docs/qa/package-smoke.md` |
| AppImage | Rejected (tar.gz kept) | `docs/adr/0002-linux-packaging.md` |
| Reproducible bundle / RPM | Implemented | Fixed `SOURCE_DATE_EPOCH`, sorted tar, `gzip -n`; final tarball SHA-256 `800e9a47…`, RPM SHA-256 `a2db7e56…` |
| Zero-network guard | Implemented | `scripts/check-no-network.sh` wired in `scripts/check.sh` and `.github/workflows/linux.yml` |
| Documentation / release notes / changelog | Implemented | `README.md`, `CHANGELOG.md`, `docs/releases/v0.1.0-lab.1.md`, `docs/SECURITY.md`, `docs/qa/perf.md`, `docs/BLOOD-UPSTREAM.md`, `docs/RELEASE-GATE.md` |
| x86_64 only | Delayed | `linux-arm64` deferred until x64 is stable (`PLAN.md` decisions). |
