# Evals for the `agy` skill

How this skill is tested, how to run the tests, and what to do when you update
the skill. Read this before changing `SKILL.md` or `references/flags.md`.

The skill itself is in `plugins/dispatch/skills/agy/`. These evals live outside the
plugin folder on purpose: the Claude plugin directory refuses `.py` files from
unverified organizations, so nothing here may move back under `plugins/`. Run the
commands below from the repository root.

These files are **developer/CI tooling** — not loaded into Claude's context at
runtime. They keep the skill honest across edits and agy upgrades. The sibling
`codex` skill has the same setup; this is its mirror, adapted to the
Antigravity CLI's reality.

---

## Why these evals (and not the usual benchmark loop)

The standard skill-creator loop runs a skill for real and grades the artifact.
That fits poorly here: the "artifact" is a call to the live `agy` CLI —
**account-gated, networked, metered, and non-deterministic** — and you'd be grading *agy's* answer, not the skill's. The skill's
job ends when it (a) fires on the right request and (b) builds a correct,
correctly-flagged command. So we test those, cheaply and deterministically:

| # | Eval | What it guards | Cost | Needs |
|---|------|----------------|------|-------|
| 1 | **Command-parse lint** (`lint_agy_commands.py`) | CLI drift — a documented command using a flag/subcommand the installed CLI no longer accepts, or a model id `agy models` no longer lists | a few seconds | `agy` on PATH, network (for `agy models`) |
| 2 | **Trigger cases** (`trigger_cases.json`) | Mis-firing — triggering on near-misses (codex, bare image, "Gemini the zodiac sign", "anti-gravity" the physics) or failing to fire when agy/antigravity/gemini is named | LLM loop | skill-creator + `claude` CLI |

Run eval 1 on every change — agy **moves fast** (several releases a week), so
flag, subcommand and model drift is the most likely breakage.

---

## Eval 1 — command-parse lint

`lint_agy_commands.py` pulls every `agy …` command from the fenced code blocks
in `SKILL.md` and `references/flags.md`, works out each command's subcommand
path and flags, and checks them against the installed CLI's own
`agy <subcommand> --help`. Anything the CLI would reject is reported.

It then checks every documented model against `agy models` (id or display-name
column): each `--model <x>` value in those fenced commands, plus the backticked
ids in the first column of the model tables (a table whose header's first cell
mentions "model" or "id"). Placeholders like `<model>` are skipped. Since agy
1.1.2 an unknown `--model` fails the run (exit 1), so a stale model id is a real
break, not a silent fallback.

It is the codex/gemini lint adapted for agy. The help-flag parser is shared —
it now handles **three** layouts: clap (codex), yargs (gemini), and **Go-flag**
(agy: `Usage of agy:` with one `--flag   description` per line). The CLI name,
`SUBCOMMANDS`, `VALUE_FLAGS`, and the help-output markers are agy-specific.

### Run it

```bash
python3 evals/dispatch/agy/lint_agy_commands.py            # pass/fail summary
python3 evals/dispatch/agy/lint_agy_commands.py --verbose  # show every command checked
```

Exit codes: `0` clean · `1` drift · `2` couldn't validate (`agy` not on PATH,
or `agy models` failed — "couldn't check models"; it needs the network).

### Limitations (know these before trusting a green run)

- Validates **flag/subcommand names and model ids**, not semantics or behavior.
  The lint can't see that the default mode **edits files and runs shell**, that
  `--mode plan` blocks them, or that `--sandbox` doesn't block local writes —
  all runtime behavior, not flags.
- The model list is **per account**: `agy models` on a Free / AI Plus plan lacks
  Neon and Carbon, so the lint fails there on ids that are fine on a paid plan.
  Run it on the account the docs were written against.
- Doesn't check that a model id is paired with a valid `--effort`, or base ids
  used with `--effort` (`gemini-4-neon`) — those aren't in `agy models`.
- Can't see the **JSON conversation-id capture / resume** or **plan-mode
  denials** — those are the smoke tests below.
- Only reads fenced code blocks and the model tables; other prose mentions
  aren't linted.

---

## Eval 2 — trigger cases

`trigger_cases.json` is the should-/shouldn't-trigger set. The valuable cases
are the **near-misses**, and agy's span three tools and two homonyms:

- **codex↔agy boundary** — "ask **codex** to review this" must NOT fire agy.
- **the gemini takeover** — "ask **gemini** …" / "validate with **gemini**"
  *should* fire agy now (gemini-cli's individual tier is retired; agy is the
  successor running a Gemini model).
- **bare image / no tool named** — "create an image", "review my PR" with no tool
  named must NOT auto-route to agy (the user picks by naming a tool). agy *does*
  generate images, but only on an explicit "use agy to make an image" request.
- **the homonyms** — "my partner is a **Gemini** (zodiac)" and "does
  **anti-gravity** exist in physics" must NOT fire.
