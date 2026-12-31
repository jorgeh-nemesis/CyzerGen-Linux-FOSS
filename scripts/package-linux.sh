#!/usr/bin/env bash
# Build a relocatable Cyzer Gen (Lab) Linux bundle into dist/linux/.
#
# Output:
#   dist/linux/cyzer-gen-<VERSION>-linux-<ARCH>/
#     cyzer-gen                         launcher (sets LD_LIBRARY_PATH)
#     bin/cyzer-gen                     compiled Blood binary
#     lib/libwgpu_native.so             bundled wgpu runtime
#     share/cyzer-gen/fonts/*.ttf       bundled Inter + JetBrains Mono faces
#     share/cyzer-gen/brand/cyzer-gen-icon.rgba  Cyzer Gen app icon, 96x96 RGBA
#     share/applications/org.cyzer.gen.desktop
#     share/metainfo/org.cyzer.gen.metainfo.xml
#     share/icons/hicolor/scalable/apps/org.cyzer.gen.svg
#     SHA256SUMS                        per-file checksums inside the bundle
#   dist/linux/cyzer-gen-<VERSION>-linux-<ARCH>.tar.gz
#   dist/linux/cyzer-gen-<VERSION>-linux-<ARCH>.tar.gz.sha256
#
# Environment overrides:
#   BLOOD       compiler command (default: ./toolchain/bin/blood-ns if present, else blood)
#   VERSION     bundle version (default: 0.1.0-lab.1)
#   ARCH        target arch label (default: uname -m normalized to x86_64/arm64)
#   OUT_DIR     output directory (default: <repo>/dist/linux)
#   WGPU_LIB    path to libwgpu_native.so (default: search toolchain paths, then ldconfig)
#   SODIUM_LIB  path to a libsodium .so (default: vendored app/vendor/libsodium/lib/libsodium.so.23)
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT"

VERSION="${VERSION:-0.1.0-lab.1}"
RAW_ARCH="${ARCH:-$(uname -m)}"
case "$RAW_ARCH" in
    x86_64|amd64) BUNDLE_ARCH="x86_64" ;;
    aarch64|arm64) BUNDLE_ARCH="arm64" ;;
    *) echo "error: unsupported architecture '$RAW_ARCH'" >&2; exit 2 ;;
esac

OUT_DIR="${OUT_DIR:-$ROOT/dist/linux}"
BUNDLE_NAME="cyzer-gen-${VERSION}-linux-${BUNDLE_ARCH}"
STAGE="$OUT_DIR/$BUNDLE_NAME"
TARBALL="$OUT_DIR/$BUNDLE_NAME.tar.gz"

if [ -n "${BLOOD:-}" ]; then
    if ! command -v "$BLOOD" >/dev/null 2>&1 && [ ! -x "$BLOOD" ]; then
        echo "error: BLOOD='$BLOOD' is not executable" >&2
        exit 127
    fi
elif [ -x "$ROOT/toolchain/bin/blood-ns" ]; then
    BLOOD="$ROOT/toolchain/bin/blood-ns"
elif command -v blood >/dev/null 2>&1; then
    BLOOD="blood"
else
    echo "error: blood not found; install the pinned 0.0.27 toolchain (see README.md)" >&2
    exit 127
fi

find_wgpu() {
    if [ -n "${WGPU_LIB:-}" ]; then
        if [ ! -f "$WGPU_LIB" ]; then
            echo "error: WGPU_LIB='$WGPU_LIB' does not exist" >&2
            exit 1
        fi
        printf '%s\n' "$WGPU_LIB"
        return
    fi
    for candidate in \
        "$ROOT/toolchain/usr-local/lib/libwgpu_native.so" \
        "$ROOT/toolchain/opt/wgpu-29/lib/libwgpu_native.so"
    do
        if [ -f "$candidate" ]; then
            printf '%s\n' "$candidate"
            return
        fi
    done
    if command -v ldconfig >/dev/null 2>&1; then
        local found
        found="$(ldconfig -p 2>/dev/null | awk '/libwgpu_native\.so / { print $NF; exit }')"
        if [ -n "$found" ] && [ -f "$found" ]; then
            printf '%s\n' "$found"
            return
        fi
    fi
    echo "error: libwgpu_native.so not found; set WGPU_LIB=/path/to/libwgpu_native.so" >&2
    exit 1
}

