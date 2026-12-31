# ADR 0001 — Storage, crypto, keyring and clipboard

- **Status:** accepted (Phase 3)
- **Applies to:** Cyzer Gen for Linux v0.1.0-lab.1
- **Replaces on Linux:** Android Keystore + `EncryptedSharedPreferences` (AES-256-GCM / AES-256-SIV), BCrypt PIN hash, `ClipboardManager` sensitive flag.

## Context

Android Cyzer Gen 1.4.0 relies on the Android Keystore via `MasterKey` and
`EncryptedSharedPreferences`, hashes the PIN with BCrypt (cost 12), stores the
lockout counters beside it, and clears the clipboard 45 s after a copy. The
Linux port has no Keystore and must not use Blood's standard-library crypto for
production secrets. Secrets (PIN verifier, settings that reveal usage, recent
passwords) must never be written in plaintext to disk.

## Threat model

In scope:

- **Offline disk access** — another process/user or a stolen disk can read the
  config/data files. Files are AEAD-encrypted; the key lives in the desktop
  keyring, not next to the ciphertext.
- **Other local users / processes in the same session** — can read world-readable
  files and the clipboard. Files are created with mode `0600` in the user's
  config dir; clipboard content is cleared after 45 s and on lock/exit when
  still owned by the app.
- **Shoulder surfing** — the generator shows secrets only on demand (the result
  card masks until revealed where applicable), lock hides the current secret
  and recent list, and lock clears them from memory state.
- **PIN brute force across restarts** — Argon2id verifier plus persisted
  exponential lockout (5th failure = 30 s, doubling to 30 min, monotonic within
  a boot, wall clock across reboots, rolled-back clocks cannot extend beyond
  the 30 min cap).

Out of scope:

