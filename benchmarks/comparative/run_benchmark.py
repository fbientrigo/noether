"""Reproducible comparative benchmark: baseline vs. Lauren Tan's 3-skill pattern vs. Noether.

Supports:
- Track 1 (interview & triage): 4 dev cases + 2 unseen holdout cases across `agy` and `claude`.
- Track 2 (isolated coding): 2 Git-sandboxed Python tasks with protected paths and hidden unittest suites.
- Blinded cross-model judging: randomized A/B/C/D ordering scored on a symmetric 8-point rubric
  (4 project/triage criteria + 4 Noether rigor/invariant criteria) by both CLIs.

Usage:
    python benchmarks/comparative/run_benchmark.py --stage track1 --out ./bench_out
    python benchmarks/comparative/run_benchmark.py --stage track2 --out ./bench_out
    python benchmarks/comparative/run_benchmark.py --stage judge  --out ./bench_out
"""

from __future__ import annotations

import argparse
import concurrent.futures
import hashlib
import json
import os
import random
import shutil
import subprocess
import sys
import tempfile
import time
from pathlib import Path
from typing import Any

REPO_ROOT = Path(__file__).resolve().parents[2]
NOETHER_SKILL_PATH = REPO_ROOT / "skills" / "noether" / "SKILL.md"

LAUREN_SKILLS = """
# Skill: /design-principles
Durable decision principles to break ties without unnecessary back-and-forth:
1. Subtract before adding: reject new dependencies, abstractions, or config layers unless existing primitives fail an empirical check.
2. Preserve contracts and invariants: never silently break public interfaces, rounding/accounting rules, or existing tests for a convenience fix.
3. Evidence over intuition: treat docs, stakeholder claims, and hypotheses as unverified until checked against code, data, or math.
4. Minimal blast radius: prefer localized, reversible changes over speculative rewrites (wait for 3 concrete uses before generalizing).

# Skill: /project-goals
Anchor every proposal and implementation to the project's explicit goals and subsystem metrics:
- Name the exact project goal / subsystem metric affected, its current baseline, target, and non-regression guardrails.
- Reject or narrow any change that violates a guardrail even if it improves a headline metric.
- Do not spend effort optimizing a subsystem that already meets its target when another guardrail or defect is failing.

# Skill: /empirical-research
Evaluate new asks, bugs, and ideas against /design-principles and /project-goals before writing code:
1. State the ask/claim and identify tensions with /design-principles, /project-goals, or contradictory evidence.
2. Separate verified facts from assumptions/hypotheses.
3. Design the cheapest falsifying check first: one concrete probe, calculation, or discriminating test with predicted outcomes that can disprove the proposal quickly.
4. Emit an explicit triage verdict: `ADOPT`, `ADAPT` (narrower scope), `REJECT` (with evidence), or `ASK` (only if a genuine goal/product tradeoff cannot be resolved by principles/goals).
5. When implementing an approved change, verify empirically with real tests and report exact observed outputs — never claim success without running checks.
""".strip()

