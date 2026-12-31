# Cyzer Gen for Linux — baseline scope and deliberate desktop gaps

Baseline: **Cyzer Gen 1.4.0 (Android)** at `~/AndroidStudioProjects/Cyzer Gen`.
Target: native Linux desktop built in Blood with `pkg/ui` (GPU-rendered window, no web view).

This document freezes what v1 keeps, adapts and drops **before** the UI is written.
The parity matrix against Android lives in Phase 6; this is the decision record.

## Keep — behavior parity

| Android 1.4.0 feature | Linux v1 | Notes |
|---|---|---|
| Random password generator | **Keep** | Classes: lowercase, uppercase, digits, symbols. Guaranteed one character from each enabled class; pool is shuffled. |
| Character pools | **Keep** | Same byte-for-byte pools as `CharacterPools.kt` (88-char full pool, `SIMILAR = il1Lo0O`, URL-safe symbols `-._~`). |
| Exclude similar characters | **Keep** | Default on; removes `i l 1 L o 0 O` from both guarantee and pool. |
| Passphrase mode | **Keep** | 2,053-word EFF-style list ported verbatim (`WordList.kt`), 1–16 words, `-` separator, optional capitalization, entropy `words * log2(2053)`. |
| Live entropy preview and strength rating | **Keep** | `Weak < 40`, `Fair < 60`, `Strong < 80`, `VeryStrong >= 80` bits, same colors (danger / warning / accent / cyan). |
| Four presets | **Keep** | NIST Strong, Memorable, PIN Only, URL Safe — exact option fields from `GeneratorViewModel.applyPreset`. |
| Last character-class guard | **Keep** | Disabling the final enabled class is refused. |
| Recent history | **Keep (in-memory)** | Newest first, capped at 5, cleared on lock; `clearHistory` keeps the current password. |
| NIST guidelines tab | **Keep** | Same PT-BR/English copy. |
| Dark theme | **Keep** | `CyzerColors` palette, spacing, radii and type scale ported to `ui.Style` (`app/src/ui/theme.blood`). |
| PT-BR default + English | **Keep** | All 94 UI string keys (86 Android keys plus desktop additions) in both catalogs (`app/src/i18n.blood`). |
| PIN lock (numeric PIN, hashed at rest) | **Keep** | Same PIN rules, Argon2id (libsodium) hash, exponential lockout schedule (ported `LockoutPolicy`). |
| Encrypted local preferences + history | **Adapt** | Stored in a local app-data file encrypted with XChaCha20-Poly1305; key held in Secret Service via libsecret when available. |
| Clipboard copy with auto-clear | **Adapt** | Wayland/X11 clipboard via `ui`/host clipboard; auto-clear after the configured timeout when the app still owns the selection. |
| Settings (language, security, wipe) | **Keep** | Same settings surface minus Android-only rows. |

## Adapt — same intent, different Linux mechanism

| Android mechanism | Linux v1 replacement |
|---|---|
| Android Keystore / EncryptedSharedPreferences | libsodium Argon2id + XChaCha20-Poly1305 (via FFI) with key material in Secret Service (`libsecret`) or, when no keyring is present, a clearly surfaced degraded mode (see ADR in Phase 3). No Blood crypto/TLS in production. |
| Android clipboard + `ClipDescription.EXTRA_IS_SENSITIVE` | Host clipboard write/read with auto-clear timer; sensitive-content hint is best-effort (Wayland `wl_data_source` / X11 selection). |
| Fingerprint / biometric prompt | **Replaced by PIN** as the primary lock factor. There is no fingerprint requirement on desktop v1. |
| Android `BiometricPrompt` wording | Copy keeps the security wording where it still applies; biometric-specific rows are dropped from the Linux Settings screen. |
| Share sheet / QR export | **Replaced by** explicit "Copy" and "Copy all history" buttons — no OS share flow. |

## Drop — Android-only, not applicable to Linux v1

- **Fingerprint biometrics** (AndroidX BiometricPrompt, hardware-backed keystore).
- **Android Autofill service** (`AutofillService`, accessibility integration).
- **Android Quick Settings tile / app shortcuts**.
- **QR code sharing and Android share intents**.
- **Android secure-window (`FLAG_SECURE`)**: desktop compositors do not offer an equivalent flag; the app instead avoids screenshot APIs and never writes secrets to logs.
- **Play Store / APK packaging and Android lifecycle** (saved-state bundles, rotation).

## Non-goals for v1

- Synchronization, accounts, telemetry, update checks — the shipping app declares **no `.Net` capability** and contains no networking code.
- Password import/export files.
- System tray / background daemon.

## Explicit constraints

- Shipping package `caps` must not include `.Net`.
- No HTML/CSS/web view; all UI is Blood `ui` views and `ui.Style` values.
- PIN hashes and encryption use vetted native primitives (libsodium/OpenSSL) through FFI, never Blood `std.crypto` for production secrets.
- All data stays local under the user's XDG config/data directories.
