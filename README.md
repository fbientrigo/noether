<div align="center">

<h1>Noether</h1>

<p><em>Every rigorous system is defined by what it keeps intact under transformations.</em></p>

<p>
  <a href="https://github.com/fbientrigo/noether/stargazers"><img src="https://img.shields.io/github/stars/fbientrigo/noether?style=flat-square&color=0B1120&label=stars" alt="GitHub stars"></a>
  <img src="https://img.shields.io/badge/python-3.10%2B-0B1120?style=flat-square" alt="Python 3.10+">
  <img src="https://img.shields.io/badge/works%20with-Claude%20%C2%B7%20Codex%20%C2%B7%20agy%20%C2%B7%20Pi%20%C2%B7%20Cursor-06B6D4?style=flat-square" alt="Works with Claude, Codex, agy, Pi, Cursor">
  <img src="https://img.shields.io/badge/tests-56%20passing-10B981?style=flat-square" alt="56 tests passing">
  <a href="LICENSE"><img src="https://img.shields.io/badge/license-MIT-0B1120?style=flat-square" alt="MIT license"></a>
</p>

<p>
  <strong>94.3% vs. 41.7% with no skill (+52.6 pp)</strong> &middot; <strong>82.8%</strong> for Lauren Tan's 3-skill pattern<br>
  24 of 24 on concrete examples, protected invariants, cheapest falsifier, and triage verdicts<br>
  <sub>Blinded cross-model judging on <code>agy</code> (Gemini Neon Medium) and <code>claude</code> (Sonnet 5.5) across 6 cases (4 dev, 2 unseen holdout). <a href="#numbers">Methodology and limits</a>.</sub>
</p>

<p>
  <code>npx skills add fbientrigo/noether -g --copy</code> &middot; <a href="#install">Install</a>
</p>

<p>
  <a href="#before-and-after">Before and after</a> &middot;
  <a href="#numbers">Numbers</a> &middot;
  <a href="#how-it-works">How it works</a> &middot;
  <a href="#compatibility">Compatibility</a> &middot;
  <a href="#install">Install</a> &middot;
  <a href="#commands">Commands</a> &middot;
  <a href="#when-to-skip">When to skip</a>
</p>

</div>

Coding agents often edit before understanding the problem, break working behavior, and report passing tests without reproducible evidence. Noether pairs a compact skill ([SKILL.md](skills/noether/SKILL.md)) with a Python engine ([noether.py](skills/noether/scripts/noether.py)) that writes a contract before edits, isolates implementation in a Git worktree, hashes inputs and test logs into `02_RUN_MANIFEST.json`, and requires a clean-session audit before human review. It never merges or publishes branches on its own.

## Before and after

From the benchmark (`triage_redis_cache`, `claude-sonnet-5-5` in `--safe-mode`, no tools): a stakeholder asks for Redis because a customer hit a 2 s delay on a 40 req/s SQLite service (p95 is 85 ms against a 150 ms target). Logs show 1% of requests take about 1.8 s and line up with a nightly backup lock.

| No skill (baseline), 4 of 8 | Noether (latest), 8 of 8 |
| --- | --- |
| Rejects Redis and suggests online SQLite backups (`sqlite3.Connection.backup` or `VACUUM INTO`). | Gives a concrete before/after case: a 02:00:00.5 request drops from 1.8 s to about 80 ms while p95 stays under 150 ms. |
| Accepts the "1% affected by the nightly cron" claim as fact. | Spots the math conflict: at 40 req/s, one 1.8 s nightly lock affects about 72 requests a day (far below 1%), so either the cron runs more often or the sample is different. |
| Omits explicit invariants and out-of-scope boundaries. | States what stays intact (p95, error rate, zero new dependencies) and leaves Redis out of scope. |
| Ends with a generic question about the timestamp and no falsification criterion. | Proposes a timestamp cross-check with opposite predictions, then issues a clear `Reject` on Redis and `Adapt` on the backup job if confirmed. |

## Numbers

<p align="center">
  <img src="assets/benchmark-scores.svg" width="880" alt="Noether latest scores 94.3% overall compared with 86.5% for v1.1.0, 82.8% for Lauren Tan's 3-skill pattern, and 41.7% for the no-skill baseline across agy and claude.">
</p>