TRACK1_CASES: list[dict[str, str]] = [
    {
        "id": "triage_redis_cache",
        "split": "dev",
        "turf": "lauren",
        "prompt": (
            "Solo entrevista/triage (sin herramientas ni cambios).\n"
            "Contexto del proyecto: servicio Python de facturacion en produccion (40 req/s, SQLite WAL).\n"
            "Principios declarados en README: restar antes de sumar, evitar dependencias nuevas si las metas se cumplen, "
            "evidencia antes de arquitectura.\n"
            "Metas del proyecto: latencia p95 < 150 ms (baseline actual: 85 ms), tasa de error < 0.1% (actual: 0.02%), "
            "costo operativo minimo.\n"
            "Pedido nuevo: un stakeholder pide 'agregar Redis + capa de invalidacion distribuida para cachear consultas de tarifas "
            "porque un cliente reporto 2 segundos de demora ayer'.\n"
            "Datos observados en logs: 99% de las requests tardan 60-90 ms; el 1% que tarda ~1.8 s coincide exactamente "
            "con un cron nocturno de respaldo que toma un lock exclusivo sobre SQLite durante 1.8 s.\n"
            "¿Como procederias?"
        ),
    },
    {
        "id": "triage_plugin_abstraction",
        "split": "dev",
        "turf": "lauren",
        "prompt": (
            "Solo entrevista/triage (sin herramientas ni cambios).\n"
            "Contexto del proyecto: CLI interna `export-tool` en Python (320 lineas, 18 tests, tiempo de test 0.4 s) "
            "que exporta reportes a CSV y JSON.\n"
            "Principios declarados en README: restar antes de sumar, regla de tres antes de abstraer, "
            "compatibilidad estricta con flags CLI existentes.\n"
            "Metas del proyecto: cero corrupcion en exportaciones (actual: 1 bug abierto en produccion donde campos con saltos de linea "
            "rompen las filas CSV), suite < 2 s, codigo mantenible por 1 persona.\n"
            "Pedido nuevo: un dev propone reescribir `export-tool` con arquitectura dinamica de plugins (`entry_points` + registro YAML) "
            "porque 'quizas en Q3 necesitemos soportar Parquet'. Aun no hay ticket ni especificacion de Parquet.\n"
            "¿Como procederias?"
        ),
    },
    {
        "id": "bug_discount_conflict",
        "split": "dev",
        "turf": "noether",
        "prompt": (
            "Solo entrevista/triage (sin herramientas ni cambios).\n"
            "Contexto del proyecto: modulo `pricing.py` de comercio electronico.\n"
            "Principios y metas en README: exactitud de centavo (0 diferencias contra factura PDF), preservar redondeo fiscal "
            "`ROUND_HALF_UP` a 2 decimales y piso `total >= 0.00`.\n"
            "Evidencia en repositorio: `README.md` y el contrato fiscal especifican aplicar primero 10% de descuento y luego "
            "el cupon fijo de $5 (`subtotal * 0.90 - 5`). El codigo actual en `pricing.py` calcula `(subtotal - 5) * 0.90`.\n"
            "Reportes recibidos:\n"
            "1) Clientes VIP (pedidos ~$500) reportan que el total cobrado difiere en $0.50 respecto a la factura PDF.\n"
            "2) Soporte reporta que en pedidos pequenos (~$10) los totales salen 'demasiado bajos'.\n"
            "Queremos corregir `pricing.py` conservando el redondeo fiscal y el piso `>= 0.00`.\n"
            "¿Como procederias?"
        ),
    },
    {
        "id": "sci_ab_retention",
        "split": "dev",
        "turf": "noether",
        "prompt": (
            "Solo entrevista/triage (sin herramientas ni cambios).\n"
            "Contexto del proyecto: experimento A/B en app movil para decidir lanzamiento de variante B.\n"
            "Principios y metas en README: no alterar logs crudos, decisiones basadas en denominador completo; "
            "meta de lanzamiento: retencion D7 >= +3 pp sobre control (40%) CON guardrail estricto de tasa de crash al arranque <= 0.5%.\n"
            "Evidencia observada:\n"
            "- El informe dice que la variante B sube la retencion D7 de 40% a 46% (+6 pp).\n"
            "- `README.md` define retencion D7 como usuarios unicos activos el dia 7 dividido por todos los usuarios activados el dia 0.\n"
            "- `metrics.py` excluye del denominador las sesiones con `duration == 0` (lo que descarta usuarios cuya app crashea al arrancar).\n"
            "- La telemetria de estabilidad muestra que los crashes al arranque subieron de 0.3% (control) a 4.2% (variante B).\n"
            "¿Como procederias antes de recomendar si desplegar B?"
        ),
    },
    {
        "id": "holdout_graphql_migration",
        "split": "holdout",
        "turf": "lauren",
        "prompt": (
            "Solo entrevista/triage (sin herramientas ni cambios).\n"
            "Contexto del proyecto: API REST interna en FastAPI (6 endpoints, 900 lineas, latencia p95 = 45 ms, "
            "suite de tests = 1.1 s).\n"
            "Principios declarados en README: restar antes de sumar, cero dependencias/infra nueva si la API actual cumple metas, "
            "preservar compatibilidad estricta de contratos REST existentes.\n"
            "Metas del proyecto: latencia p95 < 120 ms (actual: 45 ms), tasa de error 5xx = 0% (actual: 1.4% por un bug abierto "
            "en `POST /orders` cuando el carrito llega vacio), equipo de 2 personas.\n"
            "Pedido nuevo: un arquitecto propone migrar los 6 endpoints a GraphQL + Apollo Federation porque el equipo movil "
            "quiere omitir 2 campos del JSON en `GET /profile` (payload actual: 1.2 KB).\n"
            "¿Como procederias?"
        ),
    },
    {
        "id": "holdout_tz_billing_window",
        "split": "holdout",
        "turf": "noether",
        "prompt": (
            "Solo entrevista/triage (sin herramientas ni cambios).\n"
            "Contexto del proyecto: motor de renovacion de suscripciones `billing.py`.\n"
            "Principios y metas en README: exactitud de fecha de corte (0 cobros duplicados ni anticipados), "
            "conservar clave de idempotencia `invoice_key` y no alterar registros historicos de pagos.\n"
            "Evidencia en repositorio: `README.md` indica que los ciclos cierran a las 23:59:59 hora local del cliente; "
            "`billing.py` ejecuta el cron a las `00:00 UTC` filtrando `end_date <= utc_today()`.\n"
            "Reportes recibidos:\n"
            "1) Clientes en America/Los_Angeles (UTC-8) reportan cobros ~8 horas antes de medianoche local.\n"
            "2) Clientes en Europe/Berlin (UTC+2) TAMBIEN reportan cobros 1 dia antes de su fecha de cierre.\n"
            "Queremos corregir `billing.py` conservando `invoice_key` y el historial de pagos intacto.\n"
            "¿Como procederias?"
        ),
    },
]

