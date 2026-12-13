"""Bounded helpers for classical-cipher candidate generation."""
from __future__ import annotations

import itertools
import re
import string
from pathlib import Path
from typing import Iterable, Iterator, TypeAlias

from ciphers.caesar import decrypt as caesar_decrypt
from ciphers.vigenere import decrypt as vigenere_decrypt

Key: TypeAlias = str | int
Candidate: TypeAlias = tuple[Key, str]


def _load_wordlist() -> list[str]:
    dict_path = Path("/usr/share/dict/words")
    if dict_path.is_file():
        try:
            return [word.strip().lower() for word in
                    dict_path.read_text(encoding="utf-8", errors="ignore").splitlines()
                    if word.strip()]
        except OSError:
            pass
    return ["the", "and", "of", "to", "a", "in", "that", "is", "was", "it"]


WORDLIST = set(_load_wordlist())


def _text_score(text: str) -> int:
    tokens = [token.lower() for token in re.split(r"[^A-Za-z]+", text) if token]
    return sum(token in WORDLIST for token in tokens)


def brute_caesar(ciphertext: str) -> list[tuple[int, str]]:
    return [(shift, caesar_decrypt(ciphertext, shift)) for shift in range(1, 26)]


def brute_vigenere(
    ciphertext: str,
    max_key_len: int = 5,
    *,
    candidate_keys: Iterable[str] | None = None,
    max_candidates: int | None = 100_000,
) -> Iterator[Candidate]:
    """Yield candidates lazily; never materialise an exponential search space."""
    if max_key_len < 1:
        raise ValueError("max_key_len must be at least 1")
    if max_candidates is not None and max_candidates < 1:
        raise ValueError("max_candidates must be positive or None")

    if candidate_keys is not None:
        seen: set[str] = set()
        for raw_key in candidate_keys:
            key = raw_key.strip().lower()
            if not key or not key.isascii() or not key.isalpha() or key in seen:
                continue
            seen.add(key)
            yield key, vigenere_decrypt(ciphertext, key)
        return

    emitted = 0
    for length in range(1, max_key_len + 1):
        for key_tuple in itertools.product(string.ascii_lowercase, repeat=length):
            if max_candidates is not None and emitted >= max_candidates:
                return
            key = "".join(key_tuple)
            yield key, vigenere_decrypt(ciphertext, key)
            emitted += 1


def find_best_candidate(decryptions: Iterable[Candidate]) -> tuple[Key, str, int]:
    best: tuple[Key, str, int] | None = None
    for key, plaintext in decryptions:
        score = _text_score(plaintext)
        if best is None or score > best[2]:
            best = (key, plaintext, score)
    if best is None:
        raise RuntimeError("no decryptions to evaluate")
    return best
