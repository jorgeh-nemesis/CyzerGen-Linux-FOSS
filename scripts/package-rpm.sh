#!/usr/bin/env bash
# Build a Fedora-native RPM for Cyzer Gen (Lab) into dist/fedora/.
#
# The app binary, private runtime libraries and bundled fonts are first staged
# by scripts/package-linux.sh (or reused via BUNDLE_TARBALL), then packaged by
# rpmbuild from packaging/fedora/cyzer-gen.spec.
#
# Output:
#   dist/fedora/cyzer-gen-<VERSION>-<RELEASE>.<dist>.<arch>.rpm
#   dist/fedora/<rpm>.sha256
#
# Environment overrides:
#   BLOOD            compiler command passed to package-linux.sh
#   VERSION          bundle/release version (default: 0.1.0-lab.1)
#   ARCH             target arch label (x86_64/amd64 or aarch64/arm64)
#   BUNDLE_TARBALL   existing dist/linux bundle tarball to package
#   SKIP_BUNDLE      set to 1 to reuse an existing tarball
#   OUT_DIR          RPM output directory (default: <repo>/dist/fedora)
#   SOURCE_DATE_EPOCH fixed timestamp for reproducible RPM build metadata
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT"

VERSION="${VERSION:-0.1.0-lab.1}"
RAW_ARCH="${ARCH:-$(uname -m)}"
case "$RAW_ARCH" in
    x86_64|amd64) BUNDLE_ARCH="x86_64"; RPM_ARCH="x86_64" ;;
    aarch64|arm64) BUNDLE_ARCH="arm64"; RPM_ARCH="aarch64" ;;
    *) echo "error: unsupported architecture '$RAW_ARCH'" >&2; exit 2 ;;
esac

case "$VERSION" in
    *-*)
        RPM_VERSION="${VERSION%%-*}"
        RPM_RELEASE="${VERSION#*-}"
        ;;
    *)
        RPM_VERSION="$VERSION"
        RPM_RELEASE="1"
        ;;
esac

OUT_DIR="${OUT_DIR:-$ROOT/dist/fedora}"
BUNDLE_DIR="${BUNDLE_DIR:-$ROOT/dist/linux}"

if ! command -v rpmbuild >/dev/null 2>&1; then
    echo "error: rpmbuild not found; install rpm-build (Fedora: sudo dnf install rpm-build)" >&2
    exit 127
fi

if [ -n "${BUNDLE_TARBALL:-}" ]; then
    BUNDLE_SOURCE="$BUNDLE_TARBALL"
else
    if [ "${SKIP_BUNDLE:-0}" != "1" ]; then
        VERSION="$VERSION" ARCH="$RAW_ARCH" scripts/package-linux.sh
    fi
    BUNDLE_SOURCE="$BUNDLE_DIR/cyzer-gen-${VERSION}-linux-${BUNDLE_ARCH}.tar.gz"
fi
if [ ! -f "$BUNDLE_SOURCE" ]; then
    echo "error: bundle tarball '$BUNDLE_SOURCE' not found; run scripts/package-linux.sh first" >&2
    exit 1
fi

WORK="$(mktemp -d "${TMPDIR:-/tmp}/opencode/cyzer-rpm.XXXXXX" 2>/dev/null || mktemp -d)"
trap 'rm -rf "$WORK"' EXIT
mkdir -p "$WORK/SOURCES" "$WORK/BUILD" "$WORK/RPMS" "$OUT_DIR"
cp "$BUNDLE_SOURCE" "$WORK/SOURCES/cyzer-gen-${VERSION}-linux-${BUNDLE_ARCH}.tar.gz"

EPOCH="${SOURCE_DATE_EPOCH:-1798588800}"
echo "== rpmbuild =="
# The Blood-compiled binary carries RUNPATH=/usr/local/lib; private libraries
# are resolved through LD_LIBRARY_PATH by the launcher, so allow that rpath
# through Fedora's check-rpaths gate.
QA_RPATHS=$(( 0x0002 )) rpmbuild -bb \
    --define "_topdir $WORK" \
    --define "_sourcedir $WORK/SOURCES" \
    --define "_builddir $WORK/BUILD" \
    --define "_rpmdir $WORK/RPMS" \
    --define "_srcrpmdir $WORK/RPMS" \
    --define "cyzer_version $RPM_VERSION" \
    --define "cyzer_release $RPM_RELEASE" \
    --define "bundle_version $VERSION" \
    --define "bundle_arch $BUNDLE_ARCH" \
    --define "rpm_arch $RPM_ARCH" \
    --define "clamp_mtime_to_source_date_epoch 1" \
    --define "use_source_date_epoch_as_buildtime 1" \
    --define "_buildhost localhost" \
    packaging/fedora/cyzer-gen.spec

RPM_FILE="$(find "$WORK/RPMS" -type f -name '*.rpm' | sort | head -n 1)"
if [ -z "$RPM_FILE" ]; then
    echo "error: rpmbuild produced no RPM" >&2
    exit 1
fi

rm -f "$OUT_DIR/$(basename "$RPM_FILE")" "$OUT_DIR/$(basename "$RPM_FILE").sha256"
cp "$RPM_FILE" "$OUT_DIR/$(basename "$RPM_FILE")"
( cd "$OUT_DIR" && sha256sum "$(basename "$RPM_FILE")" > "$(basename "$RPM_FILE").sha256" )

echo "rpm:    $OUT_DIR/$(basename "$RPM_FILE")"
echo "sha256: $(cut -d' ' -f1 "$OUT_DIR/$(basename "$RPM_FILE").sha256")"
