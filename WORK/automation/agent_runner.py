#!/usr/bin/env python3
"""Checkpointed campaign launcher for the page-17 analysis engine.

The default run is bounded. Use --continuous to keep increasing the tested
key-length ceiling until interrupted. Every run is isolated and source hashes
are checked before and after experiments.
"""
from __future__ import annotations

import argparse
import json
import subprocess
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

from guard import REPO_ROOT, RUNS_ROOT, ensure_runs_dir, verify_sources

STATE_PATH = RUNS_ROOT / "campaign_state.json"
ENGINE = Path(__file__).with_name("page17_engine.py")


def load_state() -> dict:
    if STATE_PATH.is_file():
        try:
            return json.loads(STATE_PATH.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError):
            pass
    return {"completed_max_key_lengths": [], "runs": [], "last_error": None}


def save_state(state: dict) -> None:
    ensure_runs_dir(STATE_PATH.parent)
    temp = STATE_PATH.with_suffix(".json.tmp")
    temp.write_text(json.dumps(state, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    temp.replace(STATE_PATH)


def run_one(max_key_length: int, top: int) -> dict:
    before = verify_sources()
    if before:
        raise RuntimeError("source integrity failed before run: " + "; ".join(before))
    run_id = datetime.now(timezone.utc).strftime("campaign-%Y%m%dT%H%M%S%f") + f"-k{max_key_length}"
    command = [
        sys.executable, str(ENGINE), "--max-key-length", str(max_key_length),
        "--top", str(top), "--run-id", run_id,
    ]
    started = time.monotonic()
    completed = subprocess.run(command, cwd=REPO_ROOT, text=True, capture_output=True, check=False)
    after = verify_sources()
    if after:
        raise RuntimeError("source integrity failed after run: " + "; ".join(after))
    return {
        "run_id": run_id,
        "max_key_length": max_key_length,
        "exit_code": completed.returncode,
        "duration_seconds": round(time.monotonic() - started, 3),
        "stdout": completed.stdout[-12000:],
        "stderr": completed.stderr[-12000:],
        "completed_at_utc": datetime.now(timezone.utc).isoformat(),
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--max-key-length", type=int, default=40)
    parser.add_argument("--top", type=int, default=20)
    parser.add_argument("--continuous", action="store_true", help="increase period ceiling by 20 after each successful run")
    parser.add_argument("--max-period-ceiling", type=int, default=500)
    parser.add_argument("--sleep-seconds", type=float, default=1.0)
    args = parser.parse_args()
    if args.max_key_length < 1 or args.max_period_ceiling < args.max_key_length or args.max_period_ceiling > 500:
        parser.error("invalid key-length limits (1 <= max-key-length <= max-period-ceiling <= 500)")
    if args.sleep_seconds < 0:
        parser.error("--sleep-seconds must be non-negative")

    RUNS_ROOT.mkdir(parents=True, exist_ok=True)
    state = load_state()
    next_length = args.max_key_length
    if args.continuous and state["completed_max_key_lengths"]:
        next_length = max(next_length, max(state["completed_max_key_lengths"]) + 20)

    try:
        while True:
            if next_length > args.max_period_ceiling:
                if not args.continuous:
                    break
                state["last_error"] = (
                    f"configured ceiling {args.max_period_ceiling} reached; "
                    "raise --max-period-ceiling to continue"
                )
                save_state(state)
                print(state["last_error"], file=sys.stderr)
                return 3
            record = run_one(next_length, args.top)
            state["runs"].append({k: v for k, v in record.items() if k not in {"stdout", "stderr"}})
            if record["exit_code"] == 0:
                state["completed_max_key_lengths"].append(next_length)
                state["last_error"] = None
            else:
                state["last_error"] = record["stderr"] or f"engine exited with {record['exit_code']}"
            save_state(state)
            print(json.dumps(record, ensure_ascii=False, indent=2))
            if record["exit_code"] != 0 or not args.continuous:
                return record["exit_code"]
            next_length += 20
            time.sleep(args.sleep_seconds)
    except KeyboardInterrupt:
        state["interrupted_at_utc"] = datetime.now(timezone.utc).isoformat()
        save_state(state)
        print("Interrupted; checkpoint saved.", file=sys.stderr)
        return 130
    except Exception as exc:
        state["last_error"] = f"{type(exc).__name__}: {exc}"
        state["failed_at_utc"] = datetime.now(timezone.utc).isoformat()
        save_state(state)
        print(state["last_error"], file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
