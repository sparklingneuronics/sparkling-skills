# Changelog

Notable changes to plugins in this marketplace. For `dispatch`, version numbers are the `version` in
`plugins/dispatch/.claude-plugin/plugin.json`, which is what decides whether existing users get an
update (see [docs/PUBLISHING.md](docs/PUBLISHING.md)). The format follows
[Keep a Changelog](https://keepachangelog.com/en/1.1.0/).

Each released dispatch entry lists the CLI versions the skills were verified against.

## collaboration — [Unreleased] (proposed 0.1.0)

- Add portable `agent-handover` skill for Git-based cross-agent coordination, project recovery, bounded task ownership, checkpoints, and explicit verification handoff.
- Add a handover template, new-chat bootstrap and short local-agent prompts, plus manual behavioral acceptance cases.
- Register the independent collaboration plugin. Dispatch is unchanged. Live host validation pending.

## dispatch

## [1.5.0] - 2026-12-18

Verified against codex-cli 0.179.0 and agy 1.6.0, including end-to-end runs of both skills
through the local plugin (`claude -p --plugin-dir`) against the real CLIs.

### Fixed
- The full skill instructions never loaded. `commands/codex.md` and `commands/agy.md` had the
  same names as the skills (`dispatch:codex`, `dispatch:agy`), and a command shadows a skill of
  the same name. So `/codex`, `/agy` and plain-language requests like "ask codex" gave Claude
  only the short command text, and Claude improvised the CLI calls. Both command files are
  removed; each skill now answers its own slash command. `/gemini` stays a command and now
  names the skill as `dispatch:agy` (the bare name `agy` failed with "Unknown skill").
- codex: `exec fork` does **not** inherit the parent thread's sandbox, as the skill said. On
  0.179.0 a fork of a read-only thread ran under the user's configured sandbox
  (`workspace-write`) and wrote a file. The skill now passes `-c sandbox_mode="read-only"` on
  forks (`-s` is still rejected there).
- agy: the skill description now excludes questions about agy itself (installing, signing in,
  how it works). The trigger eval showed "help me install Antigravity and sign in" firing the
  skill 6 times out of 6.
- agy: `/gemini` and every named-model route failed. agy retired the Gemini 3.x, Claude 4.6 and
  GPT-OSS models, and since 1.1.2 an unknown `--model` exits 1 instead of falling back to the
  default. The skill now uses current ids from `agy models`: `gemini-4-neon-high` for "gemini"
  (`gemini-4-hydrogen-medium` for a quick check or on Free plans), `claude-opus-5-5-high` and
  `claude-sonnet-5-5-medium` for the Claude routes. Plain "ask agy" still omits `--model`. A GPT
  request now gets told there's no GPT model left.
- agy: conversation ids were read from `~/.gemini/antigravity-cli/cache/last_conversations.json`,
  which agy no longer updates. The skill now runs with `--output-format json` and takes
  `conversation_id` from the result, so it reads nothing under `~/.gemini/`.

### Changed
- agy: read-only requests (second opinions, review, analysis) run with `--mode plan`. In testing
  it refused both shell commands and file edits and reported them in `denied_actions`. Plan mode
  also refuses shell reads such as `cat`, so the prompt tells agy to read files with its
  file-viewing tools. Write tasks and images still use the default mode.
- agy: reference refreshed for 1.6.0 (display names dropped the "4", e.g. `Gemini Neon (High)`,
  so the skill passes ids; the ids are unchanged), and for 1.5.x: `--effort`, `--mode`, `-r`/`--resume`, JSON output fields,
  `--print-timeout` now defaulting to no limit, and the `conversations`, `usage` and `login`
  subcommands. The "2–3 minute cold start" warning is gone; calls took 4–50 s.
- codex: the reference lists `gpt-6.3-astra` as codex's default model (checked with
  `--ignore-user-config`), adds `gpt-6.2-sol` and `gpt-6.2-astra`, and relabels `gpt-6.1-sol` as
  previous generation. The skill still doesn't pin a model, so routine calls are unaffected.
  Effort probe for the three new models: `low` through `max` and `ultra` work, `none` and
  `minimal` don't. `gpt-5.6-sol` and `gpt-5.6-terra` are now hidden and retire on 2026-12-23.
- codex: reference refreshed for 0.179.0: `-c` is deprecated for all but legacy keys (the ones
  the skill uses still work), an unknown `-c` key is now an error, `codex apply` and
  `codex cloud` are gone, `exec review` rejects `--output-schema`, `--json` items carry a
  `phase`, and `exec resume` keeps the thread's saved model and effort.
- codex: `--trust` is listed with the danger flags. It saves trust for the project, including
  MCP commands outside the sandbox, and persists even with `--ephemeral`.

### Added
- `plugins/dispatch/README.md`. The plugin directory requires a README inside the plugin folder.
- agy lint: checks every documented model (SKILL.md, flags.md and the `/gemini` command)
  against `agy models`.
- codex capability probe: two free checks that fail when `codex debug models` lists a model that
  `flags.md` doesn't, or when `flags.md` marks an outdated model as the default. Codex downloads
  its model catalog, so the lineup can change without a CLI upgrade. The paid matrix probe takes
  `--models a,b` to test only new models.
