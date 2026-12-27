---
name: noether-help
description: "Show a quick read-only reference of all Noether slash commands, subcommands, profiles, and workflow steps. Use when the user invokes /noether-help or asks how to use Noether."
---

# Noether Help

Stay read-only. Do not modify files or initialize a task. Respond in the user's language with this concise reference:

## Slash commands

- `/noether` (`$noether` in Codex, `/skill:noether` in Pi): full guided workflow; also accepts `init`, `align`, `build`, `audit`, `brief`, `challenge`, `status`, `night`, `help`, `off`.
- `/noether-interview`: read-only 5-point pre-edit interview (Outcome, Evidence, Boundary, Check, Decision).
- `/noether-audit`: prepare or run an independent audit (`04_AUDIT_REPORT.md`).
- `/noether-brief`: generate an independent `delta` or `system` brief (`05_BRIEF.md`) and validate.
- `/noether-night`: metered overnight run with explicit `--timeout`, `--max-calls`, and `--reserve`.
- `/noether-help`: this read-only reference card.

## Six-step CLI flow

1. `noether init --task ID --mode standard|scientific`
2. `noether align --task ID` (wait for explicit approval)
3. `noether approve --task ID` then `noether build --task ID` (edit only inside `.noether/ID/worktree`)
4. `noether run --task ID -- CMD ARGS`
5. `noether audit --task ID` then `noether brief --task ID --style delta` (add `--compact` for 8k-16k local models; automatic in `local` mode)
6. `noether validate --task ID` (human review; never auto-merges or pushes)

## Profiles and config

- Profiles: `lite`, `standard` (`medium`), `full`. Execution: `parallel` (default) or `local` (sequential + compact handoffs).
- Inspect settings: `noether config --show` and `noether doctor`. Session overrides: `NOETHER_PROFILE`, `NOETHER_EXECUTION`.
