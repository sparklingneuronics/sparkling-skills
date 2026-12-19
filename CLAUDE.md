# sparkling-skills — maintainer notes

This repo is a **Claude Code marketplace** (`sparkling-skills`) that hosts plugins. Each plugin
is a purpose-grouped set of skills under `plugins/<name>/`. The plugins are:

- **`dispatch`** — delegate a task to an external AI CLI: `/codex` (OpenAI Codex) and `/agy`
  (Google Antigravity — multi-model: Gemini and Claude). `/gemini` is an alias that routes
  to `agy`.
- **`collaboration`** — portable Git-based agent handover and new-session recovery. Does not invoke external agents or depend on dispatch.

> **Gemini was retired (2026-06).** Google deprecated gemini-cli's free individual tier
> (`IneligibleTierError` → "migrate to Antigravity"), so the `gemini` skill was replaced by `agy`,
> which signs in with a free Google account and runs Gemini *and* Claude models. The
> `/gemini` command still works — it routes through `agy` on a Gemini model.

## Layout
- `.claude-plugin/marketplace.json` — the marketplace catalog (lists each plugin).
- `plugins/<name>/.claude-plugin/plugin.json` — that plugin's manifest (metadata; skills
  auto-load from its `skills/`).
- `plugins/dispatch/skills/codex/`, `plugins/dispatch/skills/agy/` — each has `SKILL.md` and
  `references/flags.md`. Each skill is also its own slash command (`/dispatch:codex`,
  `/dispatch:agy`). `plugins/dispatch/commands/` holds only `gemini.md` (the `/gemini` alias). **Never add
  a command with the same name as a skill**: the command shadows it and `SKILL.md` never loads.
- `plugins/collaboration/skills/agent-handover/` — canonical portable skill, references and manual behavioral acceptance cases. See `plugins/collaboration/README.md`.
- `evals/dispatch/codex/`, `evals/dispatch/agy/` — the dispatch skills' evals (lints, probes,
  trigger cases). **Keep `.py` and other non-doc files out of `plugins/`**: the Claude plugin
  directory accepts only Markdown, text, JSON, YAML and images there from unverified orgs.
- `docs/PUBLISHING.md` — how to publish/update the marketplace. **Read before releasing.**
- `CHANGELOG.md` — version history by plugin; record CLI versions actually verified when applicable.

## Conventions (please follow)
- **Cross-platform.** Shipped skills must run on Windows/macOS/Linux. **No bash `.sh`** inside a
  skill — keep it pure markdown (Claude builds commands per-platform). Use **Python 3 stdlib**
  for dev tooling (e.g. the eval lints).
- **Run the eval lints before committing skill changes** — all must print "all N … valid/hold":
  - `python3 evals/dispatch/codex/lint_codex_commands.py`
  - `python3 evals/dispatch/agy/lint_agy_commands.py`
  - `python3 evals/dispatch/codex/probe_codex_capabilities.py` — free
    tier; catches *semantic* drift the lints can't see (flags that exist but can't be
    combined, value sets that gained a variant).
- **For collaboration changes**, run the marketplace/plugin validation and exercise the relevant cases in `plugins/collaboration/skills/agent-handover/evals/README.md`. Do not claim host compatibility based on static review alone. Keep the skill vendor-neutral; no automatic external CLI execution.
- **The real plugin path is only tested end to end** (`claude -p … --plugin-dir plugins/dispatch`
  against the real CLIs): the behavior probe injects `SKILL.md` directly and can't see loading
  problems such as command shadowing.
- **Two heavier codex evals are opt-in**, not pre-commit — see
  `evals/dispatch/codex/README.md`: `probe_codex_capabilities.py
  --matrix` (paid; regenerates the model×effort table in `flags.md`) and
  `probe_skill_behavior.py` (runs the skill against a fake `codex` and asserts on the
  argv it builds — no codex usage; run it whenever routing or sandbox rules change).
- **Keep codex ↔ agy in lockstep where they overlap.** Shared core: topic-aware sessions, the
  delta "bridge", peer-evaluation, explicit-naming, optimistic pre-flight. But they differ by CLI,
  deliberately — codex has a read-only sandbox; **agy is agentic (its default mode edits and
  runs commands; `--mode plan` is the read-only path) and multi-model**. Both generate images — codex's built-in imagegen, agy's
  native `generate_image` on the Google subscription. Don't blindly mirror.
- **Explicit-naming triggers.** Each skill fires only when its tool is named — codex; or agy /
  antigravity / gemini (all three route to agy). Keeps precision high. Descriptions are
  deliberately "pushy" to combat under-triggering; the `/codex` and `/agy` slash commands give a
  deterministic path.
- **Verify CLI/API facts against the live CLI or source — don't assume.** This repo has been
  bitten by stale/changed CLI facts (codex `web_search` enablement; gemini's deprecated tier;
  agy's cache-file session ids, its read-only mode arriving, and its model
  lineup turning over so that `/gemini` failed outright). When in doubt, run `<cli> --help` or
  read the CLI's source.

## Verified against
codex-cli **0.179.0**, agy (Antigravity) **1.6.0**. Re-verify and re-stamp `references/flags.md`
when bumping support (see the checklist in `evals/dispatch/<skill>/README.md`). Both CLIs move
fast, and **model lineups change without a CLI upgrade** (codex downloads its catalog; agy's list
depends on the account). The pre-commit checks catch this: the agy lint checks every documented
model against `agy models`, and the free codex probe checks the `flags.md` model table against
`codex debug models`. Evals 3 and 4 are codex-only so far; see `evals/dispatch/agy/README.md`.

## Claude Code plugin/marketplace docs
- Plugins — https://code.claude.com/docs/en/plugins
- Marketplaces — https://code.claude.com/docs/en/plugin-marketplaces
- Discover / install — https://code.claude.com/docs/en/discover-plugins
- Reference — https://code.claude.com/docs/en/plugins-reference