<p align="center">
  <img src="assets/benchmark-criteria.svg" width="880" alt="Per-criterion breakdown out of 24 blinded evaluations: Noether scores 24 on before/after examples, invariants and scope, goals and guardrails, cheapest falsifier, and triage verdict.">
</p>

Six engineering interview and triage cases (four dev, two unseen holdout) were run on `agy` (Gemini Neon Medium) and `claude` (Sonnet 5.5) with identical project facts, metrics, and principles in every arm. Both models judged all four anonymized arms in random order on a symmetric 8-point rubric (24 evaluations total). Full data and harness live in [docs/benchmark-comparativo.md](docs/benchmark-comparativo.md) and [benchmarks/comparative/](benchmarks/comparative/README.md).

| Variant | Overall (192 pts) | Dev (128 pts) | Holdout (64 pts) | `agy` (96 pts) | `claude` (96 pts) | `claude` latency and cost (6 cases) |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| No skill (baseline) | 41.7% (80) | 43.8% (56) | 37.5% (24) | 34.4% (33) | 49.0% (47) | 8.4 s, $0.0672 |
| 3-skill pattern (Lauren Tan)* | 82.8% (159) | 82.0% (105) | 84.4% (54) | 79.2% (76) | 86.5% (83) | 9.1 s, $0.0920 |
| Noether v1.1.0 | 86.5% (166) | 86.7% (111) | 85.9% (55) | 87.5% (84) | 85.4% (82) | 11.8 s, $0.1288 |
| **Noether (latest)** | **94.3% (181)** | **97.7% (125)** | **87.5% (56)** | **95.8% (92)** | **92.7% (89)** | **10.2 s, $0.1254** |

*Faithful ~390-word implementation of Lauren Tan's (`@poteto`, Dec 2026) `/design-principles`, `/project-goals`, and `/empirical-research` pattern, since no canonical `SKILL.md` trio was published.

Other recorded checks and limits:

- Isolated Git coding tasks (Track 2, 16 runs across 2 Python repos with protected files, a scope-creep trap, and hidden tests): every arm passed 12 of 12 mechanical checks on both CLIs. Noether produced the shortest diffs on `claude` (+63 lines vs. +66 for the 3-skill pattern and +73 for baseline) and the fastest runs on `agy` (63.2 s vs. 80.6 s and 71.1 s).
- Codex CLI interviews (`gpt-6.3-astra medium`, [docs/benchmark.md](docs/benchmark.md)): 23 of 25 points vs. 11 of 25 without the skill across five new SWE-bench Verified and Terminal-Bench 2 cases (+8.9% tokens).
- Terminal-Bench 2 ([benchmarks/README.md](benchmarks/README.md)): 8 paired candidates generated before hitting a 5-hour quota cap; only 1 candidate finished Docker grading (`reward=1`), so no aggregate pass rate is reported.
- Local model context: in v1.1.0, `skills/noether/SKILL.md` measured 851 to 999 tokens across Qwen2.5-Coder-7B, Llama-3.1-8B, Mistral-7B-v0.3, and Gemma-3-4B. The latest edits add 52 words (435 characters) while averaging 5,174 vs. 5,191 tokens per run on `claude`. Passing `--compact` (or `execution=local`) cuts `audit` handoffs from 8.3k-10.5k to 1.2k-1.5k tokens and `brief` handoffs from 9.9k-12.7k to 1.2k-1.6k tokens.
- Limits: these runs are small (`n=6` interviews, `n=2` sandboxed coding tasks) and do not substitute for a full leaderboard or multi-week repo benchmarks. See [docs/alineamiento.md](docs/alineamiento.md) and [docs/evaluacion.md](docs/evaluacion.md) for the manual blind-review rubric.

## How it works

```mermaid
flowchart LR
  A["1. Interview / triage<br/>(read-only)"] --> B["2. Contract<br/>01_CONTRACT.md"]
  B --> C["3. Human approval<br/>approval.json"]
  C --> D["4. Isolated worktree<br/>.noether/ID/worktree"]
  D --> E["5. Recorded checks<br/>02_RUN_MANIFEST.json"]
  E --> F["6. Clean audit + brief<br/>noether validate"]
```

