"""Deterministic, resumable Gematria Primus experiment runner.

Reads the original transcription without modifying it. Writes only below
WORK/automation/results. Results are triage candidates, not claimed solutions.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import sqlite3
from datetime import datetime, timezone
from pathlib import Path

from gp29 import (
    atbash, beaufort, caesar, english_ngram_score, key_to_indices,
    parse_runes, plaintext_autokey, to_latin, vigenere,
)

DEFAULT_INPUT = Path("WORK/page17/inputs/krisyotam_runes.txt")
DEFAULT_OUTPUT = Path("WORK/automation/results")
EXPECTED_INPUT_GIT_BLOB_SHA1 = "43bfeb6bf8dabaf25b0446cc519f8d91d205d8a7"
DEFAULT_KEYS = ("INSTAR", "ENLIGHTENMENT", "PILGRIM", "SENECAEST")


def find_root(start: Path) -> Path:
    for candidate in (start, *start.parents):
        if (candidate / "WORK" / "page17" / "inputs").is_dir():
            return candidate
    raise RuntimeError("Repository root not found (WORK/page17/inputs missing)")


def ensure_output_isolated(root: Path, output: Path) -> Path:
    lexical_root = root / DEFAULT_OUTPUT
    safe_root = lexical_root.resolve()
    if safe_root != lexical_root.absolute():
        raise ValueError("Results directory must not be a symlink")
    resolved = output.resolve()
    if resolved != safe_root and safe_root not in resolved.parents:
        raise ValueError(f"Output must remain inside {safe_root}")
    resolved.mkdir(parents=True, exist_ok=True)
    return resolved


def sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def git_blob_sha1(data: bytes) -> str:
    header = f"blob {len(data)}\0".encode("ascii")
    return hashlib.sha1(header + data).hexdigest()


def build_experiments(cipher: list[int], keys: tuple[str, ...]):
    for shift in range(29):
        yield f"caesar-{shift}", str(shift), caesar(cipher, shift)
    yield "atbash", "", atbash(cipher)
    for key_text in keys:
        key = key_to_indices(key_text)
        yield "vigenere-sub", key_text, vigenere(cipher, key, direction=-1)
        yield "vigenere-add", key_text, vigenere(cipher, key, direction=1)
        yield "beaufort", key_text, beaufort(cipher, key)
        yield "plaintext-autokey", key_text, plaintext_autokey(cipher, key)
        yield "atbash-vigenere-sub", key_text, vigenere(atbash(cipher), key, direction=-1)


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--input", type=Path, default=DEFAULT_INPUT)
    parser.add_argument("--key", action="append", dest="keys")
    parser.add_argument("--limit", type=int, default=0,
                        help="Maximum new experiments; 0 means all")
    args = parser.parse_args()
    if args.limit < 0:
        parser.error("--limit must be zero or positive")

    root = find_root(Path.cwd().resolve())
    source_path = (root / args.input).resolve() if not args.input.is_absolute() else args.input.resolve()
    protected_root = (root / "WORK" / "page17").resolve()
    if protected_root not in source_path.parents:
        raise ValueError("Input must be read from WORK/page17; source archives are read-only")
    source_bytes = source_path.read_bytes()
    source_text = source_bytes.decode("utf-8-sig")
    input_hash = sha256(source_bytes)
    source_git_sha = git_blob_sha1(source_bytes)
    if source_path.relative_to(root) == DEFAULT_INPUT:
        if source_git_sha != EXPECTED_INPUT_GIT_BLOB_SHA1:
            raise RuntimeError(
                "Protected page-17 transcription differs from the audited Git blob; "
                "refusing to analyse an unverified input."
            )
    cipher = parse_runes(source_text)
    output_dir = ensure_output_isolated(root, root / DEFAULT_OUTPUT)
    db_path = output_dir / "experiments.sqlite3"
    jsonl_path = output_dir / "candidates.jsonl"

    keys = tuple(args.keys or DEFAULT_KEYS)
    now = datetime.now(timezone.utc).isoformat()
    added = 0
    with sqlite3.connect(db_path) as db:
        db.execute("""
            CREATE TABLE IF NOT EXISTS experiments (
                input_sha256 TEXT NOT NULL,
                method TEXT NOT NULL,
                key_text TEXT NOT NULL,
                score REAL NOT NULL,
                rune_count INTEGER NOT NULL,
                latin_output TEXT NOT NULL,
                created_at TEXT NOT NULL,
                PRIMARY KEY (input_sha256, method, key_text)
            )
        """)
        for method, key_text, output in build_experiments(cipher, keys):
            if args.limit and added >= args.limit:
                break
            score = english_ngram_score(output)
            latin = to_latin(output)
            cursor = db.execute(
                """INSERT OR IGNORE INTO experiments
                   VALUES (?, ?, ?, ?, ?, ?, ?)""",
                (input_hash, method, key_text, score, len(output), latin, now),
            )
            if cursor.rowcount:
                record = {
                    "input": str(source_path.relative_to(root)),
                    "input_sha256": input_hash,
                    "input_git_blob_sha1": source_git_sha,
                    "method": method,
                    "key": key_text,
                    "rune_count": len(output),
                    "triage_score": score,
                    "output": latin,
                    "created_at": now,
                }
                with jsonl_path.open("a", encoding="utf-8") as stream:
                    stream.write(json.dumps(record, ensure_ascii=False) + "\n")
                added += 1
        rows = db.execute(
            """SELECT method, key_text, score, rune_count
               FROM experiments WHERE input_sha256=?
               ORDER BY score DESC LIMIT 15""",
            (input_hash,),
        ).fetchall()

    if sha256(source_path.read_bytes()) != input_hash:
        raise RuntimeError("Input changed during experiment run; aborting")
    print(f"Input SHA-256: {input_hash}")
    print(f"Input Git blob SHA-1: {source_git_sha}")
    print(f"Runes: {len(cipher)}; new experiments: {added}")
    print("Top triage candidates (not verified plaintext):")
    for method, key_text, score, count in rows:
        print(f"{score:9.3f}  {method:24s} {key_text:16s} runes={count}")
    print(f"Database: {db_path}")
    print(f"Candidate stream: {jsonl_path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
