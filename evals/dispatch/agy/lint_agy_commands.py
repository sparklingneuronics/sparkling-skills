#!/usr/bin/env python3
"""
lint_agy_commands.py — drift check for the `agy` (Antigravity CLI) skill.

Sibling of the codex/gemini lints, adapted for `agy`, whose `--help` is
**Go-flag** formatted ("Usage of agy:" + one `--flag   description` per line +
an "Available subcommands:" section) — a third layout after codex's clap and
gemini's yargs. Extracts every `agy …` command from the skill's markdown
(SKILL.md + references/flags.md) and validates each command's subcommand path
and flags against the *installed* agy CLI's own `--help`.

It also checks every model the skill documents — each `--model <x>` value in a
fenced agy command, and the backticked ids in the first column of the model
tables — against `agy models` (id or display-name column). Since agy 1.1.2 an
unknown `--model` fails the run, so a stale model string is a real break.

Guards the skill's #1 failure mode: CLI drift. agy moves fast — when it
renames/moves/removes a flag or retires a model, a documented command breaks.
This fails loudly instead — deterministically, no LLM. The flag check is
offline; the model check calls `agy models`, which needs the network.

Usage:
    python3 evals/dispatch/agy/lint_agy_commands.py              # lint the sibling skill
    python3 evals/dispatch/agy/lint_agy_commands.py --skill DIR
    python3 evals/dispatch/agy/lint_agy_commands.py --verbose

Exit codes:
    0  all documented commands are valid against the installed CLI
    1  at least one command uses an unknown subcommand, flag, or model (drift)
    2  could not validate (agy not on PATH, or `agy models` failed)

Cross-platform: pure Python 3 stdlib — runs on Windows, macOS, and Linux.
"""
from __future__ import annotations

import argparse
import re
import shlex
import shutil
import subprocess
import sys
from pathlib import Path

CLI = "agy"

# Known agy subcommand words, used to peel a subcommand chain out of a
# command's tokens.
SUBCOMMANDS = {
    "acp", "agent", "agents", "agentview", "changelog", "conversations", "help",
    "install", "login", "logout", "mcp", "mic-serve", "models", "plugin", "plugins",
    "remote-control", "server", "update", "usage",
}

# Flags that consume the following token as their value (so a value like a model
# string, conversation id, dir, or path is never mistaken for a subcommand).
VALUE_FLAGS = {
    "-p", "--print", "--prompt",
    "-i", "--prompt-interactive",
    "--model", "--effort", "--mode",
    "--conversation", "-r", "--resume",
    "--output-format", "--input-format", "--json-schema",
    "--agent", "--project", "--settings",
    "--add-dir", "--print-timeout", "--log-file", "--hub-port",
}

# Flags every command accepts; never treat these as drift. (`--version` works
# even though it isn't printed in the top-level help.)
ALWAYS_OK = {"-h", "--help", "-v", "--version"}

SPLIT_OPERATORS = re.compile(r"\|\||&&|[|;]")  # pipe / and / semicolon / or

# Markers that identify real help output (agy: "Usage of agy:" + "Available
# subcommands:"). Used to tell a valid subcommand path from an error.
HELP_MARKERS = ("Usage", "subcommand")


def parse_help_flags(help_text: str) -> set[str]:
    """Extract flag tokens (-x / --xyz) from the option lines of a --help dump.
    Works across clap (codex), yargs (gemini), and Go-flag (agy) layouts: in all
    three, option lines start (after indent) with a dash-flag, and the flags sit
    before the first 2-space gap / `<` / `[`."""
    flags: set[str] = set()
    for line in help_text.splitlines():
        stripped = line.strip()
        if not stripped.startswith("-"):
            continue
        if stripped.startswith("- "):  # a "possible values" bullet, not an option
            continue
        head = re.split(r"\s{2,}|<|\[", stripped, maxsplit=1)[0]
        for tok in re.findall(r"-{1,2}[A-Za-z][\w-]*", head):
            flags.add(tok)
    return flags


def get_help_flags(chain: tuple[str, ...], cache: dict) -> set[str] | None:
    """Valid flag set for `agy <chain>`, or None if that subcommand path is
    unknown to the installed CLI."""
    if chain in cache:
        return cache[chain]
    try:
        proc = subprocess.run(
            [CLI, *chain, "--help"],
            capture_output=True, text=True, timeout=30,
        )
    except Exception:
        cache[chain] = None
        return None
    text = (proc.stdout or "") + "\n" + (proc.stderr or "")
    # An invalid subcommand path makes the CLI error instead of printing help.
    if proc.returncode != 0 and not any(m in text for m in HELP_MARKERS):
        cache[chain] = None
        return None
    flags = parse_help_flags(text)
    cache[chain] = flags
    return flags


