---
name: noether-audit
description: "Run or prepare an independent Noether audit for a task (04_AUDIT_REPORT.md). Use when the user invokes /noether-audit or asks to audit an existing Noether task against its contract and recorded checks."
---

# Noether Audit

Perform or dispatch an independent audit for the target Noether task.

1. Resolve `../noether/scripts/noether.py` relative to this `SKILL.md` (or use `noether` on PATH) and run commands from the original project root.
2. If no task ID is provided, run `noether status` to list tasks and ask which task to audit.
3. Generate the audit packet with `noether audit --task ID` (append `--compact` on tight local context windows; automatic when `execution=local`).
4. Never simulate an independent audit in the builder's conversation. Hand the generated `.noether/ID/04_AUDIT_REPORT.md.request.md` to a clean independent session (or run this command inside a fresh session).
5. The auditor must not edit product files, must ground every claim in real `STEP-xx` evidence, must output one verdict line per contract invariant (`INV-xx: PASS|VERIFIED|FAIL|UNTESTABLE`), and must end with a standalone `PASS` or `FAIL_CLOSED` saved to `.noether/ID/04_AUDIT_REPORT.md`.