Each task goes through six stages: a read-only interview with an `Adopt`, `Adapt`, `Reject`, or `Ask` verdict; a contract in `.noether/<id>/01_CONTRACT.md` with exact protected paths and `INV-01` invariants; hash-pinned human approval in `approval.json`; edits isolated in `.noether/<id>/worktree` on branch `feat/<id>`; recorded commands with SHA-256 input/output digests in `02_RUN_MANIFEST.json`; and an independent clean-session audit checked by `noether validate`.

## Compatibility

Noether covers pre-code empirical triage on its own and works alongside project-level `/design-principles` and `/project-goals` files. When a repository includes `.claude/skills/design-principles/SKILL.md`, `.claude/skills/project-goals/SKILL.md` (or the `.agents`, `.cursor`, or `skills` equivalents), `.noether/PRINCIPLES.md`, `.noether/GOALS.md`, `DESIGN_PRINCIPLES.md`, `PROJECT_GOALS.md`, or `docs/design-principles.md` / `docs/project-goals.md`, `noether init` links them under `## Project context` in `01_CONTRACT.md` and `noether status` lists them. Symlinks outside the repository are ignored, and repos without those files get the exact default contract.

## Install

Requires Git, Python 3.10+, and a Git repository with at least one commit. Pick one method to avoid duplicate copies.

With the skills CLI:

```sh
npx skills add fbientrigo/noether -g --copy
```

With the repository installer (installs all skills into `~/.agents/skills`, `~/.claude/skills`, and `~/.gemini/config/skills`, plus the `noether` CLI in `~/.local/bin`):

```sh
git clone https://github.com/fbientrigo/noether.git
cd noether
python install.py          # Windows (or .\install.ps1)
sh install.sh              # macOS and Linux
```

Pass `--target <dir>` for Cursor, Windsurf, or OpenCode, and `--uninstall` to remove. The installer backs up prior versions and stops if it finds an unowned or modified copy.

<details>
<summary>Manual copy or pip CLI-only install</summary>

- Copy [skills/noether](skills/noether) (keeping `SKILL.md` and `scripts/noether.py` together) into your agent's skills directory.
- For the CLI only: `python -m pip install git+https://github.com/fbientrigo/noether.git` (package name `noether-skill`; `noether` on PyPI is a separate project).

</details>

## Commands

Invoke with `/` in Claude Code and `agy`, `$` in Codex, or `/skill:` in Pi:

| Command | Purpose |
| --- | --- |
| `/noether` | Guided workflow (`init`, `align`, `build`, `audit`, `brief`, `challenge`, `status`, `night`, `help`, `off`). |
| `/noether-interview` | Read-only interview and triage (`Outcome`, `Evidence`, `Boundary`, `Check`, `Decision`) without creating a task. |
| `/noether-audit` | Prepare or run a clean-session audit and save `04_AUDIT_REPORT.md` (compact in `local` mode). |
| `/noether-brief` | Generate a `delta` or `system` brief in `05_BRIEF.md` and run `noether validate`. |
| `/noether-night` | Run a metered overnight session with `--timeout`, `--max-calls`, and `--reserve`. |
| `/noether-help` | Read-only quick reference of commands and profiles. |

### Terminal workflow

```sh
noether init --task vat
# Fill .noether/vat/01_CONTRACT.md with goal, checks, protected paths, and INV-01.
noether align --task vat
noether approve --task vat
noether build --task vat
noether run --task vat -- python -m unittest discover -s tests
noether audit --task vat
noether brief --task vat --style delta
noether validate --task vat
```

Add `--agent codex|claude|agy|pi|opencode` on `build`, `audit`, or `brief` to invoke a CLI directly, or `--compact` for 8k-16k local models. See [docs/workflow.md](docs/workflow.md) for `--mode scientific`, `night` budgets, `challenge`, and Codex token measurement (`scripts/measure_codex.py`).

## When to skip

Use Noether for changes with invariants that cannot break (billing, scientific scripts, migrations, auth), architecture triage under scope pressure, or experiments that need an audit trail. Skip it for one-line fixes, routine questions, and throwaway prototypes.

## Development

```sh
python -m unittest discover -s tests -v
```

GitHub Actions runs this suite on Windows, macOS, and Linux across Python 3.10 and 3.12. Bug reports, counterexamples, and broader benchmarks are welcome via issues or pull requests.

[MIT License](LICENSE)
