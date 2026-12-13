#!/usr/bin/env python3
"""Reproducible first-pass cryptanalysis for Liber Primus page 17.

Uses the explicit 29-symbol Gematria Primus order, never Unicode sorting.
The source transcription is read-only. Outputs are written only below
WORK/automation/runs/<run-id>/.
"""
from __future__ import annotations

import argparse
import json
import math
import re
import sys
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path

try:
    from .guard import REPO_ROOT, RUNS_ROOT, atomic_write_text, ensure_runs_dir, validate_run_id, verify_sources
except ImportError:
    from guard import REPO_ROOT, RUNS_ROOT, atomic_write_text, ensure_runs_dir, validate_run_id, verify_sources

GP_RUNES = tuple("ᚠᚢᚦᚩᚱᚳᚷᚹᚻᚾᛁᛄᛇᛈᛉᛋᛏᛒᛖᛗᛚᛝᛟᛞᚪᚫᚣᛡᛠ")
GP_TRANSLITERATION = (
    "F", "U", "TH", "O", "R", "C", "G", "W", "H", "N", "I", "J",
    "EO", "P", "X", "S", "T", "B", "E", "M", "L", "NG", "OE", "D",
    "A", "AE", "Y", "IA", "EA",
)
RUNE_TO_INDEX = {r: i for i, r in enumerate(GP_RUNES)}

ENGLISH_FREQUENCY = {
    "A": .0817, "B": .0149, "C": .0278, "D": .0425, "E": .1270,
    "F": .0223, "G": .0202, "H": .0609, "I": .0704, "J": .0015,
    "K": .0077, "L": .0403, "M": .0241, "N": .0675, "O": .0751,
    "P": .0193, "Q": .0010, "R": .0599, "S": .0633, "T": .0906,
    "U": .0276, "V": .0098, "W": .0236, "X": .0015, "Y": .0197,
    "Z": .0007,
}
# A transparent approximation: each GP rune is weighted by the frequency of
# the first Latin character of its conventional transliteration. It is a
# ranking heuristic, not evidence that a particular key is correct.
RUNE_WEIGHTS_RAW = [ENGLISH_FREQUENCY[token[0]] for token in GP_TRANSLITERATION]
_WEIGHT_TOTAL = sum(RUNE_WEIGHTS_RAW)
RUNE_PROBABILITIES = [v / _WEIGHT_TOTAL for v in RUNE_WEIGHTS_RAW]

DEFAULT_INPUT = REPO_ROOT / "WORK/page17/inputs/krisyotam_runes.txt"


def extract_runes(text: str) -> list[int]:
    unknown = sorted({ch for ch in text if ord(ch) > 127 and ch not in RUNE_TO_INDEX and not ch.isspace()})
    if unknown:
        raise ValueError("unknown non-ASCII symbols in transcription: " + " ".join(unknown))
    result = [RUNE_TO_INDEX[ch] for ch in text if ch in RUNE_TO_INDEX]
    if not result:
        raise ValueError("input contains no Gematria Primus runes")
    return result


def index_of_coincidence(values: list[int]) -> float:
    n = len(values)
    if n < 2:
        return 0.0
    counts = Counter(values)
    numerator = sum(count * (count - 1) for count in counts.values())
    return numerator / (n * (n - 1))


def decrypt_indices(cipher: list[int], key: list[int], direction: str, atbash: bool) -> list[int]:
    if not key:
        raise ValueError("key must not be empty")
    if direction not in {"subtract", "add"}:
        raise ValueError("direction must be 'subtract' or 'add'")
    out: list[int] = []
    for pos, value in enumerate(cipher):
        if atbash:
            value = 28 - value
        shift = key[pos % len(key)]
        out.append((value - shift) % 29 if direction == "subtract" else (value + shift) % 29)
    return out


def translate_indices(values: list[int], original_text: str) -> str:
    iterator = iter(values)
    pieces: list[str] = []
    for char in original_text:
        if char in RUNE_TO_INDEX:
            pieces.append(GP_TRANSLITERATION[next(iterator)])
        else:
            pieces.append(char)
    return "".join(pieces)


def load_dictionary(path: Path) -> set[str]:
    if path.is_file():
        # The checked-in file is a word list, not running English prose.
        # It is used only for exact word hits after preserving input separators.
        return {
            line.strip().lower()
            for line in path.read_text(encoding="utf-8", errors="replace").splitlines()
            if line.strip().isalpha() and len(line.strip()) > 1
        }
    return set("the of and to in is it you that he was for on are with as his they be at one have this from or had by not word but what all were we when your can said there use an each she which do how their if will up other about out many then them these so her would make like him into time has look two more write go see number no way could people my than first water been call who oil its now find long down day did get come made may part".split())


def language_score(text: str, dictionary: set[str]) -> tuple[float, int, int, list[str]]:
    tokens = [token.lower() for token in re.findall(r"[A-Za-z]+", text)]
    eligible = [token for token in tokens if len(token) >= 2]
    hits = [token for token in eligible if token in dictionary]
    ratio = len(hits) / max(1, len(eligible))
    length_bonus = sum(min(len(word), 8) for word in hits) / max(1, len(eligible))
    score = ratio * 100.0 + length_bonus
    return score, len(hits), len(eligible), hits[:40]


