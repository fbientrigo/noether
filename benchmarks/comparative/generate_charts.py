"""Generate crisp, mathematically exact English SVG benchmark charts from benchmarks/comparative/results_summary.json."""
from __future__ import annotations

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SUMMARY = json.loads((ROOT / "benchmarks/comparative/results_summary.json").read_text(encoding="utf-8"))
ASSETS = ROOT / "assets"
ASSETS.mkdir(parents=True, exist_ok=True)


def make_scores_svg() -> str:
    rows = [
        ("Overall (6 cases)", SUMMARY["round2_all_6_cases"]["arms"]),
        ("Dev split (4 cases)", SUMMARY["round2_dev_4_cases"]["arms"]),
        ("Unseen holdout (2 cases)", SUMMARY["round2_holdout_2_cases"]["arms"]),
        ("agy (Gemini Neon Med)", SUMMARY["round2_by_source_cli"]["agy"]["arms"]),
        ("claude (Sonnet 5.5)", SUMMARY["round2_by_source_cli"]["claude"]["arms"]),
    ]
    series = [
        ("noether_v2", "Noether (latest)", "#22D3EE", "#ECFEFF", True),
        ("noether_v1", "Noether v1.1.0", "#38BDF8", "#BAE6FD", False),
        ("lauren", "3-skill pattern (Lauren Tan)", "#A78BFA", "#DDD6FE", False),
        ("base", "No skill (baseline)", "#64748B", "#CBD5E1", False),
    ]

    width = 880
    height = 510
    left_x = 248
    bar_max_w = 530
    start_y = 112
    group_h = 74
    bar_h = 12
    bar_gap = 4

    parts = [
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {width} {height}" width="{width}" height="{height}" role="img" aria-label="Noether benchmark scores compared against no-skill baseline and Lauren Tan 3-skill pattern">',
        "  <defs>",
        '    <linearGradient id="bg" x1="0" y1="0" x2="1" y2="1">',
        '      <stop offset="0%" stop-color="#0B1120"/>',
        '      <stop offset="100%" stop-color="#111827"/>',
        "    </linearGradient>",
        '    <linearGradient id="cyanBar" x1="0" y1="0" x2="1" y2="0">',
        '      <stop offset="0%" stop-color="#06B6D4"/>',
        '      <stop offset="100%" stop-color="#22D3EE"/>',
        "    </linearGradient>",
        "  </defs>",
        f'  <rect width="{width}" height="{height}" rx="16" fill="url(#bg)" stroke="#1E293B" stroke-width="1.5"/>',
        '  <text x="32" y="42" fill="#F8FAFC" font-family="system-ui,-apple-system,Segoe UI,Roboto,sans-serif" font-size="20" font-weight="700">Noether vs. baseline and 3-skill pattern (Lauren Tan)</text>',
        '  <text x="32" y="64" fill="#94A3B8" font-family="system-ui,-apple-system,Segoe UI,Roboto,sans-serif" font-size="12.5">Blinded cross-model judging (agy + claude) · 24 evaluations × 8 symmetric criteria · share of points earned</text>',
    ]

    lx = 32
    offsets = [160, 155, 225, 160]
    for (key, label, color, _, bold), step in zip(series, offsets):
        parts.append(f'  <rect x="{lx}" y="79" width="12" height="12" rx="3" fill="{color}"/>')
        fw = "700" if bold else "500"
        tc = "#F8FAFC" if bold else "#CBD5E1"
        parts.append(f'  <text x="{lx + 18}" y="89.5" fill="{tc}" font-family="system-ui,-apple-system,Segoe UI,Roboto,sans-serif" font-size="12" font-weight="{fw}">{label}</text>')
        lx += step

    for pct in (0, 25, 50, 75, 100):
        gx = left_x + bar_max_w * (pct / 100)
        dash = "" if pct == 0 else ' stroke-dasharray="3,4"'
        parts.append(f'  <line x1="{gx:.1f}" y1="{start_y - 8}" x2="{gx:.1f}" y2="{start_y + len(rows)*group_h - 14}" stroke="#1E293B"{dash} stroke-width="1"/>')
        parts.append(f'  <text x="{gx:.1f}" y="{height - 16}" text-anchor="middle" fill="#64748B" font-family="ui-monospace,SFMono-Regular,Consolas,monospace" font-size="11">{pct}%</text>')

    for r_idx, (row_label, arms_data) in enumerate(rows):
        gy = start_y + r_idx * group_h
        parts.append(f'  <text x="32" y="{gy + 33}" fill="#E2E8F0" font-family="system-ui,-apple-system,Segoe UI,Roboto,sans-serif" font-size="13" font-weight="600">{row_label}</text>')
        for s_idx, (key, _, color, text_col, bold) in enumerate(series):
            by = gy + s_idx * (bar_h + bar_gap)
            pct = float(arms_data[key]["pct"])
            bw = max(2.0, bar_max_w * (pct / 100.0))
            fill = "url(#cyanBar)" if bold else color
            opacity = "1.0" if bold else ("0.85" if key != "base" else "0.75")
            parts.append(f'  <rect x="{left_x}" y="{by}" width="{bw:.1f}" height="{bar_h}" rx="3.5" fill="{fill}" opacity="{opacity}"/>')
            fw = "700" if bold else "500"
            parts.append(f'  <text x="{left_x + bw + 10:.1f}" y="{by + 10}" fill="{text_col}" font-family="ui-monospace,SFMono-Regular,Consolas,monospace" font-size="11.5" font-weight="{fw}">{pct:.1f}%</text>')

    parts.append("</svg>\n")
    return "\n".join(parts)


