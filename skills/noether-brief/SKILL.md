---
name: noether-brief
description: "Generate an independent Noether delta or system brief (05_BRIEF.md) from a task's contract, manifest, and audit report. Use when the user invokes /noether-brief."
---

# Noether Brief

Generate an independent review brief for a Noether task after its audit report exists.

1. Resolve `../noether/scripts/noether.py` relative to this `SKILL.md` (or use `noether` on PATH) and run commands from the original project root.
2. If no task ID is provided, run `noether status` and ask which task to brief. Default style is `delta` (use `--style system` if the user asks for a full system walkthrough).
3. Run `noether brief --task ID --style delta` (add `--compact` for tight local context windows; automatic in `local` mode).
4. Hand `.noether/ID/05_BRIEF.md.request.md` to a clean independent session (or execute directly if already in a fresh session). Do not edit product files.
5. Save the result to `.noether/ID/05_BRIEF.md`, covering before/after flow, complexity, risks, invariant verdicts, and a table of every recorded `STEP-xx` ID, command, inputs, outputs, and exit code. Then run `noether validate --task ID`.