- codex behavior probe: no-op `agy` and `gemini` stubs on PATH. Before, the "ask gemini" scenario
  could run the real agy CLI.

## [1.4.1] - 2026-12-15

Skill docs still verified against codex-cli 0.165.0 and agy 1.0.10. The lints and the codex
capability probe also pass against codex-cli 0.173.0 and agy 1.5.23, but neither CLI's full
surface has been re-verified at those versions.

### Changed
- The evals moved out of the plugin to `evals/dispatch/codex/` and `evals/dispatch/agy/`. The
  Claude plugin directory refuses `.py` files from unverified organizations, and this blocked
  1.4.0. Installed plugins now contain only Markdown and JSON.
- The skill docs no longer name credential env vars or files (`OPENAI_API_KEY`,
  `oauth_creds.json`) and no longer list codex's `--remote-auth-token-env` flag, which the skill
  never uses. The directory refused 1.4.0 with "May use a credential from the user's machine".
  Both skills now say plainly that they never read, print, or pass credentials.

## [1.4.0] - 2026-10-29

Verified against codex-cli 0.165.0 and agy 1.0.10.

### Changed
- codex: the reference now lists `gpt-6.1-sol` as codex's default model (it was `gpt-6-astra`).
  The skill doesn't pin a model, so routine calls are unaffected.
- codex: model table refreshed. New: `gpt-6.1-sol`, `gpt-6.1-terra`, `gpt-6-sol`, `gpt-6-luna`.
  `gpt-5.5` and `gpt-5.4-mini` are now rejected on ChatGPT sign-in.
- codex: reasoning-effort table regenerated from a live probe of every model. `max` and `ultra`
  work on every current model, `none` is rejected by `gpt-6.1-sol` and `gpt-6-astra`, and
  `minimal` fails everywhere.
- codex: cheap-model examples use `gpt-6-luna` instead of `gpt-5.6-luna`.
- codex: transparent image backgrounds now work, so the skill asks for one directly instead of
  suggesting a workaround.

### Added
- codex: `--worktree`, documented as opt-in for write tasks. Codex works in a new git worktree
  checked out from the last commit, so it doesn't see uncommitted changes, and the worktree is
  left behind afterwards.
- codex: reference entries for `--cyber-access-program`, `--no-daemon` and `migrate-nfs-db`.

### Removed
- codex: `codex mcp-server` from the reference. The CLI removed it in 0.154.0.

## [1.3.0] - 2026-09-08

Verified against codex-cli 0.153.4 and agy 1.0.10.
([PR #1](https://github.com/sparklingneuronics/sparkling-skills/pull/1))

### Changed
- codex: routine calls no longer pin a model or reasoning effort, so codex uses whatever the
  user's install considers current. The `/codex` command had its own "default to gpt-5.5"
  instruction; that's gone too.
- codex: `--approve-for-me` is now treated like `danger-full-access` (explicit permission only).
  It auto-approves escalations outside the workspace, so it is more permissive than
  `workspace-write`, and it can't be combined with `--sandbox`.
- codex: reference updated for 0.153.4: `gpt-6-astra` as the default, a per-model effort table,
  web search's `indexed` mode, `-a` without `untrusted`, and `workspace-write` also covering
  `/tmp` and `$TMPDIR`.

### Fixed
- codex: a write blocked by the sandbox still exits 0, so error handling no longer treats exit 0
  as proof that an edit happened.
- codex: documented that top-level `codex fork` is the interactive picker and `codex exec fork`
  is the scriptable one.

### Added
- codex evals: a capability probe (free invariant checks plus an opt-in, paid model × effort
  sweep) and a behavior probe that runs the skill against a fake `codex` and checks the commands
  it builds.
- codex evals: the lint now catches unknown subcommands. Before, they passed because codex
  prints the parent command's help.

## [1.2.0] - 2026-07-11

Verified against codex-cli 0.144.1 and agy 1.0.10.

### Changed
- codex: updated for codex-cli 0.144.1 and the GPT-5.6 models. The skill's default model became
  `gpt-5.6-terra` (was `gpt-5.5`), with `gpt-5.6-luna` added. `gpt-5.6-sol` and bare `gpt-5.6`
  were noted as not yet available on ChatGPT sign-in. Added the `max` effort level, and `--search`
  is documented as a top-level flag (it was TUI-only).
- agy: skill description shortened from 1219 to 993 characters to fit the 1024-character limit
  in the agentskills.io spec. All trigger phrases kept.

### Added
- Discovery keywords in `plugin.json`.

## [1.1.0] - 2026-06-23

First public release. Verified against codex-cli 0.141.0 and agy 1.0.10.

- The `dispatch` plugin with two skills: `codex` (OpenAI Codex CLI) and `agy` (Google
  Antigravity CLI, which runs Gemini, Claude and GPT-OSS models), plus the `/codex`, `/agy` and
  `/gemini` commands.
- Each skill triggers only when its tool is named. Within a conversation it keeps a separate
  thread per topic and resumes it with a short summary of what changed since.
- Image generation through either tool, again only when the tool is named.
- Eval lints that check every documented command against the installed CLI.

Version 1.0.0 predates the public history. It had a `gemini-cli` skill, which was replaced by
`agy` after Google deprecated gemini-cli's free tier. `/gemini` now routes to `agy` on a Gemini
model.
