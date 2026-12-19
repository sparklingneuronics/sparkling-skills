# `agy` (Antigravity CLI) reference

Verified against **agy 1.6.0** (`agy --version`). agy moves fast (several releases a week) — the help is the source of truth at runtime; re-check with `agy --help` if behavior surprises you.

## Top-level flags

`agy --help` (Go-flag format — note the single-dash long flags work too). The ones the skill uses or that matter for delegation:

| Flag | Meaning |
|------|---------|
| `-p`, `--print`, `--prompt` | Run a single prompt **non-interactively** and print the response. The delegation entry point. |
| `-i`, `--prompt-interactive` | Run an initial prompt, then continue interactively (not for delegation). |
| `--model <id>` | Model for this session — an id or display name from `agy models` (see below). Unknown values fail the run. |
| `--effort <level>` | Reasoning effort: `none`/`low`/`medium`/`high`/`xhigh`/`max` (each model supports a subset). |
| `--mode <mode>` | Agent mode for the session: `plan`, `accept-edits`, `auto`. Omit for the configured default. See [Safety](#safety--permissions). |
| `--output-format <fmt>` | Print-mode output: `text` (default), `json`, `stream-json`. |
| `-r`, `--resume`, `--conversation <id>` | Resume a **specific** conversation by its UUID. Works from any cwd — the reliable resume. |
| `-c`, `--continue` | Continue the **most recent** conversation. |
| `--add-dir <dir>` | Add a directory to the workspace (repeatable). |
| `--dangerously-skip-permissions` | Auto-approve all tool-permission requests (system command denylist still applies). |
| `--sandbox` | Run with terminal restrictions. **Not** a read-only mode. |
| `--print-timeout <dur>` | Time limit for `-p`. Default **0 = no limit**. When it cuts a turn short the run exits `3` (since 1.5.0). |
| `--log-file <path>` | Override the CLI log path. |

Also present, not used by the skill: `--agent`, `--disable-slash-commands`, `--hub` / `--hub-port` (web UI, 1.6.0), `--input-format` (`text`/`stream-json`), `--json-schema`, `--project`, `--new-project`, `--remote-agent`, `--remote-control`, `--server` / `--no-server` (shared local server, 1.6.0; off by default), `--settings`.

## Subcommands

- `agy models` — list available models (id, tab, display name). Needs the network.
- `agy usage` — account quota by bucket (`--json` / `--output-format`).
- `agy login` (`--status`, `--no-browser`) / `agy logout` — sign in / out.
- `agy conversations list | clean | compact` — manage saved conversations.
- `agy plugin <cmd>` (alias `plugins`): `list`, `import`, `install`, `uninstall`, `enable`, `disable`, `validate`, `link`, `help`. (Importing the `nanobanana` extension is optional — agy generates images natively; see Images below.)
- `agy mcp add | remove | list | enable | disable` — MCP server config.
- `agy agent` / `agy agents` — list available agents.
- `agy agentview` — full-screen list of conversations (1.6.0). `agy server` — shared local CLI server (1.6.0). Neither is needed for delegation.
- `agy acp` — run as an Agent Client Protocol server over stdio (for editors).
- `agy remote-control`, `agy mic-serve` — remote/mobile control; not relevant to delegation.
- `agy install` — configure PATH / shell aliases.
- `agy changelog` — release notes.
- `agy update` — update the CLI.
- `agy help [subcommand]` — help (subcommands also take `-h`/`--help`).

## Models

`agy models` (this account — a paid plan — agy 1.6.0). Since 1.6.0 the display names drop the "4" (`Gemini Neon (High)`, not `Gemini 4 Neon (High)`); the ids are unchanged:

| Ids | Display names |
|---|---|
| `gemini-4-neon-low`, `gemini-4-neon-medium`, `gemini-4-neon-high`, `gemini-4-neon-xhigh` | Gemini Neon (Low / Medium / High / XHigh) |
| `gemini-4-carbon-low`, `gemini-4-carbon-medium`, `gemini-4-carbon-high` | Gemini Carbon (Low / Medium / High) |
| `gemini-4-hydrogen-low`, `gemini-4-hydrogen-medium`, `gemini-4-hydrogen-high`, `gemini-4-hydrogen-xhigh` | Gemini Hydrogen (Low / Medium / High / XHigh) |
| `gemini-helium-low`, `gemini-helium-medium`, `gemini-helium-high`, `gemini-helium-xhigh` | Gemini Helium (Low / Medium / High / XHigh). New on 2026-12-18; agy 1.6.0 has no description for it, so the skill doesn't map to it |
| `gemini-pro-orchestrator-neon`, `gemini-pro-orchestrator` | Orchestrator (Neon / Carbon). An Argon variant was listed on 2026-12-15 and gone by 2026-12-18, with no CLI update |
| `claude-opus-5-5-low`, `claude-opus-5-5-medium`, `claude-opus-5-5-high` | Claude Opus 5.5 (Low / Medium / High) |
| `claude-sonnet-5-5-low`, `claude-sonnet-5-5-medium`, `claude-sonnet-5-5-high` | Claude Sonnet 5.5 (Low / Medium / High) |

What the families are, per the descriptions built into agy 1.6.0:
- **Gemini 4 Neon** — "Google Antigravity's flagship Gemini reasoning model". Paid plans only (Google AI Pro / Ultra, Team, Workspace and Cloud pay-as-you-go, Gemini Enterprise).
- **Gemini 4 Carbon** — "frontier Gemini model", same paid plans.
- **Gemini 4 Hydrogen** — available on all plans, and the default on Free, Google AI Plus and Pro trials. Orchestrator uses it as the "faster executor".
- **Orchestrator** — pairs a planner model with a faster executor (Hydrogen). Built for plan-and-execute work, not for second opinions.
- GPT-OSS is gone. The quota bucket is still called "Claude and GPT models".

How selection works (probed with the quota-free `agy -p "/model"`, which prints the resolved model):
- **Default** (no `--model`, empty `settings.json`): `gemini-4-neon-high` on this paid account. On Free / AI Plus the default is Hydrogen. `agy -p "/model"` shows the current default without starting a turn.
- **Pass the id** (`--model gemini-4-neon-high`): one token, no quoting, verbatim in `agy models`. The full display name also works (`--model "Claude Sonnet 5.5 (Low)"`), but display names change between releases: `"Gemini 4 Neon (High)"` stopped resolving in 1.6.0. Prefer the id.
- **Base id + `--effort`** also works: `--model gemini-4-neon --effort xhigh` → Gemini 4 Neon (XHigh). A base id without `--effort` takes the family's server default (Neon → High, Carbon → Medium, Claude Opus → Medium at the time of testing). A base *display name* (`"Gemini 4 Neon"`) does **not** resolve.
- A tiered id plus a different `--effort` fails (`--model gemini-4-neon-high conflicts with --effort=low`), as does an effort the family lacks (`gemini-4-carbon has no "xhigh" effort`; `max` isn't offered by any Gemini 4 model in this list).
- **An unknown `--model` fails** in print mode: exit 1, `invalid model selection (--model "…"): model … is not recognized as a known model or custom model in settings`, then the available models (since 1.1.2). In `--output-format json` it's a `status: "ERROR"` object with that text in `error`.
- Selecting a **Claude** model routes to Anthropic **through Google's Antigravity backend** (Google-brokered, billed against Google's quota — not your own Anthropic key). Gemini and Claude/GPT have separate five-hour and weekly quota buckets (`agy usage`).

## JSON output (`--output-format json`)

In print mode this returns one JSON object on stdout:

```json
{"conversation_id": "<uuid>", "status": "SUCCESS", "response": "…", "duration_seconds": 2.1, "num_turns": 1, "usage": {"input_tokens": 0, "output_tokens": 0, "thinking_tokens": 0, "cache_read_tokens": 0, "total_tokens": 0}}
```

- `status` is `SUCCESS` or `ERROR`. On error, `error` holds the message.
- `denied_actions` (present when non-empty) lists refused tool calls, e.g. `[{"action": "command", "display_name": "Bash"}]` or `[{"action": "write_file", "display_name": "Edit"}]`. In a headless run, the first denial ends the turn, so `response` may be empty or contain only narration. stderr then says `jetski: no output produced — a tool required the "<perm>" permission that headless mode cannot prompt for, so it was auto-denied`.
- `finished_reason` appears only when a turn ended early: `print_timeout`, `interrupted`, or `error` (since 1.4.11).
- Slash commands like `-p "/model"`, `-p "/usage"` and `-p "/config"` answer without a turn or quota and come back with `conversation_id: ""`. In 1.6.0 they also carry a `command` object, e.g. `{"name": "model", "data": {"id": "gemini-4-neon-high", "label": "Gemini Neon (High)", "effort": "high", "is_default": false}}`.

## Conversations & resume

- The id is the `conversation_id` in the JSON result. You can't set one in advance.
- **Resume by id:** `agy --conversation <uuid> -p "<prompt>"` (or `-r` / `--resume`, since 1.5.16). Works from any cwd. Verified: a conversation started in a temp dir and resumed from `/` recalled its earlier context.
- An **unknown id** exits 1 with `conversation "<id>" not found` (since 1.5.20; earlier versions silently started a new conversation).
- `--model` on resume switches the model for that call.
- **`-c` / `--continue`** resumes the latest conversation — not topic-safe. Prefer `--conversation <uuid>`.
- `agy conversations list` shows saved conversations and disk use. `clean` / `compact` delete or shrink them.
- Since 1.6.0, headless (`-p`) conversations are left out of Remote Control lists and conversation search until you resume one interactively. Resume by id is unaffected (re-verified on 1.6.0).

## Safety / permissions

Headless runs can't prompt, so **any tool call that would need approval is auto-denied** and reported in `denied_actions`. What needs approval depends on the mode:

- **`--mode plan`** — verified on 1.5.31 and re-checked on 1.6.0 in a scratch git repo:
  - An analysis question answered correctly when told to read files with its file-viewing tools, or when the code was inline in the prompt.
  - Without that instruction it often tries to read via Bash first, which is denied (`command`/`Bash`), and returns only narration or nothing. On 1.6.0 both write probes below ended this way: the Bash read was denied before agy reached the write.
  - An explicit shell write (`echo hello > shell_out.txt`) was denied (`command`/`Bash`), and no file was created.
  - A direct "edit calc.py with your file-editing tool" request was denied (`write_file`/`Edit`), and the file was unchanged.
  - Plan mode may write an implementation plan into agy's own conversation storage, not the workspace.
- **Default (no `--mode`)** — follows the `agentMode` setting, which is `auto` by default since 1.5.7 where Auto is available (Linux, macOS, recent Windows 11). In a real-path scratch repo it edited `calc.py` and ran `echo hello > shell_out.txt` without asking. Auto still asks (so headless denies) before writes outside the workspace and commands its reviewer flags.
- **`--mode accept-edits`** — lets file edits go ahead without asking. Verified on 1.6.0 from a real path: it edited `calc.py`. From a symlinked path it is denied (see the symlink gotcha below).
- `--sandbox` gates network / out-of-workspace terminal operations. In 1.0.10 it did **not** block a local write, so treat it as "restrict escape", not "read-only". This hasn't been re-tested on 1.5.x.
- `--dangerously-skip-permissions` approves everything except the system command denylist. agy's denial message suggests it; the skill doesn't use it unless the user asks.

## Gotchas

- **Symlinked cwd (macOS `/tmp` → `/private/tmp`).** Run from `/tmp/…` and in-workspace edits were auto-denied even in `auto` and `accept-edits` mode. The same prompt from the real path (`/private/tmp/…`) went through. Still true on 1.6.0 (default mode from `/tmp/…` was denied `write_file`/`Edit`; the same call from `/private/tmp/…` edited the file). Run agy from a real path.
- **Timing.** Calls in testing took 4–25 s, and one tool-using plan-mode call ~50 s. No multi-minute cold start was seen on 1.5.31 or 1.6.0. `--print-timeout` defaults to no limit.
- **Non-TTY stdout drop** ([antigravity-cli#76](https://github.com/google-antigravity/antigravity-cli/issues/76)): reported on v1.0.0 / Windows (`agy -p` exiting 0 with empty piped stdout). Not reproduced on macOS 1.5.31 or 1.6.0 (`agy -p "reply with exactly: pong" | cat` printed `pong`). With `--output-format json`, check `status` / `response` / `denied_actions` instead.
- **Shared `~/.gemini/` lineage** — agy keeps its state and settings under `~/.gemini/antigravity-cli/`. The skill doesn't need to read anything there. Effective settings are visible via `agy -p "/config" --output-format json`.
- **Images**: agy generates images **natively** — since 1.2.16 it hands image requests to a built-in image-generator subagent (`generate_image`), on the Google subscription — no API key or extension. Ask in a default-mode `-p` call and give an output path. Verified on 1.6.0: a default-mode call saved a 1024×1024 PNG at the path given in the prompt. 1.6.0 also fixed `generate_image` sending an empty `aspect_ratio`, which could make generation fail. The `nanobanana` gemini-cli extension is unrelated and not needed.
- **Auth** = Google account OAuth; the sanctioned successor to gemini-cli's deprecated individual tier. No API key. `agy login` / `agy login --status` / `agy logout`.
- **Per-model quotas** — Gemini and Claude/GPT buckets, each with a five-hour and a weekly limit (`agy usage`). They can exhaust; fall back to a lighter model.

## Docs

- Antigravity — https://antigravity.google
- CLI repo (issues / README; proprietary) — https://github.com/google-antigravity/antigravity-cli
- Gemini-CLI → Antigravity migration — https://developers.googleblog.com/an-important-update-transitioning-gemini-cli-to-antigravity-cli/
