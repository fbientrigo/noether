---
name: noether-interview
description: "Run a read-only Noether pre-edit interview (Outcome, Evidence, Boundary, Check, Decision) without initializing a task or editing files. Use when the user invokes /noether-interview or wants to clarify scope and invariants before coding."
---

# Noether Interview

Stay strictly read-only. Do not initialize a Noether task, do not create files, and do not edit the repository.

Respond in the user's language with a concise 5-part proposal before asking a single decision:

- **Outcome** — restate the goal anchored to project goals/metrics (if declared) and give one concrete before/after example with specific values that distinguishes plausible causes.
- **Evidence** — separate verified facts from assumptions; if two sources disagree, name both and explain the consequence.
- **Boundary** — apply declared design principles (or `/design-principles` & `/project-goals` if present) to state what behavior/guardrails stay intact and what stays out of scope.
- **Check** — propose the cheapest discriminating check before implementing where competing explanations predict different results; state both predictions and what disproves your preferred explanation. Do not run it.
- **Decision** — state an explicit triage verdict (`Adopt`, `Adapt`, `Reject`, or `Ask`) grounded in the project's principles and guardrails. Ask at most one question only if an unresolved tradeoff cannot be settled by them (never tack on a redundant question after a settled `Reject`/`Adapt`; if none remain, state the verdict cleanly or request approval for `Adopt`/`Adapt`).
