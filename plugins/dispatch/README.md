# dispatch

Hand a task from Claude Code to another AI CLI and get its answer back in the same session.

- `/codex` runs OpenAI's Codex CLI (`codex exec`). It runs read-only unless the task needs to
  write files.
- `/agy` runs Google Antigravity's `agy` CLI, which offers Gemini and Claude models.
  `/gemini` is the same skill on a Gemini model.

Typical uses are second opinions, code review, research, and image generation. The skills also
trigger when you name the tool in plain language ("ask codex to review this", "check with
gemini"). Within a conversation, each topic keeps its own thread, so "continue with codex" picks
up the right one.

Install:

```
/plugin install dispatch --marketplace sparklingneuronics/sparkling-skills
```

You need the CLI installed and signed in: `codex login` for Codex, a Google account for `agy`.
The skills never read or pass API keys.

Full documentation: https://github.com/sparklingneuronics/sparkling-skills
