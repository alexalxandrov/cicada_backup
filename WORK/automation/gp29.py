"""Gematria Primus 29-symbol primitives.

All transformations operate on rune indices, never on edited source text.
Unknown runes in the Runic Unicode block are rejected rather than discarded.
"""
from __future__ import annotations

import math
from collections.abc import Iterable, Sequence

RUNES = (
    "ᚠ", "ᚢ", "ᚦ", "ᚩ", "ᚱ", "ᚳ", "ᚷ", "ᚹ", "ᚻ", "ᚾ",
    "ᛁ", "ᛄ", "ᛇ", "ᛈ", "ᛉ", "ᛋ", "ᛏ", "ᛒ", "ᛖ", "ᛗ",
    "ᛚ", "ᛝ", "ᛟ", "ᛞ", "ᚪ", "ᚫ", "ᚣ", "ᛡ", "ᛠ",
)
LATIN = (
    "F", "U", "TH", "O", "R", "C", "G", "W", "H", "N",
    "I", "J", "EO", "P", "X", "S", "T", "B", "E", "M",
    "L", "NG", "OE", "D", "A", "AE", "Y", "IA", "EA",
)
RUNE_TO_INDEX = {r: i for i, r in enumerate(RUNES)}
LATIN_TO_INDEX = {s: i for i, s in enumerate(LATIN)}
DIGRAPHS = tuple(sorted((s for s in LATIN if len(s) == 2), key=len, reverse=True))
MODULUS = len(RUNES)


def parse_runes(source: str) -> list[int]:
    """Extract Gematria Primus runes, ignoring layout and punctuation."""
    result: list[int] = []
    for char in source:
        if char in RUNE_TO_INDEX:
            result.append(RUNE_TO_INDEX[char])
        elif "\u16a0" <= char <= "\u16ff":
            raise ValueError(f"Unrecognised Runic Unicode character: U+{ord(char):04X}")
    if not result:
        raise ValueError("No Gematria Primus runes found in input")
    return result


def key_to_indices(key: str, *, parse_digraphs: bool = False) -> list[int]:
    """Map ordinary keyword letters individually; opt in to GP digraph parsing.

    A Latin keyword such as SENECAEST is nine letters, not an implicit AE digraph.
    Set parse_digraphs=True only when the input is an explicit GP transliteration.
    """
    text = "".join(ch for ch in key.upper() if ch.isalpha())
    result: list[int] = []
    pos = 0
    while pos < len(text):
        token = next((d for d in DIGRAPHS if text.startswith(d, pos)), None) if parse_digraphs else None
        if token is None:
            token = text[pos]
        if token not in LATIN_TO_INDEX:
            raise ValueError(f"Unsupported key symbol at position {pos}: {text[pos:]!r}")
        result.append(LATIN_TO_INDEX[token])
        pos += len(token)
    if not result:
        raise ValueError("Key must contain at least one Gematria Primus symbol")
    return result


def to_latin(values: Iterable[int]) -> str:
    return "".join(LATIN[int(v) % MODULUS] for v in values)


def to_runes(values: Iterable[int]) -> str:
    return "".join(RUNES[int(v) % MODULUS] for v in values)


def caesar(values: Sequence[int], shift: int) -> list[int]:
    return [(v - shift) % MODULUS for v in values]


def atbash(values: Sequence[int]) -> list[int]:
    return [(MODULUS - 1 - v) % MODULUS for v in values]


def vigenere(values: Sequence[int], key: Sequence[int], *, direction: int = -1) -> list[int]:
    if not key:
        raise ValueError("Key cannot be empty")
    if direction not in (-1, 1):
        raise ValueError("direction must be -1 (decrypt) or +1 (add)")
    return [(v + direction * key[i % len(key)]) % MODULUS for i, v in enumerate(values)]


def beaufort(values: Sequence[int], key: Sequence[int]) -> list[int]:
    if not key:
        raise ValueError("Key cannot be empty")
    return [(key[i % len(key)] - v) % MODULUS for i, v in enumerate(values)]


def plaintext_autokey(values: Sequence[int], key: Sequence[int]) -> list[int]:
    if not key:
        raise ValueError("Key cannot be empty")
    out: list[int] = []
    for i, value in enumerate(values):
        stream_value = key[i] if i < len(key) else out[i - len(key)]
        out.append((value - stream_value) % MODULUS)
    return out


def affine(values: Sequence[int], multiplier: int, offset: int) -> list[int]:
    if math.gcd(multiplier, MODULUS) != 1:
        raise ValueError(f"Multiplier must be coprime to {MODULUS}")
    inverse = pow(multiplier, -1, MODULUS)
    return [((v - offset) * inverse) % MODULUS for v in values]


def transform_layout(source: str, values: Sequence[int]) -> str:
    """Replace rune glyphs in-place while preserving every non-rune character."""
    iterator = iter(values)
    output: list[str] = []
    for char in source:
        if char in RUNE_TO_INDEX:
            try:
                output.append(RUNES[next(iterator) % MODULUS])
            except StopIteration as exc:
                raise ValueError("Not enough transformed values for source layout") from exc
        else:
            output.append(char)
    try:
        next(iterator)
    except StopIteration:
        return "".join(output)
    raise ValueError("Too many transformed values for source layout")


def english_ngram_score(values: Sequence[int]) -> float:
    """A deliberately weak triage score; never treat it as proof of plaintext."""
    text = to_latin(values)
    compact = "".join(ch for ch in text if ch.isalpha())
    if len(compact) < 3:
        return float("-inf")
    common = ("THE", "AND", "ING", "HER", "ERE", "ENT", "THA", "NTH",
              "WAS", "ETH", "FOR", "DTH", "HAT", "SHE", "ION", "TIO")
    score = sum(compact.count(gram) * (4 if len(gram) == 3 else 1)
                for gram in common)
    vowels = sum(ch in "AEIOU" for ch in compact)
    ratio = vowels / len(compact)
    score -= abs(ratio - 0.38) * len(compact) * 0.15
    return float(score)
