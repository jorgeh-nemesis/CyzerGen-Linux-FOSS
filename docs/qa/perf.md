# Performance baseline — Cyzer Gen for Linux v0.1.0-lab.1

Measured 2026-12-30 on the build machine and clean Ubuntu 24.04 container.
Numbers are baselines, not guarantees; the experimental Blood runtime has a
large fixed memory footprint (GPU host + wgpu-native).

## Hardware / environment

- **Host:** Fedora Linux 45 (Workstation Edition), x86_64, kernel
  `7.3.11-300.fc45.x86_64`, Intel Core i5-8350U @ 1.70 GHz, 8 logical CPUs,
  GNOME Wayland (`wayland-0`) + Xwayland (`:0`), software Vulkan (lavapipe)
  in containers and host session.
- **Build:** Blood `0.0.27 (#b574eb11)`, Clang 23.1.8, wgpu-native v29.0.1.1.
- **Clean VM/container:** Ubuntu 24.04.5 (`cyzer-smoke-ubuntu24`, Mesa
  `mesa-vulkan-drivers` 25.2.8, software Vulkan), `--network=none`.

## Artifact sizes

| Item | Size |
|---|---:|
| Release tarball `cyzer-gen-0.1.0-lab.1-linux-x86_64.tar.gz` | 5,696,825 bytes (~5.43 MiB) |
| Fedora RPM `cyzer-gen-0.1.0-lab.1.fc45.x86_64.rpm` | 4,057,971 bytes (~3.87 MiB) |
| App binary `bin/cyzer-gen` | 1,989,616 bytes (~1.90 MiB) |
| Bundled `libwgpu_native.so` | 9,330,952 bytes (~8.90 MiB) |
| Bundled `libsodium.so.23` | 355,040 bytes (~0.34 MiB) |
| Bundled fonts (8 TTFs + 2 OFL) | ~2.7 MiB |
| Extracted bundle (including fonts) | 14,412,120 bytes (~13.74 MiB) |

## Build and test timings (host)

| Operation | Wall time | Peak RSS |
|---|---:|---:|
| `blood build app.main` | 1.42 s | ~262.6 MB |
| Full `blood test` (150 tests; timing baseline recorded at 142) | ~3.4 s | ~211.5 MB |
| Single property test run | 5.71 s | ~361.8 MB |

## Runtime footprint and start-up

Measured by launching the release bundle, polling `/proc/<pid>/status` for
`VmRSS > 50 MB` as the "window initialised" threshold, then sampling again
after 3 s idle. RSS includes shared library pages charged to the process.

| Environment | RSS > 50 MB after | Idle RSS (~3 s) | Threads |
|---|---:|---:|---:|
| Host Fedora 45, Wayland (3 runs) | 61–69 ms | 91,840–91,972 kB (~90 MB) | 11 |
| Host Fedora 45, Wayland (earlier run) | — | 90.9–91.6 MB | — |
| Ubuntu 24.04 container, Wayland (3 runs) | 60–74 ms | 108,420–119,384 kB (~106–117 MB) | 7 |
| Ubuntu 24.04 container, X11 | — | 118,324 kB (~115.6 MB) | 7 |
| Fedora 42 container, Wayland | — | 88,392 kB (~86.3 MB) | 7 |

**Acceptance:** start-up under 250 ms to initialised window and idle RSS under
200 MB on this class of machine are accepted for a Lab build (GPU/software
Vulkan driven). Both met with margin. Host thread count (11) is higher than
the container (7) due to host Wayland/GL stack; not a leak indicator over the
3 s sample.

## Crypto / PIN latency

Argon2id13 PIN KDF benchmarked directly against the bundled
`app/vendor/libsodium/lib/libsodium.so.23` (ops=2, mem=64 MiB, 32-byte out,
10 sequential runs, Python ctypes):

```
77.8 77.9 79.3 79.6 81.0 84.8 92.8 82.0 85.7 87.3 ms
median 81.5 ms, min 77.8 ms, max 92.8 ms
```

- **PIN creation / unlock verification:** one Argon2id derivation plus a
  constant-time 32-byte compare → ~78–93 ms on this hardware. Counts as
  "lock/unlock latency"; unlocking also clears the lock overlay on the next
  frame (< 1 frame at 60 Hz beyond the KDF). Accepted threshold: < 250 ms.
- **Offline guessing cost:** 64 MiB memory-hard KDF per guess; combined with
  the persisted 30 s → 30 min lockout schedule.
- **Password generation latency:** generator work is a bounded loop over the
  requested length/word count (max 128 characters or 16 words) plus one
  `randombytes_buf` call; no measurable ms-level cost in the 150-test suite
  (entire suite is 3.37 s including compile/harness overhead). Not separately
  instrumented with a micro-benchmark — recorded as no concern, not a measured
  number.
- **Cold start on a clean VM:** not separately measured; the container start
  row above (60–74 ms to initialised window, ~86–117 MB RSS) is the clean
  environment proxy.

## Thresholds accepted for Lab

| Metric | Threshold | Result |
|---|---|---|
| Start to initialised window | < 250 ms | 60–74 ms |
| Idle RSS | < 200 MB | 86–117 MB |
| PIN unlock KDF | < 250 ms | median 81.5 ms |
| Binary size | < 5 MB | 1.84 MiB |
| Archive size | < 10 MB | 5.41 MiB |
| RPM size | < 10 MB | 3.85 MiB |

Thresholds rejected if exceeded; none were. Re-measure on real GPU hardware
and a fresh VM image before promoting beyond Lab.
