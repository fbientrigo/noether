# Noether: Science and Night Mode

## Scientific changes and alternatives

If the core hypothesis must change, stop and propose an isolated experiment, affected paths, baseline, and counterexample.

For optional ideas, give one short explanation, cost, and falsifier. Record once with:

```sh
noether challenge --task ID --idea TEXT --cost TEXT --falsify TEXT
```

Silence leaves the idea pending. Only authorized experiments get a separate task and worktree. Compare identical inputs against a frozen reference. Record negative results too.

Use repeated `--input PATH` and `--output PATH` before `--` in `noether run --task ID` for relevant experiment files, relative to the worktree. Scientific validation requires a clean worktree.

## Overnight runs (`night`)

Night requires explicit authorization per run. Agree on duration, command cap, closing reserve, and alternatives first. Suggest at most 1 / 3 / 6 alternatives for `lite` / `standard` / `full`, and zero unless authorized. If required token or GPU caps cannot be enforced externally, stop before spending.

Start once per run:

```sh
noether night --start --profile standard --timeout 21600 --max-calls 12 --reserve 3
```

Wrap each execution with:

```sh
noether night --timeout 900 -- COMMAND
```

Add `--closing` for review and delivery commands. Never restart to bypass limits. Only direct wrapped commands are metered. Avoid detached processes. Noether cannot schedule wakeups or meter the host conversation.

Try to refute the primary hypothesis, review independently, vary samples/seeds, check overengineering (Ponytail Audit if available), then document results. Only with remaining budget and permission, test promising alternatives sequentially, challenge each, compare, and update the presentation. End early when no justified experiment remains.
