#!/usr/bin/env bash
# Local gate for Cyzer Gen for Linux:
#   blood check  -> type/syntax/capability check
#   blood test   -> native test suite
#   update-progress.py --check -> PLAN.md checkboxes match evidence on disk
#
# Usage:
#   scripts/check.sh            # uses `blood` from PATH
#   BLOOD=./toolchain/bin/blood-ns scripts/check.sh
#   scripts/check.sh --no-test  # fast check only
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT"

BLOOD="${BLOOD:-blood}"
if ! command -v "$BLOOD" >/dev/null 2>&1 && [ ! -x "$BLOOD" ]; then
    if [ -x "$ROOT/toolchain/bin/blood-ns" ]; then
        BLOOD="$ROOT/toolchain/bin/blood-ns"
    else
        echo "error: blood not found; install the 0.0.27 toolchain (see README.md)" >&2
        exit 127
    fi
fi

RUN_TESTS=1
for arg in "$@"; do
    case "$arg" in
        --no-test) RUN_TESTS=0 ;;
        *) echo "unknown flag: $arg" >&2; exit 2 ;;
    esac
done

step() { printf '\n== %s ==\n' "$1"; }

step "zero-network guard"
bash scripts/check-no-network.sh

step "blood check"
"$BLOOD" check

if [ "$RUN_TESTS" -eq 1 ]; then
    step "blood test"
    "$BLOOD" test
fi

step "PLAN.md progress check"
python3 scripts/update-progress.py --check

printf '\nAll checks passed.\n'
