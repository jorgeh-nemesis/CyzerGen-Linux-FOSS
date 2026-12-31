#!/usr/bin/env bash
# Phase 0 spike: stage the hello `ui` window as a relocatable Linux bundle.
#
# Layout under dist/spike-hello-ui/hello-ui-linux-x86_64/:
#   hello-ui              launcher (sets LD_LIBRARY_PATH to lib/ and execs bin/)
#   bin/hello-ui          compiled spike binary (from spike/hello-ui/hello_ui)
#   lib/libwgpu_native.so wgpu-native v29 runtime required by pkg/ui
#   SHA256SUMS            per-file checksums
#
# No Blood toolchain and no system libwgpu are needed at run time; the target
# still needs the documented glibc/Vulkan/Wayland/X11 runtime packages.
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"
cd "$ROOT"

BIN_SRC="${BIN_SRC:-spike/hello-ui/hello_ui}"
WGPU_SRC="${WGPU_SRC:-toolchain/usr-local/lib/libwgpu_native.so}"
OUT_DIR="${OUT_DIR:-dist/spike-hello-ui}"
BUNDLE="hello-ui-linux-x86_64"
STAGE="$OUT_DIR/$BUNDLE"
TARBALL="$OUT_DIR/$BUNDLE.tar.gz"

if [ ! -f "$BIN_SRC" ]; then
    echo "error: spike binary '$BIN_SRC' missing; build with:" >&2
    echo "  blood build hello_ui.main -o hello_ui  (from spike/hello-ui)" >&2
    exit 1
fi
if [ ! -f "$WGPU_SRC" ]; then
    echo "error: '$WGPU_SRC' missing; set WGPU_SRC=/path/to/libwgpu_native.so" >&2
    exit 1
fi

rm -rf "$STAGE" "$TARBALL" "$TARBALL.sha256"
mkdir -p "$STAGE/bin" "$STAGE/lib"
cp "$BIN_SRC" "$STAGE/bin/hello-ui"
cp "$WGPU_SRC" "$STAGE/lib/libwgpu_native.so"

cat > "$STAGE/hello-ui" <<'LAUNCHER'
#!/bin/sh
set -eu
DIR=$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)
LD_LIBRARY_PATH="$DIR/lib${LD_LIBRARY_PATH:+:$LD_LIBRARY_PATH}"
export LD_LIBRARY_PATH
exec "$DIR/bin/hello-ui" "$@"
LAUNCHER
chmod 0755 "$STAGE/hello-ui" "$STAGE/bin/hello-ui"

( cd "$STAGE" && find . -type f ! -name SHA256SUMS -print0 | sort -z | xargs -0 sha256sum > SHA256SUMS )

EPOCH="${SOURCE_DATE_EPOCH:-1798588800}"
tar --sort=name --mtime="@${EPOCH}" --owner=0 --group=0 --numeric-owner \
    -C "$OUT_DIR" -cf - "$BUNDLE" | gzip -n > "$TARBALL"
( cd "$OUT_DIR" && sha256sum "$(basename "$TARBALL")" > "$(basename "$TARBALL").sha256" )

echo "bundle:  $STAGE"
echo "archive: $TARBALL"
echo "sha256:  $(cut -d' ' -f1 "$TARBALL.sha256")"
