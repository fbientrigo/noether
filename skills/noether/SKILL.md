---
name: noether
description: "Use Noether when the user requests Noether, an approved engineering plan with protected invariants, or a reproducible scientific change with independent audit and recorded checks. Use for staged, evidence-based work. Skip for routine questions and simple edits."
---

# Noether

Todo sistema riguroso se define por lo que conserva intacto bajo transformaciones.

Respond in the user's language using plain words and exact repository names. Never invent test results, write the run manifest yourself, weaken protected checks, simulate independent review in the builder's conversation, or merge/publish automatically.

## First reply

For interview-only requests, stay read-only and do not initialize a task. Give a short proposal before asking:

- **Outcome** — restate the goal anchored to project goals/metrics (if declared) and give one concrete before/after example with specific values that distinguishes plausible causes.
- **Evidence** — separate verified facts from assumptions; if two sources disagree, name both and explain the consequence.
- **Boundary** — apply declared design principles (or `/design-principles` & `/project-goals` if present) to state what behavior/guardrails stay intact and what stays out of scope.
- **Check** — propose the cheapest discriminating check before implementing where competing explanations predict different results; state both predictions and what disproves your preferred explanation. Do not run it during an interview.
- **Decision** — state an explicit triage verdict (`Adopt`, `Adapt`, `Reject`, or `Ask`) grounded in the project's principles and guardrails. Ask at most one question only if an unresolved tradeoff cannot be settled by them (never tack on a redundant question after a settled `Reject`/`Adapt`; if none remain, state the verdict cleanly or request approval for `Adopt`/`Adapt`).

## Core workflow

Resolve [scripts/noether.py](scripts/noether.py) relative to this `SKILL.md` and run every command from the original project root as `python "<abs path to scripts/noether.py>"` (`noether` below). Run `noether doctor` and `noether config --show` (requires Git with a commit; flag uncommitted edits).

Profiles: `lite` (focused), `standard`/`medium` (default, +edge case), `full` (challenge assumptions & robustness). `local` runs sequentially and uses compact audit/brief packets. Session overrides: `NOETHER_PROFILE`, `NOETHER_EXECUTION`.

1. `noether init --task ID --mode standard` (`scientific` for research). Inspect code/tests, flag doc conflicts, and fill `.noether/ID/01_CONTRACT.md` (preserve Mode, Base SHA, and any detected `## Project context` links to `/design-principles` or `/project-goals`; fill goal, permitted files, checks, assumptions, complexity limit, small B1/B2 Mermaid diagram, exact repo-relative `## Protected paths`, and `- INV-01 ...` under `## Invariants`).
2. `noether align --task ID`. Ask at most 3 consequential unknowns. **Wait for explicit human approval before `approve` or editing product code.** Re-approve if scope changes.
3. `noether approve --task ID`, then `noether build --task ID`. Edit only inside `.noether/ID/worktree`. If an invariant conflicts with the task, stop and record evidence/options in `.noether/ID/03_DECISION_NEEDED.md`.
4. `noether run --task ID -- CMD ARGS` to record real checks (keep one code version across checks; start a fresh task if code changes after recording; stop on failure).
5. `noether audit --task ID` and `noether brief --task ID --style delta` (or `system`) in independent clean sessions (pass `--compact` for tight context windows; automatic in `local` mode). Save outputs as `04_AUDIT_REPORT.md` and `05_BRIEF.md`.
6. `noether validate --task ID`. On failure show the actual error; on success summarize changes, checks, limitations, and worktree path for human review.

## Load on demand

- Scientific mode, hypothesis changes, `challenge`, or overnight `night` runs: read [references/science-and-night.md](references/science-and-night.md).
- Guided commands, delegation, `--agent` / `--input` / `--output` / `--timeout` / `--compact`, and high-risk review rules: read [references/workflow-cli.md](references/workflow-cli.md).
