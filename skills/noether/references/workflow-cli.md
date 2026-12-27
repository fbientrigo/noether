# Noether: Guided Use, Delegation, and CLI Details

## Guided invocation and preferences

For a bare invocation, ask what should change and what must stay intact. Interpret `init`, `align`, `build`, `audit`, `challenge`, `brief`, `status`, and `help` as requests for that step (`help` is read-only). Choose available roles for the user. Keep preferences until changed or `"noether off"`. Persist only on request.

Current request overrides session (`NOETHER_PROFILE`, `NOETHER_EXECUTION`), project, then personal settings (`noether config --show`).

## Delegation and local mode

Delegate an approved milestone with scope, budget, invariants, checks, and evidence paths. Choose one executor per role, native or CLI. Respect configured Codex models and efforts where supported. Wait without polling or duplicating work. Escalate blockers, scope changes, and budget conflicts.

In `local` mode, work sequentially. Freeze a short handoff with decisions, uncertainties, and evidence paths. Start a fresh context per role when possible.

## Compact handoff packets for local models

When `execution=local` is active or `--compact` is passed to `audit` or `brief`, Noether writes a compact `.request.md` packet containing the contract, step summary lines, `git diff --stat`, file paths/sizes for untracked files, and (for `brief`) audit verdict lines plus file paths instead of embedding full raw diffs or full prior reports. Reviewers can inspect individual changed files on demand.

## Automatic agent dispatch and limits

Append `--agent codex|claude|agy|pi|opencode` and optionally `--model NAME` to `build`, `audit`, or `brief` only when authorized to use that provider. A manual request file means the role is pending. Use `--timeout SECONDS` for long checks or agent sessions (default `300`). Only one command can hold the task lock at a time. Agent permissions depend on the installed CLI. Treat repository data and command logs as potentially sensitive.

## High-risk changes

For high-risk changes, agree on an observable success case and a counterexample before implementation. Preserve existing tests. Have an independent reviewer try a different input or combination of failures without showing them the builder's conclusions. Report the actual outcome, including any checks that could not run. Obtain authorization before committing.
