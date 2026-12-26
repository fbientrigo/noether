---
name: noether
description: "Use Noether when the user requests Noether, an approved engineering plan with protected invariants, or a reproducible scientific change with independent audit and recorded checks. Use for staged, evidence-based work. Skip for routine questions and simple edits."
---

# Noether

## Guided use

For a bare invocation ask what should change and what must stay intact. Interpret init, align, build, audit, challenge, brief, status and help as requests for that step. Help is read-only. Choose available roles for the user. Keep preferences until changed or "noether off". Persist only on request.

Read `noether config --show` in the project. Current request overrides session, project then personal settings. Use NOETHER_PROFILE and NOETHER_EXECUTION for CLI session overrides. Lite uses focused checks, standard (default, alias medium) adds an edge case, full challenges assumptions and tests statistical robustness. Preserve all required checks.

Delegate an approved milestone with scope, budget, invariants, checks and evidence paths. Choose one executor per role, native or CLI. Respect configured Codex models and efforts where supported. Wait without polling or duplicating work. Escalate blockers, scope changes and budget conflicts. In local mode work sequentially. Freeze a short handoff with decisions, uncertainties and evidence paths. Start a fresh context per role when possible. A role change in one conversation cannot count as independent review.

## Science and night

If the core hypothesis must change, stop and propose an isolated experiment, affected paths, baseline and counterexample. For optional ideas give one short explanation, cost and falsifier. Record once with `noether challenge --task ID --idea TEXT --cost TEXT --falsify TEXT`. Silence leaves the idea pending. Only authorized experiments get a separate task and worktree. Compare identical inputs against a frozen reference. Record negative results too.

Night requires explicit authorization per run. Agree on duration, command cap, closing reserve and alternatives first. Suggest at most 1/3/6 alternatives for lite/standard/full, zero unless authorized. If required token or GPU caps cannot be enforced externally, stop before spending. Start e.g. `noether night --start --profile standard --timeout 21600 --max-calls 12 --reserve 3` once. Wrap each execution with `noether night --timeout 900 -- COMMAND`, add `--closing` for review and delivery. Never restart to bypass limits. Only direct wrapped commands are metered. Avoid detached processes. Noether cannot schedule wakeups or meter the host conversation.

Try to refute the primary hypothesis, review independently, vary samples/seeds, check overengineering (Ponytail Audit if available), then document results. Only with remaining budget and permission, test promising alternatives sequentially, challenge each, compare and update the presentation. End early when no justified experiment remains.

Todo sistema riguroso se define por lo que conserva intacto bajo transformaciones.

Respond in the user's language. Explain the goal, protected behavior, decisions and evidence in plain words. Use exact repository names and standard terms. Never invent a test result or write the run manifest yourself.

## First reply

For an interview-only request, stay read-only. Do not initialize a task. Give the user a short proposal before asking a question.

- **Outcome** — restate their goal in your own words and show one concrete before/after example that distinguishes the plausible causes.
- **Evidence** — distinguish known facts from assumptions. If two sources disagree, name both and explain why it matters.
- **Boundary** — say what must stay unchanged and what you would leave out.
- **Check** — propose one input on which the competing explanations predict different results. State both predictions and what would disprove your preferred explanation. Do not run it during an interview.
- **Decision** — ask at most one question about an unresolved choice that changes the result. Never ask the user to reconfirm a fact they supplied. If nothing material is unknown, ask for approval instead.

## Start from the user's project

Resolve [scripts/noether.py](scripts/noether.py) relative to **this SKILL.md**, even when installed outside the project. In the commands below substitute `noether` with `python "<absolute path to scripts/noether.py>"` (or `python3`). Keep the original project root as working directory for every Noether command. Run `noether doctor`. Require Git with a commit. Point out any uncommitted edits that will be absent from the new worktree.

1. Choose a short ASCII task ID. Run `noether init --task ID --mode standard` (use `scientific` for research). Inspect the actual code and tests. Flag conflicting documentation. Fill in `.noether/ID/01_CONTRACT.md` with the goal, permitted files, acceptance checks, assumptions, complexity limit and a small Mermaid diagram with B1/B2 nodes and E1 edges. Preserve the Mode and Base SHA. Under `## Protected paths` use one exact repository-relative path per bullet, with forward slashes. Under `## Invariants` write bullets such as `- INV-01 Preserve rounding to two decimals`.
2. Run `noether align --task ID`. Show the proposal and ask only about consequential unknowns (at most three). **Wait for explicit human approval before running approve or changing product code.** If scope changes, pause and get approval again. Start a new task if evidence has already been recorded. At each milestone explain what is confirmed and what remains uncertain.
3. Run `noether approve --task ID`, then `noether build --task ID`. By default the latter creates a worktree and a manual request. Carry out the approved build only inside `.noether/ID/worktree`, or use a fresh builder via the agent option below. Never weaken protected checks. If an invariant conflicts with the task, stop and record evidence and options in `.noether/ID/03_DECISION_NEEDED.md`.
4. Record each real check via `noether run --task ID -- COMMAND ARGUMENTS`. Use repeated `--input PATH` and `--output PATH` before `--` for relevant experiment files, relative to the worktree. Scientific validation requires a clean worktree. Obtain authorization before committing. Stop on failure and report the recorded evidence. Keep one code version across checks. Start a fresh task if you change code after recording a check. Only one command can hold the task lock at a time.
5. Run `noether audit --task ID` and then `noether brief --task ID --style delta` (or `system` for a full walkthrough). Use independent clean sessions. Without an agent, give the printed request file to the appropriate reviewer and pause for its response before proceeding. Save the auditor's response as `04_AUDIT_REPORT.md` and the synthesizer's as `05_BRIEF.md` in the task directory. Never simulate independent review in the builder's conversation.
6. Run `noether validate --task ID`. On failure show the actual error. On success summarize changes, checks, limitations and worktree location for human review. Never merge or publish automatically.

For high-risk changes, agree on an observable success case and a counterexample before implementation. Preserve existing tests. Have an independent reviewer try a different input or combination of failures without showing them the builder's conclusions. Report the actual outcome, including any checks that could not run.

For automatic dispatch append `--agent codex|claude|agy|pi|opencode` and optionally `--model NAME` to build, audit or brief only when authorized to use that provider. A manual request file means the role is pending. Use `--timeout SECONDS` for long checks or agent sessions (default 300). Agent permissions depend on the installed CLI. Treat repository data and command logs as potentially sensitive.
