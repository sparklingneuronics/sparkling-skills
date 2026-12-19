---
description: Delegate a task to a Gemini model via Antigravity's agy CLI (invokes the agy skill)
argument-hint: "<task to delegate to gemini>"
---
The user wants this **delegated to Gemini** — run it through Antigravity's `agy` CLI with a Gemini model (gemini-cli's individual tier is retired; `agy` is the working successor). Do not answer it yourself. Invoke the `dispatch:agy` skill and follow its workflow, using `--model gemini-4-neon-high` (or `gemini-4-hydrogen-medium` for a quick check, or if Neon isn't on the user's plan). Use **`--mode plan`** for read-only intent (the default mode edits files and runs commands), use `--output-format json` to get the answer and the conversation id, and keep a topic-aware conversation so "continue with gemini" resumes the right thread. If the request below is empty, delegate what the user is currently working on.

Request: $ARGUMENTS
