# Phase 0 report — native crypto and keyring via FFI (P0-04)

- **Date:** 2026-12-30
- **Host:** Fedora Linux 45, x86_64, kernel 7.3.11-300.fc45.x86_64.
- **Compiler:** `blood 0.0.27 (#b574eb11, store vintage #b6a0044a)`.
- **Raw log:** `spike/ffi-probe/run.log`.

## Crypto path — libsodium through a C shim

- **Library:** libsodium **1.0.18**, ABI soname `libsodium.so.23`, vendored at
  `app/vendor/libsodium/lib/libsodium.so.23` (Ubuntu 24.04 package build),
  SHA-256 `fe00408090ea084504d7cb0130af56a22554fe299034b864551b65a64ca8a7b5`.
  A regular-file `libsodium.so` copy sits beside it because Blood rejects
  symlinks inside packages. `app/package.blood` links `sodium` from
  `vendor/libsodium/lib`; the release bundle ships the same file as
  `lib/libsodium.so.23`.
- **Why 1.0.18 / `.so.23`:** the host's Fedora libsodium is `.so.26` and
  requires `GLIBC_ABI_GNU2_TLS`, which Ubuntu 24.04's glibc 2.39 does not
  provide. The `.so.23` build links against glibc 2.39 and loads on both
  Ubuntu 24.04 and Fedora 42+.
- **Shim:** `app/src/platform/sodium_shim.c` exposes only the symbols listed
  in `app/package.blood` (`cyzer_random_bytes`, `cyzer_sha256`,
  `cyzer_argon2id`, `cyzer_aead_seal`, `cyzer_aead_open`). Length checks are
  repeated in C. Blood wrappers map failures to `CryptoError { Init, Param,
  Auth }` and zero outputs.
- **Primitives proven:** `crypto_pwhash` (Argon2id13, ops 2, mem 64 MiB,
  32-byte tag), `crypto_aead_xchacha20poly1305_ietf_encrypt/decrypt`,
  `randombytes_buf`, `crypto_hash_sha256`, `sodium_memzero`.

### Evidence

`spike/ffi-probe/run.log`:

- `blood-ns test -k crypto_ffi -k keyring` →
  `ok listed=0 picked=16 executed=16 passed=16 failed=0 skipped=0 refused=0`
  (known-answer vectors for Argon2id, XChaCha20-Poly1305, SHA-256; tamper
  failures; keyring fake + pin vault + store round-trips).
- `readelf -d` confirms `SONAME libsodium.so.23`.
- `nm -D` confirms the six libsodium symbols the shim calls are exported.
- Built app binary shows `NEEDED libsodium.so.23` and links clean at
  `-Wall -Wextra`.

Direct KDF benchmark against the vendored `.so.23` (Python ctypes,
Argon2id ops=2, mem=64 MiB, 32-byte out, 10 runs):

```
argon2id_ms 77.8 77.9 79.3 79.6 81.0 84.8 92.8 82.0 85.7 87.3
median 81.5 ms, min 77.8 ms, max 92.8 ms
```

## Keyring path — libsecret / Secret Service

- **Library:** `libsecret-1` + `glib-2.0`, linked by the `libsecret_shim.c`
  shim through `pkg-config`-free ABI declarations (no dev headers needed at
  build time; runtime packages `libsecret-1-0` / `libglib2.0-0t64` on Ubuntu,
  `libsecret` / `glib2` on Fedora).
- **Schema:** `org.cyzer.gen`, attribute `key = "store-key-v1"`, default
  collection, label `Cyzer Gen — local storage key`. The stored secret is the
  32-byte store key as 64 hex characters. The key never touches the disk store.
- **API:** `app/src/platform/keyring.blood` — `Keyring` service with `lookup`,
  `store`, `delete`; wrappers `get_or_create`, `forget_key`; `Keyring.Live`
  over the FFI symbols and deterministic `Keyring.Fake` for tests.
- **Failure behaviour:** status `-1` (service unavailable/locked) or `1`
  (missing) maps to `KeyringError.Unavailable` / `.NotFound`; the shell then
  runs in **volatile mode** (no persisted PIN/preferences/history, in-memory
  session only, `StorageUnavailable` notice). The app never falls back to a
  key stored on disk and never crashes when the keyring is absent.

### Evidence and limitation

- Unit tests with the deterministic fake: 16 FFI/keyring tests pass (above);
  `secure_store_tests` cover encrypt/decrypt, tamper rejection, corrupt-file
  quarantine and missing-key behaviour; keyring tests cover lookup/store/delete
  and unavailable-service mapping.
- Host session probe (`run.log`): against the live session bus with
  `oo7-daemon` owning `org.freedesktop.secrets`:
  - `secret-tool store --label='cyzer-ffi-probe' cyzer-probe test` → **ok**
  - `secret-tool lookup cyzer-probe test` → **unavailable/other** (did not
    return `test` in this shell/portal context)
  - `secret-tool clear cyzer-probe test` → **ok**
- Because the live `lookup` was inconclusive in this environment, a complete
  **live** keyring save → app restart → keyring load walkthrough is **not**
  claimed. The FFI symbols are linked into the app binary, the store logic is
  unit-tested against the same service interface, and clean-container runs
  exercised the volatile-mode path (no Secret Service in `--network=none`
  containers).

## No Blood crypto

`app/src` contains no `std.crypto` production calls; the only hashes/AEAD/KDF
go through `app/platform/crypto_ffi` → libsodium. `scripts/check-no-network.sh`
also rejects Blood network usage. See `docs/SECURITY.md` for the full
dependency record.

**Verdict:** PASS for native libsodium crypto via FFI (KATs + benchmark +
clean startup). Keyring integration compiles, links and passes fake-backed
tests with the documented volatile fallback; live lookup remains unverified in
this host session and is recorded as a residual gap.