def make_criteria_svg() -> str:
    arms_data = SUMMARY["round2_all_6_cases"]["arms"]
    criteria = [
        ("N1_concrete_example", "Before/after example"),
        ("N2_evidence_conflict", "Facts vs. assumptions"),
        ("N3_boundary_invariants", "Invariants and scope"),
        ("N4_disciplined_decision", "Decision discipline"),
        ("L1_principles", "Design principles"),
        ("L2_goals_metrics", "Goals and guardrails"),
        ("L3_cheap_falsifier", "Cheapest falsifier"),
        ("L4_clear_verdict", "Triage verdict"),
    ]
    series = [
        ("noether_v2", "Noether (latest)", "#22D3EE", "#ECFEFF", True),
        ("lauren", "3-skill pattern (Lauren Tan)", "#A78BFA", "#DDD6FE", False),
        ("base", "No skill (baseline)", "#64748B", "#CBD5E1", False),
    ]

    width = 880
    height = 515
    left_x = 248
    bar_max_w = 530
    start_y = 112
    group_h = 46
    bar_h = 10
    bar_gap = 3

    parts = [
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {width} {height}" width="{width}" height="{height}" role="img" aria-label="Per-criterion breakdown across 24 blinded evaluations">',
        "  <defs>",
        '    <linearGradient id="bg2" x1="0" y1="0" x2="1" y2="1">',
        '      <stop offset="0%" stop-color="#0B1120"/>',
        '      <stop offset="100%" stop-color="#111827"/>',
        "    </linearGradient>",
        '    <linearGradient id="cyanBar2" x1="0" y1="0" x2="1" y2="0">',
        '      <stop offset="0%" stop-color="#06B6D4"/>',
        '      <stop offset="100%" stop-color="#22D3EE"/>',
        "    </linearGradient>",
        "  </defs>",
        f'  <rect width="{width}" height="{height}" rx="16" fill="url(#bg2)" stroke="#1E293B" stroke-width="1.5"/>',
        '  <text x="32" y="42" fill="#F8FAFC" font-family="system-ui,-apple-system,Segoe UI,Roboto,sans-serif" font-size="20" font-weight="700">Score by criterion (out of 24 blinded evaluations)</text>',
        '  <text x="32" y="64" fill="#94A3B8" font-family="system-ui,-apple-system,Segoe UI,Roboto,sans-serif" font-size="12.5">Noether hits 24 of 24 on five of eight criteria (examples, invariants, goals, falsifier, and triage verdict)</text>',
    ]

    lx = 32
    offsets = [175, 235, 175]
    for (key, label, color, _, bold), step in zip(series, offsets):
        parts.append(f'  <rect x="{lx}" y="79" width="12" height="12" rx="3" fill="{color}"/>')
        fw = "700" if bold else "500"
        tc = "#F8FAFC" if bold else "#CBD5E1"
        parts.append(f'  <text x="{lx + 18}" y="89.5" fill="{tc}" font-family="system-ui,-apple-system,Segoe UI,Roboto,sans-serif" font-size="12" font-weight="{fw}">{label}</text>')
        lx += step

    for val in (0, 6, 12, 18, 24):
        gx = left_x + bar_max_w * (val / 24.0)
        dash = "" if val == 0 else ' stroke-dasharray="3,4"'
        parts.append(f'  <line x1="{gx:.1f}" y1="{start_y - 6}" x2="{gx:.1f}" y2="{start_y + len(criteria)*group_h - 10}" stroke="#1E293B"{dash} stroke-width="1"/>')
        parts.append(f'  <text x="{gx:.1f}" y="{height - 14}" text-anchor="middle" fill="#64748B" font-family="ui-monospace,SFMono-Regular,Consolas,monospace" font-size="11">{val}</text>')

    for idx, (cid, label) in enumerate(criteria):
        gy = start_y + idx * group_h
        parts.append(f'  <text x="32" y="{gy + 21}" fill="#E2E8F0" font-family="system-ui,-apple-system,Segoe UI,Roboto,sans-serif" font-size="13" font-weight="600">{label}</text>')
        for s_idx, (key, _, color, text_col, bold) in enumerate(series):
            by = gy + s_idx * (bar_h + bar_gap)
            v = int(arms_data[key]["by_criterion"][cid])
            bw = max(2.0, bar_max_w * (v / 24.0))
            fill = "url(#cyanBar2)" if bold else color
            opacity = "1.0" if bold else ("0.85" if key != "base" else "0.7")
            parts.append(f'  <rect x="{left_x}" y="{by}" width="{bw:.1f}" height="{bar_h}" rx="3" fill="{fill}" opacity="{opacity}"/>')
            fw = "700" if bold else "500"
            parts.append(f'  <text x="{left_x + bw + 10:.1f}" y="{by + 8.5}" fill="{text_col}" font-family="ui-monospace,SFMono-Regular,Consolas,monospace" font-size="11" font-weight="{fw}">{v}</text>')

    parts.append("</svg>\n")
    return "\n".join(parts)


def main() -> None:
    (ASSETS / "benchmark-scores.svg").write_text(make_scores_svg(), encoding="utf-8")
    (ASSETS / "benchmark-criteria.svg").write_text(make_criteria_svg(), encoding="utf-8")
    print("Generated English SVG charts in", ASSETS)


if __name__ == "__main__":
    main()
