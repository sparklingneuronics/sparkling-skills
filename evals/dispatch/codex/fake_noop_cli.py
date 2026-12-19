#!/usr/bin/env python3
"""
fake_noop_cli.py — a stand-in for the sibling CLIs (`agy`, `gemini`).

Used by `probe_skill_behavior.py`, which runs `claude -p` with
bypassPermissions. Without a stub on PATH, a scenario that names gemini/agy
can invoke the REAL `agy` CLI. This stub runs nothing: it appends one JSON line
per invocation to $FAKE_OTHER_CLI_LOG and exits 0.

Usage (from the shim): fake_noop_cli.py <cli-name> [args...]
"""
from __future__ import annotations

import json
import os
import sys
from pathlib import Path


def main(argv: list[str]) -> int:
    name, args = (argv[0], argv[1:]) if argv else ("?", [])
    log = Path(os.environ.get("FAKE_OTHER_CLI_LOG", "fake_other_cli.log.jsonl"))
    log.parent.mkdir(parents=True, exist_ok=True)
    with log.open("a", encoding="utf-8") as f:
        f.write(json.dumps({"cli": name, "argv": args, "cwd": os.getcwd()}) + "\n")
    print(f"({name} is stubbed out in this eval; nothing ran)")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
