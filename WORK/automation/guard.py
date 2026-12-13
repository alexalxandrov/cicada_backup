#!/usr/bin/env python3
"""Integrity and output-path guard for the Cicada research workspace.

All generated files are restricted to WORK/automation/runs. Source artefacts
are identified by their Git blob object IDs and are never rewritten.
"""
from __future__ import annotations

import hashlib
import re
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]
AUTOMATION_ROOT = REPO_ROOT / "WORK" / "automation"
RUNS_ROOT = AUTOMATION_ROOT / "runs"

# Immutable source artefacts (Git blob SHA-1; not commit SHA values).
LOCKED_BLOBS = {
    "WORK/page17/images/17.jpg": "abab573f7a3786f46fe4fab17d5f2dcf2476136b",
    "WORK/page17/images/17.jpg.sha256": "5dca20008506e685730ac95ea052014d6756d45d",
    "WORK/page17/inputs/krisyotam_runes.txt": "43bfeb6bf8dabaf25b0446cc519f8d91d205d8a7",
    "WORK/page17/inputs/krisyotam_runes.txt.sha256": "f80fd9c775dc955f13950831c724ffc09153fa1d",
    "WORK/page17/transcripts/page-17.txt": "51082c162715184b0da30dc3b1903d368cad76cd",
    "WORK/page17/transcripts/page-17.txt.sha256": "6bb2f1dbea680fd151e24e1f71d47dce3f0f6551",
    "analysis/runes_page17.txt": "43bfeb6bf8dabaf25b0446cc519f8d91d205d8a7",
    "WORK/GEMATRIA.rtf": "1de2f3b418ad22da43bca46bf96238c36ff5f00b",
    "WORK/book/1.txt": "5ce56486b873d841a7519d3483b2a6df823196b4",
    "WORK/book/2.txt": "938e0c01f0433e211cc4a699288332cb0e2b1247",
    "WORK/book/3.txt": "a977b7f6e2b2f61289f20e9f2abb10ddedebe0aa",
    "WORK/book/2017.txt": "e5eb568462c5f56a847e6453eaf6213e3248813a",
    "WORK/book/english.txt": "2bb9c1f81848a8bebb966894c7adc7008e7f4ba2",
}


def git_blob_sha1(data: bytes) -> str:
    header = b"blob " + str(len(data)).encode("ascii") + b"\0"
    return hashlib.sha1(header + data).hexdigest()


def verify_sources(root: Path = REPO_ROOT) -> list[str]:
    """Return problems; an empty list means all locked originals are intact."""
    problems: list[str] = []
    for relative, expected in LOCKED_BLOBS.items():
        path = (root / relative).resolve()
        try:
            path.relative_to(root.resolve())
        except ValueError:
            problems.append(f"unsafe locked path: {relative}")
            continue
        if not path.is_file():
            problems.append(f"missing protected source: {relative}")
            continue
        actual = git_blob_sha1(path.read_bytes())
        if actual != expected:
            problems.append(
                f"protected source changed: {relative} (expected {expected}, got {actual})"
            )
    return problems


def ensure_runs_dir(path: Path) -> Path:
    """Resolve and validate a writable location strictly under WORK/automation/runs."""
    candidate = path.resolve()
    root = RUNS_ROOT.resolve()
    try:
        candidate.relative_to(root)
    except ValueError as exc:
        raise ValueError(f"output path must be inside {root}: {candidate}") from exc
    candidate.mkdir(parents=True, exist_ok=True)
    return candidate


def validate_run_id(run_id: str) -> str:
    if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_.-]{0,79}", run_id):
        raise ValueError("run id may contain only letters, digits, dot, underscore and hyphen")
    if run_id in {".", ".."}:
        raise ValueError("invalid run id")
    return run_id


def atomic_write_text(path: Path, text: str) -> None:
    """Write atomically, refusing to write outside the runs directory."""
    target = path.resolve()
    ensure_runs_dir(target.parent)
    temporary = target.with_name(target.name + ".tmp")
    temporary.write_text(text, encoding="utf-8", newline="\n")
    temporary.replace(target)