def best_column_shift(column: list[int], direction: str, atbash: bool) -> tuple[int, float]:
    best_shift, best_score = 0, float("-inf")
    for shift in range(29):
        counts = [0] * 29
        for value in column:
            if atbash:
                value = 28 - value
            plain = (value - shift) % 29 if direction == "subtract" else (value + shift) % 29
            counts[plain] += 1
        score = sum(count * math.log(RUNE_PROBABILITIES[i]) for i, count in enumerate(counts) if count)
        if score > best_score:
            best_shift, best_score = shift, score
    return best_shift, best_score


def analyze(cipher: list[int], original_text: str, dictionary: set[str], max_key_length: int, top_n: int) -> dict:
    candidates: list[dict] = []
    base_ic = index_of_coincidence(cipher)
    for key_length in range(1, max_key_length + 1):
        columns = [cipher[offset::key_length] for offset in range(key_length)]
        for direction in ("subtract", "add"):
            for atbash in (False, True):
                key: list[int] = []
                ll = 0.0
                for column in columns:
                    shift, col_score = best_column_shift(column, direction, atbash)
                    key.append(shift)
                    ll += col_score
                plain = decrypt_indices(cipher, key, direction, atbash)
                rendered = translate_indices(plain, original_text)
                lang_score, hits, words, hit_list = language_score(rendered, dictionary)
                normalized_ll = ll / max(1, len(cipher))
                candidates.append({
                    "key_length": key_length,
                    "direction": direction,
                    "atbash_before_vigenere": atbash,
                    "key_indices": key,
                    "key_runes": "".join(GP_RUNES[i] for i in key),
                    "key_transliteration": "".join(GP_TRANSLITERATION[i] for i in key),
                    "frequency_log_likelihood_per_rune": round(normalized_ll, 8),
                    "dictionary_score": round(lang_score, 4),
                    "dictionary_hits": hits,
                    "candidate_words": words,
                    "word_hits_sample": hit_list,
                    "plaintext": rendered,
                })
    candidates.sort(
        key=lambda c: (c["dictionary_score"], c["frequency_log_likelihood_per_rune"]),
        reverse=True,
    )
    return {
        "generated_at_utc": datetime.now(timezone.utc).isoformat(),
        "method": "29-state repeating-key Vigenere; per-column unigram likelihood; optional Atbash",
        "important_limitations": [
            "The frequency model maps each GP transliteration to the frequency of its first Latin character.",
            "A high score is a search heuristic, not a verified decryption.",
            "Only repeating-key Vigenere variants are tested in this pass.",
        ],
        "rune_count": len(cipher),
        "rune_alphabet_size": 29,
        "ciphertext_index_of_coincidence": round(base_ic, 8),
        "max_key_length": max_key_length,
        "candidate_count": len(candidates),
        "top_candidates": candidates[:top_n],
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", type=Path, default=DEFAULT_INPUT)
    parser.add_argument("--max-key-length", type=int, default=40)
    parser.add_argument("--top", type=int, default=20)
    parser.add_argument("--run-id", default=None)
    args = parser.parse_args(argv)
    if not 1 <= args.max_key_length <= 500:
        parser.error("--max-key-length must be in 1..500")
    if not 1 <= args.top <= 500:
        parser.error("--top must be in 1..500")
    problems = verify_sources()
    if problems:
        print("SOURCE INTEGRITY FAILURE:", *problems, sep="\n- ", file=sys.stderr)
        return 2
    input_path = args.input.resolve()
    if input_path != DEFAULT_INPUT.resolve():
        try:
            input_path.relative_to(REPO_ROOT.resolve())
        except ValueError:
            parser.error("--input must be inside the repository")
    original_text = input_path.read_text(encoding="utf-8")
    cipher = extract_runes(original_text)
    dictionary = load_dictionary(REPO_ROOT / "WORK/book/english.txt")
    result = analyze(cipher, original_text, dictionary, args.max_key_length, args.top)
    run_id = validate_run_id(args.run_id or datetime.now(timezone.utc).strftime("page17-%Y%m%dT%H%M%SZ"))
    out_dir = ensure_runs_dir(RUNS_ROOT / run_id)
    result["input_path"] = str(input_path.relative_to(REPO_ROOT))
    result["input_git_blob_sha1"] = "43bfeb6bf8dabaf25b0446cc519f8d91d205d8a7"
    atomic_write_text(out_dir / "analysis.json", json.dumps(result, ensure_ascii=False, indent=2) + "\n")
    top_text = []
    for rank, item in enumerate(result["top_candidates"], 1):
        top_text.append(
            f"#{rank} period={item['key_length']} direction={item['direction']} "
            f"atbash={item['atbash_before_vigenere']} key={item['key_runes']} "
            f"dict={item['dictionary_score']} ll={item['frequency_log_likelihood_per_rune']}\n"
            f"{item['plaintext']}\n"
        )
    atomic_write_text(out_dir / "top_candidates.txt", "\n".join(top_text))
    print(json.dumps({
        "run_id": run_id,
        "runes": len(cipher),
        "top": result["top_candidates"][:3],
        "output": str(out_dir.relative_to(REPO_ROOT)),
    }, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
