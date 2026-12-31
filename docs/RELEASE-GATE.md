# Release gate — Cyzer Gen for Linux `v0.1.0-lab.1`

- **Date:** 2026-12-31
- **Release type:** experimental Lab build (`0.1.0-lab.1`), x86_64
- **Owner approval status:** **approved** — owner approved creating the public
  source repository `https://github.com/jorgeh-nemesis/CyzerGen-Linux-FOSS` and
  publishing download artifacts via GitHub; tag and prerelease
  `v0.1.0-lab.1` were published with the portable tarball, Fedora RPM and
  `.sha256` assets on 2026-12-31.
- **Sign-off:** recorded by the owner, not automated (leave
  `Owner sign-off: ______` until approved).

## Artifact under review

| Field | Value |
|---|---|
| Archive | `dist/linux/cyzer-gen-0.1.0-lab.1-linux-x86_64.tar.gz` |
| Size | 5,696,825 bytes |
| SHA-256 | `800e9a47bdea37e32c7709696dd3fdb04fed6aeed8e34e06c5d6c2266a77ca9f` |
| Fedora RPM | `dist/fedora/cyzer-gen-0.1.0-lab.1.fc45.x86_64.rpm` |
| RPM size / SHA-256 | 4,057,971 bytes / `a2db7e56130e762666c5b91e5a5c4acdf4f82bd1330f835248173b68419fba26` |
| Binary | `bin/cyzer-gen`, 1,989,616 bytes, sha256 `8a2982383e16ce62dc4696f7fbd6ed13c88e3d9cf1f5c9559e81676189a6865c` |
| Bundled libs | `lib/libwgpu_native.so` (v29.0.1.1), `lib/libsodium.so.23` (1.0.18 ABI) |
| Bundled fonts / icon | Inter + JetBrains Mono (8 TTFs + 2 OFL) under `share/cyzer-gen/fonts`; runtime header icon `share/cyzer-gen/brand/cyzer-gen-icon.rgba` rendered from the official SVG icon |
| Format decision | tar.gz kept as primary, AppImage rejected, Fedora RPM added (`docs/adr/0002-linux-packaging.md`) |
| Toolchain | Blood `0.0.27 (#b574eb11, store vintage #b6a0044a)` |

## Gate checklist

### Build, test and progress

- [x] `BLOOD=./toolchain/bin/blood-ns scripts/check.sh` passes:
  zero-network guard ok, `blood check ok`, **150 passed, 0 failed**,
  `update-progress.py --check` current.
- [x] `scripts/check-no-network.sh` passes (no `.Net`, no network packages, no
  network API/source references, no network calls in C shims).
- [x] `PLAN.md` updated only via `python3 scripts/update-progress.py`;
  `--check` returns clean.
- [x] Release archive rebuilt from the final tree after all source/doc edits
  and its `.sha256` matches the recorded hash.

### Phase 0 feasibility (M1 evidence)

- [x] P0-01 toolchain pinned: `toolchain/VERSION`, `toolchain/README.md`.
- [x] P0-02 minimal `ui` window runs: `spike/hello-ui/run.log`.
- [x] P0-03 PT-BR input, dead keys, clipboard: `spike/reports/input-clipboard.md`
  + screenshots in `spike/hello-ui/shots/` (selection not separately
  screenshotted; Wayland IME/AT-SPI are upstream gaps).
- [x] P0-04 crypto/keyring via FFI: `spike/reports/storage-keyring.md`,
  `spike/ffi-probe/run.log`; live keyring lookup walkthrough not claimed.
- [x] P0-05 desktop integration gaps: `spike/reports/desktop-integration.md`.
- [x] P0-06 relocatable hello bundle: `spike/hello-ui/package-linux.sh`,
  `spike/reports/packaging.md` (ran with no Blood on `PATH`, rc=124).
- [x] P0-07 GO decision: `spike/REPORT.md`.

### Product completeness (M2 evidence)

- [x] Domain parity vs Android 1.4.0: 2,053-word list verbatim, pools, entropy
  thresholds, presets, parity fixtures; property/invariant tests.
- [x] All four tabs and flows implemented with no placeholder navigation:
  generator, NIST, history, settings, PIN wizard/lock/unlock, clipboard
  auto-clear.
- [x] Persistence wired into the live shell: keyring key, encrypted store
  load/save, PIN/lockout/options/language/auto-clear/history persistence,
  volatile fallback when keyring absent.
- [x] Parity matrix complete: `docs/PARITY.md`.
- [x] Complete-app wiring documented: `docs/qa/mvp-demo.md`,
  `app/src/main.blood`, `app/src/ui/shell.blood`.

### Packaging and clean-environment verification (M3 evidence)

- [x] Portable tar.gz with launcher, bundled `libwgpu_native.so`,
  `libsodium.so.23` and Inter/JetBrains Mono fonts, desktop entry, AppStream
  metadata, Android-matching icon, `SHA256SUMS`, archive `.sha256`.
- [x] Clean Ubuntu 24.04.5 container (2026-12-30 packaging build): tarball
  checksum verify and X11 launch stayed alive 6 s; binary also stayed alive
  under Wayland (no network, no keyring, documented packages only).
- [x] Clean Fedora 42 container (2026-12-30 packaging build): tarball checksum
  verify and X11 launch stayed alive 6 s; RPM installed with `rpm -ivh` and
  launched under X11 with a visible `Cyzer Gen` window, no network, no keyring.
  Final 2026-12-31 redesign rebuild verified checksums, layout, launcher env
  and X11 launch on the host; clean-container rerun on the final hashes pending.
