#!/usr/bin/env python3
"""Generate fixtures/domain_vectors.json from the Android Cyzer Gen 1.4.0 Kotlin logic.

Mirrors CharacterPools, EntropyCalculator, GeneratorViewModel.applyPreset and
LockoutPolicy without needing an Android toolchain. Run from anywhere:

    python3 tools/generate_fixtures.py
"""
import json, math, re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
KOTLIN = Path.home() / "AndroidStudioProjects/Cyzer Gen/app/src/main/java/com/cyzer/cyzergen"

LOWER = "abcdefghijklmnopqrstuvwxyz"
UPPER = "ABCDEFGHIJKLMNOPQRSTUVWXYZ"
DIGITS = "0123456789"
SYMBOLS = "!@#$%^&*()_+-=[]{}|;:,.<>?"
URL_SAFE = "-._~"
SIMILAR = "il1Lo0O"


def pool(use_lower, use_upper, use_digits, use_symbols, exclude_similar, symbols=SYMBOLS):
    p = ""
    if use_lower: p += LOWER
    if use_upper: p += UPPER
    if use_digits: p += DIGITS
    if use_symbols: p += symbols
    if exclude_similar: p = "".join(c for c in p if c not in SIMILAR)
    return p


def pool_size(*args, **kw):
    return len(pool(*args, **kw))


def strength(bits):
    if bits < 40: return "WEAK"
    if bits < 60: return "FAIR"
    if bits < 80: return "STRONG"
    return "VERY_STRONG"


words_src = (KOTLIN / "domain/WordList.kt").read_text()
words = re.findall(r'"([a-z]+)"', words_src[words_src.index("listOf(") + 7:words_src.rindex(")")])
assert len(words) == 2053 and len(set(words)) == 2053

pool_cases = []
for use_lower in (False, True):
    for use_upper in (False, True):
        for use_digits in (False, True):
            for use_symbols in (False, True):
                for exclude in (False, True):
                    for name, sym in (("symbols", SYMBOLS), ("url_safe_symbols", URL_SAFE)):
                        pool_cases.append({
                            "lower": use_lower, "upper": use_upper, "digits": use_digits,
                            "symbols": use_symbols, "exclude_similar": exclude,
                            "symbols_pool": name,
                            "size": pool_size(use_lower, use_upper, use_digits, use_symbols, exclude, sym),
                            "pool": pool(use_lower, use_upper, use_digits, use_symbols, exclude, sym),
                        })

entropy_cases = []
for length, size in [(0, 95), (16, 95), (16, 55), (24, 88), (6, 10), (1, 10), (32, 59), (5, 0)]:
    bits = 0.0 if length == 0 or size <= 0 else length * math.log2(size)
    entropy_cases.append({"length": length, "char_set_size": size, "bits": bits, "strength": strength(bits)})

thresholds = [
    {"entropy": v, "strength": strength(v)}
    for v in (0.0, 39.999, 40.0, 59.999, 60.0, 79.999, 80.0, 85.0, 200.0)
]

passphrase_cases = []
per_word = math.log2(len(words))
for count in (0, 1, 3, 4, 5, 6, 8, 10):
    bits = per_word * count
    passphrase_cases.append({"word_count": count, "bits": bits, "strength": strength(bits)})

presets = {
    "NIST_STRONG": {"is_passphrase_mode": False, "password_length": 24, "lower": True, "upper": True, "digits": True, "symbols": False, "exclude_similar": False, "use_url_safe_symbols": False},
    "MEMORABLE": {"is_passphrase_mode": True, "password_length": 16, "lower": True, "upper": True, "digits": True, "symbols": False, "exclude_similar": True, "use_url_safe_symbols": False, "word_count": 5, "capitalize_words": True},
    "PIN_ONLY": {"is_passphrase_mode": False, "password_length": 6, "lower": False, "upper": False, "digits": True, "symbols": False, "exclude_similar": False, "use_url_safe_symbols": False},
    "URL_SAFE": {"is_passphrase_mode": False, "password_length": 16, "lower": True, "upper": True, "digits": True, "symbols": True, "exclude_similar": True, "use_url_safe_symbols": True},
}

lockout = {
    "attempts_before_lockout": 5,
    "base_delay_ms": 30000,
    "max_delay_ms": 1800000,
    "delays": [
        {"attempts": n, "delay_ms": 0 if n < 5 else min(30000 * (2 ** min(n - 5, 10)), 1800000)}
        for n in range(1, 13)
    ] + [{"attempts": 40, "delay_ms": 0 if 40 < 5 else min(30000 * (2 ** min(40 - 5, 10)), 1800000)}],
}

fixture = {
    "source": "Android Cyzer Gen 1.4.0 (Kotlin domain + GeneratorViewModel + LockoutPolicy)",
    "generator": "tools/generate_fixtures.py",
    "pool_cases": pool_cases,
    "entropy_cases": entropy_cases,
    "strength_thresholds": thresholds,
    "passphrase_cases": passphrase_cases,
    "presets": presets,
    "word_list": {"count": len(words), "first": words[0], "last": words[-1], "sample": [words[0], words[1], words[2], words[6], words[500], words[1000], words[2052]]},
    "lockout": lockout,
}
(ROOT / "fixtures/domain_vectors.json").write_text(json.dumps(fixture, indent=2) + "\n")
print("wrote", ROOT / "fixtures/domain_vectors.json", "cases:", len(pool_cases), len(entropy_cases))
