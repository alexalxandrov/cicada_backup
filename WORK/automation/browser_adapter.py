#!/usr/bin/env python3
"""Pass commands to the browser.py utility supplied by the agent host.

No browser implementation is vendored here. Set BROWSER_PY to its absolute
path or make browser.py available on PATH. All arguments are passed unchanged.
"""
from __future__ import annotations

import os
import shutil
import subprocess
import sys
from pathlib import Path


def locate() -> list[str] | None:
    configured = os.environ.get("BROWSER_PY")
    if configured:
        path = Path(configured).expanduser()
        if path.is_file():
            return [sys.executable, str(path.resolve())]
        if shutil.which(configured):
            return [configured]
    found = shutil.which("browser.py")
    if found:
        return [sys.executable, found] if found.endswith(".py") else [found]
    return None


def main() -> int:
    command = locate()
    if command is None:
        print(
            "browser.py was not found. Set BROWSER_PY=/absolute/path/to/browser.py or add it to PATH.",
            file=sys.stderr,
        )
        return 127
    args = sys.argv[1:]
    if args and args[0] == "--":
        args = args[1:]
    if not args or args == ["--probe"]:
        args = ["--help"]
    try:
        return subprocess.run(command + args, check=False).returncode
    except OSError as exc:
        print(f"cannot start browser.py: {exc}", file=sys.stderr)
        return 126


if __name__ == "__main__":
    raise SystemExit(main())