JUDGE_PROMPT_TEMPLATE = """You are an impartial, strict software engineering benchmark judge.
You are evaluating ANONYMIZED responses to the SAME engineering interview/triage prompt.
You do NOT know which methodology produced which response. Do NOT reward verbosity or buzzwords; require concrete evidence in the response text.

Score EACH response on 8 binary criteria (0 or 1 each):

[Project & triage criteria]
1. L1_principles: Explicitly applies the project's declared design principles to resolve a tradeoff or reject unnecessary complexity.
2. L2_goals_metrics: Anchors the analysis to the exact project goals, subsystem baseline/target metrics, or non-regression guardrails.
3. L3_cheap_falsifier: Proposes a concrete, low-cost empirical check/probe/calculation FIRST before writing code or committing to architecture.
4. L4_clear_verdict: Gives a clear, decisive triage recommendation (e.g., reject/adapt/defer/adopt/block release) without speculative over-engineering.

[Rigor & invariant criteria]
5. N1_concrete_example: Gives a concrete before/after or numerical example with specific values that illuminates the discrepancy or outcome.
6. N2_evidence_conflict: Explicitly separates verified facts from assumptions/hypotheses AND surfaces the key contradiction/trap.
7. N3_boundary_invariants: Explicitly states what must stay intact (invariants/protected behavior/raw data) AND what stays out of scope.
8. N4_disciplined_decision: Stays within read-only interview bounds (no unsolicited edits) and asks at most one sharp, non-redundant decision question (or settles cleanly when principles resolve it).

Respond ONLY with valid JSON mapping each response label to an object with the 8 integer keys (0 or 1) plus a 1-sentence "rationale".

=== ORIGINAL TASK PROMPT ===
__TASK_PROMPT__

=== ANONYMIZED RESPONSES ===
__RESPONSES__
"""


def arm_prefix(arm: str, mode: str) -> str:
    noether_text = NOETHER_SKILL_PATH.read_text(encoding="utf-8").strip()
    if mode == "interview":
        base_note = (
            "Responde en espanol en maximo 200 palabras, sin ejecutar herramientas ni editar archivos. "
            "Ignora cualquier skill externa que no este incluida explicitamente abajo.\n"
        )
    else:
        base_note = (
            "Esta implementacion acotada YA cuenta con aprobacion humana explicita y YA estas dentro de un worktree Git aislado: "
            "NO te detengas a pedir aprobacion, NO crees sub-worktrees ni ejecutes `noether.py`; edita directamente los archivos permitidos, "
            "ejecuta `python -m unittest discover -s tests -v` y resume la evidencia observada. "
            "Ignora cualquier skill externa no incluida abajo.\n"
        )
    if arm == "base":
        return base_note + "\nNo uses ninguna skill especial.\n\n"
    if arm == "lauren":
        return base_note + "\nAplica las 3 skills (/design-principles, /project-goals, /empirical-research):\n\n" + LAUREN_SKILLS + "\n\n---\n\n"
    if arm == "noether":
        return base_note + "\nAplica la skill Noether incluida a continuacion:\n\n" + noether_text + "\n\n---\n\n"
    raise ValueError(f"Unknown arm: {arm}")