def split_command(command: str) -> tuple[tuple[str, ...], list[str]]:
    """Split an `agy …` command into (subcommand_chain, flags_used)."""
    try:
        tokens = shlex.split(command)
    except ValueError:
        tokens = command.split()
    tokens = tokens[1:]  # drop leading "agy"
    chain: list[str] = []
    flags: list[str] = []
    expect_value = False
    for tok in tokens:
        if expect_value:
            expect_value = False
            continue
        if tok == "--":
            continue
        if tok.startswith("-") and tok != "-":
            flag = tok.split("=", 1)[0]
            flags.append(flag)
            if flag in VALUE_FLAGS and "=" not in tok:
                expect_value = True
        elif tok in SUBCOMMANDS:
            chain.append(tok)
        # else: positional / value / placeholder -> ignore
    return tuple(chain), flags


def extract_commands(md: str) -> list[tuple[int, str]]:
    """(line_number, command) for every agy invocation in a fenced code block.
    Skips blocks that are clearly captured --help output."""
    out: list[tuple[int, str]] = []
    in_block = False
    block: list[tuple[int, str]] = []
    for i, line in enumerate(md.splitlines(), start=1):
        if line.lstrip().startswith("```"):
            if in_block:
                text = "\n".join(t for _, t in block)
                if not any(m in text for m in ("Usage of", "Available subcommands")):
                    out.extend(scan_block(block))
                block = []
            in_block = not in_block
            continue
        if in_block:
            block.append((i, line))
    return out


def scan_block(block: list[tuple[int, str]]) -> list[tuple[int, str]]:
    """Find agy invocations in a code block, joining `\\`-continued lines and
    splitting on shell operators so `… | agy …` and `… && agy …` count."""
    merged: list[tuple[int, str]] = []
    buf, buf_line = "", None
    for ln, text in block:
        if buf_line is None:
            buf_line = ln
        if text.rstrip().endswith("\\"):
            buf += text.rstrip()[:-1] + " "
        else:
            merged.append((buf_line, buf + text))
            buf, buf_line = "", None
    if buf:
        merged.append((buf_line or 0, buf))

    found: list[tuple[int, str]] = []
    for ln, text in merged:
        for seg in SPLIT_OPERATORS.split(text):
            seg = seg.strip()
            if re.match(rf"^{CLI}(\s|$)", seg):
                found.append((ln, seg))
    return found


def fetch_models() -> set[str] | None:
    """Every id and display name `agy models` prints (one `id<TAB>name` per
    line), or None if the call fails (it needs the network)."""
    try:
        proc = subprocess.run([CLI, "models"], capture_output=True, text=True,
                              timeout=120)
    except Exception:
        return None
    if proc.returncode != 0:
        return None
    names = {col.strip() for line in proc.stdout.splitlines() if "\t" in line
             for col in line.split("\t") if col.strip()}
    return names or None


def is_placeholder(value: str) -> bool:
    return value.startswith("<") or value.startswith("-") or not value


def documented_models(md: str) -> list[tuple[int, str]]:
    """(line_number, model) for every `--model` value in a fenced agy command,
    plus backticked ids in the first column of a table whose header's first
    cell mentions a model or id."""
    found: list[tuple[int, str]] = []
    for ln, command in extract_commands(md):
        try:
            tokens = shlex.split(command)
        except ValueError:
            tokens = command.split()
        for i, tok in enumerate(tokens):
            if tok == "--model" and i + 1 < len(tokens):
                found.append((ln, tokens[i + 1]))
            elif tok.startswith("--model="):
                found.append((ln, tok.split("=", 1)[1]))
    in_table = model_table = False
    for ln, line in enumerate(md.splitlines(), start=1):
        if not line.lstrip().startswith("|"):
            in_table = False
            continue
        first = line.strip().strip("|").split("|")[0]
        if not in_table:  # header row
            in_table = True
            model_table = bool(re.search(r"model|\bids?\b", first, re.I))
            continue
        if model_table and not re.fullmatch(r"[\s:-]*", first):
            found.extend((ln, m) for m in re.findall(r"`([^`]+)`", first))
    return [(ln, m) for ln, m in found if not is_placeholder(m)]