find_sodium() {
    if [ -n "${SODIUM_LIB:-}" ]; then
        if [ ! -f "$SODIUM_LIB" ]; then
            echo "error: SODIUM_LIB='$SODIUM_LIB' does not exist" >&2
            exit 1
        fi
        printf '%s\n' "$SODIUM_LIB"
        return
    fi
    # The app links against the vendor copy of the libsodium 1.0.18 ABI
    # (soname libsodium.so.23), built for glibc 2.39 so the same archive runs
    # on Ubuntu 24.04 and Fedora. Bundle it next to the launcher.
    local candidate
    for candidate in \
        "$ROOT/app/vendor/libsodium/lib/libsodium.so.23" \
        /usr/lib/x86_64-linux-gnu/libsodium.so.23 \
        /lib/x86_64-linux-gnu/libsodium.so.23
    do
        if [ -f "$candidate" ]; then
            printf '%s\n' "$candidate"
            return
        fi
    done
    echo "error: libsodium.so.23 not found; set SODIUM_LIB=/path/to/libsodium.so.23" >&2
    exit 1
}

WGPU_LIB_PATH="$(find_wgpu)"
SODIUM_LIB_PATH="$(find_sodium)"

rm -rf "$STAGE" "$TARBALL" "$TARBALL.sha256"
mkdir -p "$STAGE/bin" "$STAGE/lib" "$STAGE/share/cyzer-gen/fonts" \
    "$STAGE/share/cyzer-gen/brand" \
    "$STAGE/share/applications" "$STAGE/share/metainfo" \
    "$STAGE/share/icons/hicolor/scalable/apps"

echo "== build app.main =="
"$BLOOD" build app.main -o "$STAGE/bin/cyzer-gen"

echo "== stage runtime =="
cp "$WGPU_LIB_PATH" "$STAGE/lib/libwgpu_native.so"
cp "$SODIUM_LIB_PATH" "$STAGE/lib/libsodium.so.23"
cp packaging/linux/org.cyzer.gen.desktop "$STAGE/share/applications/org.cyzer.gen.desktop"
cp packaging/linux/org.cyzer.gen.metainfo.xml "$STAGE/share/metainfo/org.cyzer.gen.metainfo.xml"
cp packaging/linux/icons/org.cyzer.gen.svg "$STAGE/share/icons/hicolor/scalable/apps/org.cyzer.gen.svg"
for font in app/assets/fonts/*.ttf; do
    if [ ! -f "$font" ] || [ -L "$font" ]; then
        echo "error: font asset '$font' must be a regular file" >&2
        exit 1
    fi
    cp "$font" "$STAGE/share/cyzer-gen/fonts/$(basename "$font")"
done
cp app/assets/fonts/OFL-*.txt "$STAGE/share/cyzer-gen/fonts/"

if [ ! -f app/assets/brand/cyzer-gen-icon.rgba ] || [ -L app/assets/brand/cyzer-gen-icon.rgba ]; then
    echo "error: brand asset 'app/assets/brand/cyzer-gen-icon.rgba' must be a regular file" >&2
    exit 1
fi
cp app/assets/brand/cyzer-gen-icon.rgba "$STAGE/share/cyzer-gen/brand/cyzer-gen-icon.rgba"

cat > "$STAGE/cyzer-gen" <<'LAUNCHER'
#!/bin/sh
# Relocatable launcher: locate the bundle next to this script, prepend its
# private library directory and point the app at the bundled fonts.
set -eu
DIR=$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)
LD_LIBRARY_PATH="$DIR/lib${LD_LIBRARY_PATH:+:$LD_LIBRARY_PATH}"
export LD_LIBRARY_PATH
CYZER_GEN_FONT_DIR="${CYZER_GEN_FONT_DIR:-$DIR/share/cyzer-gen/fonts}"
export CYZER_GEN_FONT_DIR
CYZER_GEN_BRAND_DIR="${CYZER_GEN_BRAND_DIR:-$DIR/share/cyzer-gen/brand}"
export CYZER_GEN_BRAND_DIR
exec "$DIR/bin/cyzer-gen" "$@"
LAUNCHER
chmod 0755 "$STAGE/cyzer-gen" "$STAGE/bin/cyzer-gen"

( cd "$STAGE" && find . -type f ! -name SHA256SUMS -print0 | sort -z | xargs -0 sha256sum > SHA256SUMS )

echo "== archive =="
EPOCH="${SOURCE_DATE_EPOCH:-1798588800}"
tar --sort=name \
    --mtime="@${EPOCH}" \
    --owner=0 --group=0 --numeric-owner \
    -C "$OUT_DIR" -cf - "$BUNDLE_NAME" | gzip -n > "$TARBALL"
( cd "$OUT_DIR" && sha256sum "$(basename "$TARBALL")" > "$(basename "$TARBALL").sha256" )

echo "bundle:  $STAGE"
echo "archive: $TARBALL"
echo "sha256:  $(cut -d' ' -f1 "$TARBALL.sha256")"
