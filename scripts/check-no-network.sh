#!/usr/bin/env bash
# Zero-network guard for Cyzer Gen for Linux.
#
# Fails when:
#   1. a shipping package manifest (app/package.blood and any app/**/package.blood)
#      declares the `.Net` capability or a network-ish dependency;
#   2. shipping sources under app/src contain network client references
#      (std.net, sockets, HTTP URLs, TLS clients, WebSocket, DNS, curl, etc.);
#   3. any workspace member other than tests declares `.Net`.
#
# Tests may not open sockets either; the test capability list is checked too.
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT"

fail=0
note() { printf 'check-no-network: %s\n' "$*"; }
bad() { printf 'check-no-network: FAIL: %s\n' "$*" >&2; fail=1; }

# 1. Manifests: no .Net capability anywhere in the shipping app, no network packages.
while IFS= read -r manifest; do
    [ -z "$manifest" ] && continue
    if grep -nE 'caps:[[:space:]]*\[[^]]*\.Net|test_caps:[[:space:]]*\[[^]]*\.Net' "$manifest" >/dev/null; then
        bad "$manifest declares the .Net capability"
    fi
    dep_names=$(sed -n '/deps:[[:space:]]*\[/,/\]/p' "$manifest" \
        | grep -oE 'name:[[:space:]]*"[^"]+"' | sed -E 's/.*"([^"]+)"/\1/' || true)
    for dep in $dep_names; do
        case "$dep" in
            net|http|https|httpd|curl|tls|ssl|quic|websocket|ws|dns|socket|reqwest)
                bad "$manifest depends on network package '$dep'" ;;
        esac
    done
    if grep -nE 'source:[[:space:]]*\.(Url|Git|Http)|https?://' "$manifest" >/dev/null; then
        bad "$manifest references a remote package source"
    fi
done < <(find . \
    -path ./toolchain -prune -o \
    -path ./spike -prune -o \
    -name package.blood -print | sort)

# 2. Shipping sources: forbid network clients/APIs.
# Skip test files? No: shipping test code must not open sockets either.
NET_PATTERN='std\.net(\.|$|[:<{])|\.Net\b|std\.sys\.Net\b|\bTcp(Stream|Listener)?\b|\bUdpSocket\b|\bWebSocket\b|\bhttp[s]?://|\bwss?://|\bcurl\b|\bstd\.dns\b|\bDnsResolver\b|\bgetaddrinfo\b|\bconnect\b[[:space:]]*\('
if grep -rniE "$NET_PATTERN" app/src --include='*.blood' >/dev/null 2>&1; then
    bad "shipping sources reference a network API:"
    grep -rniE "$NET_PATTERN" app/src --include='*.blood' >&2 || true
fi

# The C shim must not include or call socket/network headers/functions.
if grep -rniE '#include[[:space:]]*<(sys/socket|netinet/|arpa/inet|netdb|curl/|openssl/ssl)|[[:space:]]socket[[:space:]]*\(|[[:space:]]connect[[:space:]]*\(|[[:space:]]getaddrinfo[[:space:]]*\(' app/src --include='*.c' --include='*.h' >/dev/null 2>&1; then
    bad "native shim references network APIs"
fi

if [ "$fail" -ne 0 ]; then
    note "one or more zero-network checks failed"
    exit 1
fi
note "ok: no .Net capability, no network packages, no network client references"
