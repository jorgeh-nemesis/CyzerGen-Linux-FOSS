# Changelog

All notable changes to Cyzer Gen for Linux. Format loosely follows
[Keep a Changelog](https://keepachangelog.com/); versions use the `lab.N`
suffix while the Blood toolchain is pre-1.0.

## [0.1.0-lab.1] — 2026-12-31

First experimental Linux desktop build of Cyzer Gen (baseline: Android
Cyzer Gen 1.4.0), written in Blood 0.0.27 with `pkg/ui`.

### Added

- Native GPU-rendered `pkg/ui` window (Wayland + X11 fallback), PT-BR default
  and English UI, Cyzer Gen dark theme. Standard resizable window with 420×520
  minimum: ambient/lock canvases, adaptive tabs and indicator, lock card and
  form sliders reflow from the live viewport size.
- Visible accent scroll indicator for overflowing tabs on short viewports:
  a pass-through `scroll_layer` overlay with muted track and signal-green thumb
  plus `scroll_fade_top` on the content column. Content scrolls with native
  wheel/trackpad input; the indicator hides when the tab fits after resize.
- Password generator with lowercase/uppercase/digits/symbols, URL-safe symbols,
  exclude-similar (`il1Lo0O`), guaranteed one character per enabled class and
  guard against disabling the last class.
- Passphrase mode over the verbatim 2,053-word list (1–16 words, optional
  capitalization, `-` separator).
- Live entropy preview and strength rating (`Weak < 40`, `Fair < 60`,
  `Strong < 80`, `VeryStrong >= 80` bits) with matching colors.
- Four presets: NIST Strong, Memorable, PIN Only, URL Safe.
- Four tabs: Generator, NIST, History, Settings — all wired, no placeholder
  navigation.
- In-memory recent history (newest first, cap 5) with copy and clear-all
  confirmation; lock wipes session secrets, unlock restores persisted history.
- NIST guidance tab in both locales.
- Optional 4–6 digit PIN lock: setup/change/disable wizards, Argon2id13
  verifier (libsodium, 64 MiB / ops 2 / 16-byte salt / 32-byte tag),
  constant-time compare, versioned verifier record, persisted exponential
  lockout (5th failure = 30 s, doubling to 30 min, monotonic within boot,
  wall-clock across reboots).
- Encrypted local store: XChaCha20-Poly1305 over a versioned JSON document,
  magic+AAD version binding, atomic writes (`0600`), corrupt/tamper quarantine.
  Store key (32 bytes) kept in freedesktop Secret Service via libsecret;
  volatile fallback with `StorageUnavailable` notice when no keyring is
  available — no plaintext or on-disk key fallback.
- Clipboard copy with auto-clear (10–120 s setting, default 45 s), SHA-256
  ownership check, cancel/reschedule on new copy, clear on lock/exit.
- Zero-network guarantee: shipping package has no `.Net` capability; guard
  script enforces no network APIs/packages in manifests or sources.
- Android-derived parity fixtures (`fixtures/domain_vectors.json`) and 150
  native tests, including narrow/wide responsive layout, resize/scroll
  regressions and property tests via `pkg/verify`.
- Reproducible portable Linux tar.gz (`0.1.0-lab.1`) with launcher, bundled
  `libwgpu_native.so`, vendored `libsodium.so.23` and bundled Inter/JetBrains
  Mono fonts, desktop entry, AppStream metadata, SVG icon and `SHA256SUMS`.
- Fedora-native RPM (`scripts/package-rpm.sh` + `packaging/fedora/cyzer-gen.spec`)
  installing the binary under `/usr/libexec/cyzer-gen`, private libs under
  `/usr/lib64/cyzer-gen`, fonts under `/usr/share/cyzer-gen/fonts`, desktop
  entry, metainfo and icon; private sonames filtered from RPM provides/requires.
  Installed and launched under X11 in a clean Fedora 42 container.
- Desktop-native precision-instrument visual redesign: matte obsidian canvas
  (`#0B0E0D`), matte rounded cards (`#141917`), dark rail (`#0E1211`), Signal
  green (`#00CF6A`) and Lumen green (`#5BE38C`) accents, frosted result hero
  and lock/PIN sheets, custom green switch/slider, sentence-case field labels,
  and bundled Inter (4 weights) + JetBrains Mono (4 weights) fonts with OFL
  licenses.
- Header lockup now uses the official Cyzer Gen app icon as a 96×96 RGBA
  runtime asset (`share/cyzer-gen/brand/cyzer-gen-icon.rgba`, resolved via
  `CYZER_GEN_BRAND_DIR` with graceful fallback), followed by `CYZER` in Paper
  and `GEN` in Signal green at the same 16 pt bold tracked size.
- Responsive desktop layout: default window 1000×700 (minimum 420×520); at
  ≥900 px the shell uses a navigation rail and a two-column generator
  workbench with result/recent preview, wider NIST editorial cards and capped
  History/Settings columns; below 900 px it keeps the narrow top-tab layout.
- Live X11 resize verified at 429×531 (clamped minimum), 560×860, 900×700
  and 1000×700, including scrollbar captures at
  `docs/qa/cyzer-gen-linux-scroll-small.png` and `scroll-tall.png`.
- Live X11 PT-BR captures refreshed at 1000×700 for generator, result, recent,
  NIST, history and settings (`docs/qa/cyzer-gen-linux-desktop-*-ptbr.png`),
  plus narrow captures at 560×860/429×531 and the lock/PIN overlay; AppStream
  metadata validates cleanly (homepage + developer) and now points at
  `github.com/jorgeh-nemesis/CyzerGen-Linux-FOSS`.

### Fixed

- Startup SIGSEGV in `libsecret_shim.c` when libsecret 0.21 atomically updates
  the schema refcount: `SecretSchema` now carries the writable `ref_count`
  field and the schema object is stored in mutable storage.
- Documentation: storage/crypto ADR, packaging ADR, scope, parity matrix,
  security review, performance baseline, upstream issue log, Phase 0 spike
  reports, package smoke tests and release gate.

### Known limitations

- Experimental Blood toolchain (`0.0.27`); Linux x86_64 only for this build.
- No fingerprint/biometric unlock on Linux (replaced by PIN).
- No file import/export, OS notifications, tray, autofill, QR/share; v1 is
  local-only.
- Wayland clipboard auto-clear is best-effort; compositor may restrict
  background reads. No `EXTRA_IS_SENSITIVE` equivalent is claimed.
- Persistence requires a running Secret Service keyring; without it the app
  runs in session-only volatile mode.
- No screen-reader support (upstream `pkg/ui` AT-SPI disabled) and no Wayland
  IME protocol support.
- Manual visual QA is partial: the default PT-BR generator screen and the
  small/tall scrollbar views were captured live under X11; the full matrix
  (English, fractional scaling, long-secret overflow, full wheel/trackpad
  interaction under the host compositor) was not performed.
- Fedora RPM is unsigned and carries the Fedora 45 build-host dist tag in its
  filename (`.fc45`); it was installed and launched in clean Fedora 42, and
  should be rebuilt on the target Fedora release for a native dist tag.
- Live keyring lookup round-trip on the build host was inconclusive; unit
  tests use deterministic fakes and container runs exercised volatile mode.