- A compromised user session with an unlocked keyring (the key can be read by
  the user's own processes; no desktop app can prevent this).
- Kernel/firmware compromise, memory scraping of a live process, cold-boot
  attacks, hardware keyloggers.
- Physical coercion of the user.
- Network attackers: the shipping app declares no `.Net` capability and has no
  network code (enforced by `scripts/check-no-network.sh`).

## Decision — crypto library

**Use libsodium through a narrow C shim (`app/src/platform/sodium_shim.c`),
not OpenSSL and not Blood `std.crypto`.**

- libsodium provides the exact primitives needed with stable ABI and simple
  one-shot APIs: `crypto_pwhash` (Argon2id13), `crypto_aead_xchacha20poly1305_ietf_*`,
  `randombytes_buf`, `crypto_hash_sha256`, `sodium_memzero`.
- OpenSSL 3.0/3.x in the baseline image does not uniformly expose Argon2id and
  XChaCha20-Poly1305, and its provider/thread setup is much larger for four
  operations. Blood `std.crypto` is intentionally excluded from production
  secrets by project policy.
- The shim exports only `cyzer_*` symbols listed in `app/package.blood`'s `ffi.symbols`
  and declares its own prototypes, so the build needs a libsodium shared
  library but not development headers.
- **Linked/bundled copy:** `app/vendor/libsodium/lib/libsodium.so.23` (and a
  regular-file `libsodium.so` copy — Blood rejects symlinks in packages) is
  Ubuntu 24.04's libsodium 1.0.18, ABI soname `libsodium.so.23`, SHA-256
  `fe00408090ea084504d7cb0130af56a22554fe299034b864551b65a64ca8a7b5`.
  `app/package.blood` adds `lib_dirs: ["vendor/libsodium/lib"]`; the package
  script copies the same file to `lib/libsodium.so.23` in the bundle. The
  vendored binary is built against glibc 2.39, so it loads on Ubuntu 24.04 and
  on Fedora 42+ (the host's newer `libsodium.so.26` needs `GLIBC_ABI_GNU2_TLS`,
  which Ubuntu 24.04 does not provide). The bundle launcher prepends `lib/` to
  `LD_LIBRARY_PATH`, so the bundled copy wins on both distros.
- All C-ABI length checks are repeated in C; Blood wrappers validate lengths
  and map status codes to `CryptoError { Init, Param, Auth }`. Failures are
  closed: uninitialized libsodium, bad lengths, and failed authentication all
  return errors with zeroed output.

### Known-answer tests

`app/src/platform/crypto_ffi_tests.blood` pins:

- Argon2id13 output for `"password"` / salt `00..0f` / ops 2 / mem 16 MiB /
  32-byte tag;
- a second Argon2id vector with different password, salt, cost and 32-byte tag;
- XChaCha20-Poly1305 output for key `00..1f`, nonce `00..17`, AAD `"ad-v1"`,
  plaintext `"hello cyzer"`;
- SHA-256 of empty input and `"abc"` (NIST vectors);
- tampered ciphertext/tag/nonce/key/AAD all fail with `Auth`; truncated
  ciphertext fails with `Param`.

## Decision — PIN verifier

- PIN rules: 4–6 ASCII digits (`pin_vault.check_pin`); full-width or other
  characters are rejected.
- KDF: **Argon2id13**, `opslimit = 2`, `memlimit = 64 MiB` (67 108 864 bytes),
  16-byte random salt from `randombytes_buf`, 32-byte tag.
  These are interactive-desktop settings: roughly tens of milliseconds on
  modern x86_64 while making offline guessing expensive.
- Record format (text, versioned):
  `v1:<opslimit>:<memlimit>:<out_len>:<salt_hex>:<tag_hex>`.
- Verification parses the stored parameters and derives with them, so older
  records keep working after parameter changes; `needs_rehash` reports when the
  stored parameters differ from current defaults and `refresh_if_needed`
  re-hashes after a successful verification.
- Comparison uses constant-time XOR accumulation (`constant_time_eq`), never
  string equality.
- Malformed, truncated, wrong-version or non-hex records return `Malformed` and
  never verify.
- The verifier record contains no plaintext PIN. It is stored inside the
  encrypted store (below).

## Decision — sealed store format and key storage

### Keyring (Secret Service via libsecret)

- Preferred key source: **freedesktop Secret Service** through `libsecret`
  (`secret_password_lookup_sync` / `secret_password_store_sync`).
- Schema: name `org.cyzer.gen`, attribute `key = "store-key-v1"`; collection
  `default`; label `Cyzer Gen — local storage key`.
- Value: 32 random bytes (hex-encoded text in the secret), generated with
  libsodium `randombytes_buf` on first run.
- The key is held only in process memory for the session; it is never written
  to config/data files.
- **Fallback when the keyring is unavailable, locked, or the D-Bus service is
  absent:** the app does **not** fall back to a key stored on disk. It runs in
  *volatile mode*: no PIN verifier, lockout state, preferences or history is
  persisted; a `StorageUnavailable` notice is shown and the app remains usable
  for the current session. This is preferred over storing a key beside the
  ciphertext (which would defeat the encryption) or silently writing plaintext.
  The keyring abstraction (`app/src/platform/keyring.blood`) exposes
  `lookup`, `store`, and `delete` through the `Keyring` service, with
  `get_or_create` and `forget_key` wrappers and deterministic fakes for tests.
  `libsecret_shim.c` implements the same schema/attribute pair against the
  default collection.

### Encrypted file

- Location: `$XDG_CONFIG_HOME/cyzer-gen/store.bin` (default
  `~/.config/cyzer-gen/store.bin`), directory mode `0700`, file mode `0600`,
  written atomically (temp file + fsync + rename).
- Algorithm: **XChaCha20-Poly1305** (`crypto_aead_xchacha20poly1305_ietf`),
  32-byte key, 24-byte random nonce per write, 16-byte tag. XChaCha's long
  nonce makes random-nonce collisions negligible.
- AAD / version binding: ASCII `cyzer-gen-store:v1` (also used as format
  binding so a blob cannot be replayed into another context).
- Binary layout (little-endian integers): `magic[8] = "CZYZST\0\1"` (version 1
  in the last byte), `nonce[24]`, `ciphertext || tag[16]`. The version byte is
  also checked after decryption; unknown versions are rejected.
- Plaintext: UTF-8 JSON document, schema version 1:
  `{"version":1,"language":"pt-BR","options":{...},"pin":null|"<pin record>",
  "lockout_failed_attempts":0,"lockout_wall_deadline_ms":0,
  "lockout_elapsed_deadline_ms":0,"lockout_boot_count":0,
  "auto_clear_seconds":45,"history":["...", ...]}`. History is capped at 5
  entries; older files missing `auto_clear_seconds` decode with the default 45.
- Failure handling:
  - file missing -> fresh empty document (normal first run);
  - wrong magic/version or trailing/short bytes -> treat as corrupt, do not
    crash; quarantine (rename to `.corrupt`) and start fresh, showing a
    non-blocking notice;
  - authentication failure (tampering, truncated ciphertext, wrong key) ->
    same quarantine path, never partially decrypt;
  - any write failure -> keep session state, surface `StorageUnavailable`,
    never write plaintext.
- Versioning: unknown plaintext `version` is a corruption/unsupported state;
  future migrations add new version numbers rather than reinterpreting old
  blobs.

### What is persisted vs session-only

- Persisted (only when keyring is available): language, generator options,
  PIN verifier record, lockout counters/deadlines, encrypted recent history.
- Session-only: current generated password (never written), clipboard
  contents, transient notices, the keyring key in RAM.
- Lock/logout wipes the current secret and the in-memory recent list; unlock
  reloads the persisted history after PIN verification. `clearHistory` keeps
  the currently shown password, matching Android. History persists newest
  first, capped at 5; if the keyring is unavailable history is session-only.
- PIN disable deletes the PIN record and lockout state, then rewrites the store.

## Decision — clipboard

- Copy writes the secret via the native clipboard (`ui.Window.clipboard_write`).
- Auto-clear delay: **45 000 ms** (same as Android `AUTO_CLEAR_DELAY_MS`),
  driven by an injected clock through `app/src/platform/clipboard.blood`.
- Only a SHA-256 digest of the copied secret and the deadline are retained; the
  service never stores the plaintext secret for the timer. (The digest is
  computed with libsodium's `crypto_hash_sha256`, not Blood crypto.)
- Clear rule (identical to Android `SecureClipboard.shouldClear`):
  - clipboard unreadable -> clear it;
  - readable and equal to our secret (digest match) -> clear it;
  - readable and holding something else or empty -> leave it alone.
- A new copy cancels/replaces the previous timer. Lock/logout calls
  `clear_now`. Clear-on-exit is best-effort; on Wayland/X11 the selection is
  also dropped when the process exits if we still own it.
- Wayland/X11 limitations: background clipboard reads may be restricted or
  return `Empty`/`Unreadable` when the app does not own the selection;
  `EXTRA_IS_SENSITIVE` has no portable equivalent, so the app does not claim
  it. These limitations are documented in the UI/help copy; the conservative
  policy never leaves a known secret uncleared.

## Consequences

- Two extra runtime dependencies: `libsodium.so.23` (bundled in `lib/`) and
  Secret Service (`libsecret` + a running keyring daemon). Missing keyring does
  not crash the app; it degrades to volatile mode.
- Tests use deterministic fakes for keyring, clock, clipboard and RNG; real
  libsodium known-answer and round-trip tests run in CI on every push.
- No plaintext secret at rest, no network capability, no Blood production
  crypto. Any future change to KDF parameters, AEAD algorithm, AAD or file
  layout requires a new version and a migration path.