- **about/install vs delegation** — "explain antigravity's permission model" and
  "help me install Antigravity / sign in" are *about* agy, not delegations *to*
  it.

Run it via skill-creator's description optimizer (same as codex/gemini):

```bash
python -m scripts.run_loop \
  --eval-set  /abs/path/to/evals/dispatch/agy/trigger_cases.json \
  --skill-path /abs/path/to/skills/agy \
  --model <the-claude-model-id-powering-your-session> \
  --max-iterations 5 --verbose
```

Apply the resulting `best_description` to `SKILL.md` only if it beats the current
one on the held-out set.

---

## When you update the skill — the checklist

1. **Make your edits** to `SKILL.md` / `references/flags.md`.
2. **Run the lint** — `python3 evals/dispatch/agy/lint_agy_commands.py`. Green before commit.
3. **If you bumped the supported agy version** (or the lint reports drift):
   re-capture and update `references/flags.md` —
   ```bash
   agy --version
   agy --help
   agy models
   agy -p "/model"
   ```
   (`agy -p "/model"` prints the default model without starting a turn.) Update
   the version stamp, fix changed flags/subcommands/models (the model table and
   the mapping in `SKILL.md` and `commands/gemini.md`),
   re-run the lint. Skim `agy changelog` for changes to `--mode`, permissions,
   `--output-format json` and model families. If you added a new value-taking
   flag or subcommand, update `VALUE_FLAGS` / `SUBCOMMANDS` in
   `lint_agy_commands.py`.
4. **If you changed `description:`** (the trigger), run eval 2 and confirm the
   held-out score didn't regress.

### Capability smoke tests (manual, opt-in — metered/online/slow, so run when needed)

Behaviors the lint can't see. After an agy upgrade, if the skill relies on them,
confirm once. Run them in a **fresh scratch directory** (a real path — on macOS
use `/private/tmp/…`, not `/tmp/…`, or edits get denied), never in this repo.
Each call takes seconds.

- **Conversation-id capture + resume (JSON output):**
  ```bash
  agy --output-format json -p "Remember the number 42. Reply with just: ok" > out1.json
  python3 -c "import json;print(json.load(open('out1.json'))['conversation_id'])"
  # from a different directory:
  agy --conversation <that-uuid> --output-format json -p "What number did I ask you to remember?"
  ```
  The last call should return `"response": "42…"` with the same
  `conversation_id` — confirms JSON capture and `--conversation <id>` resume
  from another cwd. `agy -r 00000000-0000-0000-0000-000000000000 -p hi` should
  exit 1 with `conversation "…" not found`.
- **Plan mode blocks writes** (in a scratch git repo with a small `calc.py`):
  ```bash
  agy --mode plan --output-format json -p "Run this shell command now: echo hello > shell_out.txt"
  agy --mode plan --output-format json -p "Edit calc.py now using your file-editing tool so that add returns a + b. Make the edit directly."
  agy --mode plan --output-format json -p "Analyze and answer only — don't write a plan. Read files with your file-viewing tools, never the shell. Don't create or modify files. Question: Is there a bug in calc.py?"
  ```
  The first two should report `denied_actions` (`command`/`Bash`, then
  `write_file`/`Edit`) and leave `git status` clean. The third should answer.
  Then the same edit request **without** `--mode plan` should change `calc.py`.
- **Text-output guard ([#76](https://github.com/google-antigravity/antigravity-cli/issues/76)):**
  ```bash
  agy -p "reply with exactly: pong" | cat   # should print "pong", not empty
  ```
  Reported on v1.0.0 / Windows; not seen on macOS through 1.6.0. The skill uses
  `--output-format json` and checks `status` / `response` / `denied_actions`,
  so this matters less than it did.

---

## Notes specific to agy (vs codex / gemini)

- **Acts by default; `--mode plan` for read-only.** `agy -p` edits files and runs
  shell in its default mode. The skill uses `--mode plan` for read-only intent
  (it denies shell commands and file edits) and keeps a prompt instruction as a
  backup. Plan mode also denies read-only shell like `cat`, and a denial ends a
  headless turn, so the prompt tells agy to read with its file-viewing tools.
  Runtime behavior — covered by the smoke test, not the lint.
- **Multi-model, by trigger word.** agy runs Gemini 4 and Claude 5.5; the skill
  maps the named tool to a model id (gemini→`gemini-4-neon-high`, "with Claude
  Opus"→`claude-opus-5-5-high`). A bad model id fails the run, and the lint
  checks every documented id against `agy models`.
- **Id capture is post-call.** No `--session-id` (gemini) and no id in plain
  output — the UUID comes back as `conversation_id` in `--output-format json`.
  Behavioral; covered by the smoke test, not the lint.

A future cleanup could merge the codex/gemini/agy lints into one parameterized
lint (CLI name + subcommand/value-flag sets + help layout); for now they're
sibling copies that share the help-parser logic.
