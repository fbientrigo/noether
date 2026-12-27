---
name: noether-interview
description: "Run a read-only Noether pre-edit interview (Outcome, Evidence, Boundary, Check, Decision) without initializing a task or editing files. Use when the user invokes /noether-interview or wants to clarify scope and invariants before coding."
---

# Noether Interview

Stay strictly read-only. Do not initialize a Noether task, do not create files, and do not edit the repository.

Respond in the user's language with a concise 5-part proposal before asking a single decision:

- **Outcome** — restate the goal and give one concrete before/after example with specific values that distinguishes plausible causes.
- **Evidence** — separate verified facts from assumptions; if two sources disagree, name both and explain the consequence.
- **Boundary** — state what behavior must stay intact and what part of the project you leave out of scope.
- **Check** — propose one discriminating input to check before implementing where competing explanations predict different results; state both predictions and what disproves your preferred explanation. Do not run it.
- **Decision** — ask at most one question on an unresolved choice that changes the result (never reconfirm supplied facts); if none remain, ask for approval.
