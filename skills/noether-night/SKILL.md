---
name: noether-night
description: "Configure and run a metered overnight Noether session with explicit budget caps (timeout, max-calls, closing reserve). Use when the user invokes /noether-night."
---

# Noether Night

Before running any command, read `../noether/references/science-and-night.md` relative to this `SKILL.md` and follow its overnight protocol strictly.

1. Obtain explicit per-run authorization on duration (`--timeout`), command cap (`--max-calls`), closing reserve (`--reserve`), profile (`lite|standard|full`), and allowed alternatives (at most 1/3/6, zero unless authorized).
2. Stop before spending if required external token or GPU caps cannot be enforced.
3. Start once with `noether night --start --profile PROFILE --timeout SECONDS --max-calls N --reserve R`.
4. Wrap every direct execution with `noether night --timeout SECONDS -- COMMAND` and pass `--closing` for review and delivery commands. Never restart to bypass limits.