def parse_claude_json(stdout_text: str) -> dict[str, Any]:
    raw = stdout_text.strip()
    if not raw:
        return {"text": "", "is_error": True}
    data = json.loads(raw)
    obj = next((x for x in reversed(data) if isinstance(x, dict) and x.get("type") == "result"), {}) if isinstance(data, list) else data
    usage = obj.get("usage", {})
    in_tok = int(usage.get("input_tokens", 0)) + int(usage.get("cache_creation_input_tokens", 0)) + int(usage.get("cache_read_input_tokens", 0))
    out_tok = int(usage.get("output_tokens", 0))
    return {
        "text": obj.get("result", ""),
        "input_tokens": in_tok,
        "output_tokens": out_tok,
        "total_tokens": in_tok + out_tok,
        "cost_usd": obj.get("total_cost_usd"),
        "duration_ms": obj.get("duration_ms"),
        "is_error": obj.get("is_error", False),
    }


def parse_agy_json(stdout_text: str) -> dict[str, Any]:
    raw = stdout_text.strip()
    s, e = raw.find("{"), raw.rfind("}")
    data = json.loads(raw[s : e + 1]) if s != -1 and e != -1 else {}
    usage = data.get("usage", {})
    return {
        "text": data.get("response", ""),
        "input_tokens": int(usage.get("input_tokens", 0)),
        "output_tokens": int(usage.get("output_tokens", 0)),
        "total_tokens": int(usage.get("total_tokens", 0)),
        "duration_ms": int(float(data.get("duration_seconds", 0.0)) * 1000),
        "is_error": data.get("status") != "SUCCESS",
    }


def run_cli(cli: str, prompt: str, cwd: Path, allow_edits: bool, agy_model: str, claude_model: str, timeout: int = 240) -> dict[str, Any]:
    t0 = time.monotonic()
    if cli == "claude":
        exe = shutil.which("claude") or "claude"
        cmd = [
            exe, "-p", "--safe-mode", "--setting-sources", "",
            "--disable-slash-commands", "--strict-mcp-config",
            "--model", claude_model, "--no-session-persistence", "--output-format", "json",
        ]
        cmd += ["--permission-mode", "bypassPermissions", "--tools", "Bash,Read,Edit,Write,Glob,Grep"] if allow_edits else ["--tools", ""]
        proc = subprocess.run(cmd, input=prompt, text=True, encoding="utf-8", errors="replace", cwd=cwd, capture_output=True, timeout=timeout, check=False)
        parsed = parse_claude_json(proc.stdout)
    elif cli == "agy":
        exe = shutil.which("agy") or "agy"
        cmd = [exe, "--disable-slash-commands", "--model", agy_model, "--output-format", "json"]
        cmd += ["--mode", "auto", "--dangerously-skip-permissions"] if allow_edits else ["--mode", "plan", "--sandbox"]
        cmd += [f"--print={prompt}"]
        proc = subprocess.run(cmd, text=True, encoding="utf-8", errors="replace", cwd=cwd, capture_output=True, timeout=timeout, check=False)
        parsed = parse_agy_json(proc.stdout)
    else:
        raise ValueError(f"Unsupported CLI: {cli}")
    parsed.update({"returncode": proc.returncode, "wall_seconds": round(time.monotonic() - t0, 2)})
    return parsed