- [x] Fedora RPM built by `scripts/package-rpm.sh` from
  `packaging/fedora/cyzer-gen.spec`; private sonames filtered from
  provides/requires; metadata validated (`appstreamcli` rc=0,
  `desktop-file-validate` rc=0 with a non-fatal category hint).
- [x] Desktop-native precision-instrument redesign: matte obsidian canvas
  `#0B0E0D`, matte cards `#141917`, rail `#0E1211`, Signal `#00CF6A` / Lumen
  `#5BE38C`, frosted result hero and lock/PIN sheets, app-icon header with
  equal-size `CYZER` + Signal `GEN` lockup, green controls, bundled fonts.
  Live 1000×700 PT-BR captures cover generator/result/recent/NIST/history/
  settings (`docs/qa/cyzer-gen-linux-desktop-*-ptbr.png`); narrow captures at
  560×860 and 429×531 cover scrolling; frosted lock/PIN capture in
  `docs/qa/cyzer-gen-linux-lock-frosted.png`.
- [x] Resizable window: default 1000×700, minimum 420×520, ≥900 px rail and
  two-column generator; 150 tests including responsive layout/resize
  regressions and live X11 resize verified at 429×531, 560×860, 900×700 and
  1000×700.
- [x] Runtime package list and glibc floor (`GLIBC_2.38`) documented in
  `packaging/linux/README.md` and `docs/qa/package-smoke.md`.
- [x] README, CHANGELOG, release notes, ADRs, security review, perf baseline,
  upstream log present.

### Security and documentation

- [x] `docs/SECURITY.md` review complete; no blocking security finding for a
  local-only Lab build.
- [x] No Blood `std.crypto` in production; libsodium via FFI only.
- [x] No plaintext secrets at rest when keyring is available; volatile fallback
  never writes a plaintext store or on-disk key.
- [x] No network capability declared or called; guard enforced in gate/CI.
- [x] Dependency versions and checksums recorded (`docs/SECURITY.md`).
- [x] `docs/adr/0001-storage-and-crypto.md`,
  `docs/adr/0002-linux-packaging.md`, `docs/SCOPE.md`,
  `docs/BLOOD-UPSTREAM.md`, `docs/qa/perf.md`,
  `docs/releases/v0.1.0-lab.1.md`.

## Known gaps (accepted for Lab, not blocking this gate unless owner says otherwise)

1. **P4-09 manual PT-BR visual QA only partially performed.** The PT-BR
   generator (empty/result/recent), NIST, history, settings, narrow resize and
   lock/wizard screens were rendered under X11 and captured live
   (`docs/qa/cyzer-gen-linux-desktop-*-ptbr.png`,
   `docs/qa/cyzer-gen-linux-generator-ptbr.png`,
   `docs/qa/cyzer-gen-linux-lock-frosted.png`,
   `docs/qa/cyzer-gen-linux-scroll-small.png`,
   `docs/qa/cyzer-gen-linux-scroll-tall.png`), confirming the app-icon header,
   equal-size `CYZER`/`GEN` lockup, palette, bundled fonts, matte/frosted
   surfaces, controls, tabs and wide/narrow layouts. Full scaling/125%/
   fractional, long-secret overflow and screen-reader matrices were not
   captured live; task remains unchecked in `PLAN.md`. Automated headless UI
   tests (including narrow/wide breakpoint, rail navigation, two-column
   generator, resize/scroll regressions) and Phase 0 spike input evidence stand
   in.
2. **P4-10 manual GUI walkthrough not performed.** Wiring and headless tests
   proven; interactive click-through in a container is not scripted. The RPM
   launches under X11 in clean Fedora 42; Wayland RPM smoke was not separately
   repeated (same binary/launcher as the tarball, which was Wayland-smoked on
   the final binary build in the Ubuntu 24.04 container). The RPM is unsigned and carries the Fedora 45
   build-host dist tag in its filename.
3. **Live keyring lookup round-trip on the build host was inconclusive.**
   `secret-tool store`/`clear` worked, `lookup` returned unavailable/other.
   Unit tests cover fake-backed keyring; clean containers ran volatile mode.
4. **Wayland clipboard auto-clear is best-effort** and no sensitive hint is
   set; documented in ADR 0001/release notes.
5. **No screen-reader support (AT-SPI off upstream) and no Wayland IME.**
6. **x86_64 only** for this release; arm64 deferred.
7. **Transient GnuTLS/GLib via system libsecret** is standard desktop plumbing;
   app declares/calls no network capability.
8. **Store directory mode** not explicitly 0700 (file is 0600); recorded in
   SECURITY.md residual risks.

## Verdict

**Published as an experimental `0.1.0-lab.1` Lab prerelease with owner
approval.** No blocking security finding. All automated gates green on the
final tree; the only unchecked plan task is the manual visual QA matrix
(P4-09), which has partial live screenshot evidence and remaining screens
covered by headless tests. Portable tarball and Fedora RPM are both built,
checksummed and attached to the GitHub prerelease; clean-container smoke was
run on the 2026-12-30 packaging build, with the final 2026-12-31 redesign
rebuild verified on the host for checksums, layout and launch (clean-container
rerun remains pending).

- Owner sign-off: ______________________  Date: ____________