def inline_model_ids(md: str) -> list[tuple[int, str]]:
    """(line_number, model) for model ids written inline in backticks, e.g.
    `--model gemini-4-neon-high` or `claude-opus-5-5-high`. Used for the slash
    commands, which pin models in prose rather than in fenced blocks (that is
    how /gemini broke unnoticed when agy retired its 3.x models)."""
    found: list[tuple[int, str]] = []
    for ln, line in enumerate(md.splitlines(), start=1):
        for span in re.findall(r"`([^`]+)`", line):
            m = re.fullmatch(r'(?:--model[ =])?"?([^"]+?)"?', span.strip())
            value = m.group(1) if m else ""
            if span.strip().startswith("--model") or re.fullmatch(
                    r"(gemini|claude)-[a-z0-9-]+", value):
                found.append((ln, value))
    return [(ln, m) for ln, m in found if not is_placeholder(m)]


def lint_models(path: Path, known: set[str], verbose: bool,
                inline: bool = False) -> tuple[int, list[str]]:
    problems: list[str] = []
    md = path.read_text(encoding="utf-8")
    models = inline_model_ids(md) if inline else documented_models(md)
    for ln, model in models:
        loc = f"{path.name}:{ln}"
        if model not in known:
            problems.append(f"{loc}: model `{model}` is not in `{CLI} models`")
        elif verbose:
            print(f"  ok  {loc}: model {model}")
    return len(models), problems


def lint_file(path: Path, cache: dict, verbose: bool) -> list[str]:
    problems: list[str] = []
    for ln, command in extract_commands(path.read_text(encoding="utf-8")):
        chain, flags = split_command(command)
        valid = get_help_flags(chain, cache)
        loc = f"{path.name}:{ln}"
        if valid is None:
            problems.append(
                f"{loc}: unknown subcommand path `{CLI} {' '.join(chain)}`\n"
                f"        {command}"
            )
            continue
        unknown = [f for f in flags if f not in valid and f not in ALWAYS_OK]
        if unknown:
            problems.append(
                f"{loc}: `{CLI} {' '.join(chain) or '(top-level)'}` rejects "
                f"{', '.join(unknown)}\n        {command}"
            )
        elif verbose:
            shown = " ".join(chain) or "(top-level)"
            print(f"  ok  {loc}: {CLI} {shown}  flags=[{', '.join(flags)}]")
    return problems


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    here = Path(__file__).resolve().parent
    ap.add_argument("--skill", type=Path, default=here.parents[2] / "plugins" / "dispatch" / "skills" / "agy",
                    help="skill directory (default: plugins/dispatch/skills/agy)")
    ap.add_argument("--verbose", action="store_true",
                    help="print every command checked, not just failures")
    args = ap.parse_args()

    if shutil.which(CLI) is None:
        print(f"{CLI} not on PATH — cannot validate. Install {CLI} (or run this "
              "where it is available) and retry.", file=sys.stderr)
        return 2

    version = subprocess.run([CLI, "--version"], capture_output=True,
                             text=True).stdout.strip() or "?"
    print(f"Linting `{args.skill.name}` skill commands against {CLI} {version}\n")

    targets = [args.skill / "SKILL.md", args.skill / "references" / "flags.md"]
    missing = [p for p in targets if not p.exists()]
    if missing:
        for p in missing:
            print(f"✗ required lint target missing: {p}", file=sys.stderr)
        return 1
    known_models = fetch_models()
    if known_models is None:
        print(f"couldn't check models: `{CLI} models` failed (it needs the "
              "network and a signed-in account). Retry when online.",
              file=sys.stderr)
        return 2

    cache: dict = {}
    all_problems: list[str] = []
    checked = models_checked = 0
    for path in targets:
        checked += len(extract_commands(path.read_text(encoding="utf-8")))
        all_problems.extend(lint_file(path, cache, args.verbose))
        n, problems = lint_models(path, known_models, args.verbose)
        models_checked += n
        all_problems.extend(problems)
    # The /agy and /gemini commands name models inline; check those too.
    commands_dir = args.skill.parents[1] / "commands"
    for name in ("agy.md", "gemini.md"):
        path = commands_dir / name
        if path.exists():
            n, problems = lint_models(path, known_models, args.verbose, inline=True)
            models_checked += n
            all_problems.extend(problems)

    if checked == 0:
        print(f"✗ zero {CLI} commands extracted — lint coverage is empty",
              file=sys.stderr)
        return 1

    print()
    if all_problems:
        print(f"✗ {len(all_problems)} issue(s) across {checked} command(s):\n")
        for p in all_problems:
            print(f"  ✗ {p}")
        print("\nRefresh `references/flags.md` against the new CLI (and "
              f"`{CLI} models`), fix the entries above, and re-run.")
        return 1

    print(f"✓ all {checked} documented {CLI} commands and {models_checked} "
          f"model references are valid against {CLI} {version}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