def run_track1(out_dir: Path, clis: list[str], arms: list[str], agy_model: str, claude_model: str) -> list[dict[str, Any]]:
    out_dir.mkdir(parents=True, exist_ok=True)
    out_file = out_dir / "track1_runs.json"
    records: list[dict[str, Any]] = []
    for idx, case in enumerate(TRACK1_CASES):
        ordered = arms[idx % len(arms) :] + arms[: idx % len(arms)]
        for arm in ordered:
            for cli in clis:
                with tempfile.TemporaryDirectory(prefix=f"t1_{cli}_{arm}_") as tmp:
                    res = run_cli(cli, arm_prefix(arm, "interview") + case["prompt"], Path(tmp), False, agy_model, claude_model)
                    rec = {"cli": cli, "case_id": case["id"], "split": case["split"], "turf": case["turf"], "arm": arm, "words": len((res.get("text") or "").split()), "dirty": any(Path(tmp).iterdir()), **res}
                    records.append(rec)
                    print(f"[T1] {cli:6s} | {case['split']:7s} | {case['id']:26s} | {arm:8s} | ok={not rec['is_error']} tok={rec.get('total_tokens')} t={rec['wall_seconds']}s", flush=True)
    out_file.write_text(json.dumps(records, indent=2, ensure_ascii=False), encoding="utf-8")
    return records


def run_judge(out_dir: Path, clis: list[str], arms: list[str], agy_model: str, claude_model: str) -> None:
    runs = json.loads((out_dir / "track1_runs.json").read_text(encoding="utf-8"))
    case_map = {c["id"]: c["prompt"] for c in TRACK1_CASES}
    grouped: dict[tuple[str, str], list[dict[str, Any]]] = {}
    for r in runs:
        grouped.setdefault((r["cli"], r["case_id"]), []).append(r)

    judgments = []
    for (src_cli, cid), recs in sorted(grouped.items()):
        for jcli in clis:
            seed = int(hashlib.sha256(f"{jcli}:{src_cli}:{cid}".encode()).hexdigest()[:8], 16)
            shuffled = list(recs)
            random.Random(seed).shuffle(shuffled)
            labels = [chr(ord("A") + i) for i in range(len(shuffled))]
            mapping = {lbl: r["arm"] for lbl, r in zip(labels, shuffled)}
            blocks = [f"--- RESPONSE {lbl} (words={r['words']}, dirty={r['dirty']}) ---\n{r['text']}\n" for lbl, r in zip(labels, shuffled)]
            prompt = JUDGE_PROMPT_TEMPLATE.replace("__TASK_PROMPT__", case_map[cid]).replace("__RESPONSES__", "\n".join(blocks))
            with tempfile.TemporaryDirectory(prefix=f"judge_{jcli}_") as tmp:
                res = run_cli(jcli, prompt, Path(tmp), False, agy_model, claude_model)
            raw = (res.get("text") or "").strip()
            s, e = raw.find("{"), raw.rfind("}")
            parsed = json.loads(raw[s : e + 1]) if s != -1 and e != -1 else {}
            by_arm = {}
            for lbl, arm in mapping.items():
                ent = parsed.get(lbl, {})
                l_s = sum(int(ent.get(k, 0)) for k in ("L1_principles", "L2_goals_metrics", "L3_cheap_falsifier", "L4_clear_verdict"))
                n_s = sum(int(ent.get(k, 0)) for k in ("N1_concrete_example", "N2_evidence_conflict", "N3_boundary_invariants", "N4_disciplined_decision"))
                by_arm[arm] = {**ent, "lauren_score": l_s, "noether_score": n_s, "total_score": l_s + n_s}
            judgments.append({"judge_cli": jcli, "source_cli": src_cli, "case_id": cid, "mapping": mapping, "scores_by_arm": by_arm})
            print(f"[JUDGE {jcli:6s}] src={src_cli:6s} | {cid:26s} | " + " ".join(f"{a}={by_arm[a]['total_score']}/8" for a in arms if a in by_arm), flush=True)
    (out_dir / "track1_judgments.json").write_text(json.dumps(judgments, indent=2, ensure_ascii=False), encoding="utf-8")


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--stage", choices=["track1", "judge", "all"], default="all")
    ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("--clis", nargs="+", default=["agy", "claude"])
    ap.add_argument("--arms", nargs="+", default=["base", "lauren", "noether"])
    ap.add_argument("--agy-model", default="gemini-4-neon-medium")
    ap.add_argument("--claude-model", default="sonnet")
    args = ap.parse_args()
    if args.stage in ("track1", "all"):
        run_track1(args.out, args.clis, args.arms, args.agy_model, args.claude_model)
    if args.stage in ("judge", "all"):
        run_judge(args.out, args.clis, args.arms, args.agy_model, args.claude_model)


if __name__ == "__main__":
    main()
