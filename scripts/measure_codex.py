#!/usr/bin/env python3
"""Summarize token usage from one or more `codex exec --json` logs."""

import argparse
import json
import sys
from pathlib import Path


FIELDS = ("input_tokens", "cached_input_tokens", "output_tokens")


def measure(path: Path) -> dict:
    totals = dict.fromkeys(FIELDS, 0)
    active_turn = False
    has_completed_turn = False
    with path.open(encoding="utf-8") as stream:
        for line_no, line in enumerate(stream, 1):
            try:
                event = json.loads(line)
            except json.JSONDecodeError as exc:
                raise ValueError(f"{path}:{line_no}: invalid JSON") from exc
            if not isinstance(event, dict):
                raise ValueError(f"{path}:{line_no}: expected JSON object")
            event_type = event.get("type")
            if event_type == "turn.started":
                if active_turn:
                    raise ValueError(
                        f"{path}:{line_no}: turn started before previous turn completed"
                    )
                active_turn = True
            elif event_type == "turn.completed":
                usage = event.get("usage")
                if not isinstance(usage, dict):
                    raise ValueError(f"{path}:{line_no}: missing usage")
                turn_usage = {}
                for key in FIELDS:
                    value = usage.get(key)
                    if (
                        not isinstance(value, int)
                        or isinstance(value, bool)
                        or value < 0
                    ):
                        raise ValueError(f"{path}:{line_no}: missing or invalid {key}")
                    turn_usage[key] = value
                if turn_usage["cached_input_tokens"] > turn_usage["input_tokens"]:
                    raise ValueError(
                        f"{path}:{line_no}: cached_input_tokens exceeds input_tokens"
                    )
                for key in FIELDS:
                    totals[key] += turn_usage[key]
                active_turn = False
                has_completed_turn = True
            elif event_type == "error":
                raise ValueError(f"{path}:{line_no}: Codex error event")
            elif event_type == "turn.failed":
                raise ValueError(f"{path}:{line_no}: Codex turn failed")
            elif event_type == "item.completed":
                item = event.get("item", {})
                if (
                    isinstance(item, dict)
                    and item.get("type") == "error"
                    and item.get("severity") != "warning"
                ):
                    raise ValueError(f"{path}:{line_no}: Codex error item")
    if active_turn or not has_completed_turn:
        raise ValueError(f"{path}: incomplete session, no turn.completed event")
    return {
        "file": str(path),
        **totals,
        "total_tokens": totals["input_tokens"] + totals["output_tokens"],
    }


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("logs", nargs="+", type=Path)
    args = parser.parse_args(argv)
    try:
        rows = [measure(path) for path in args.logs]
    except (OSError, ValueError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2
    total = {key: sum(row[key] for row in rows) for key in FIELDS}
    result = {
        "files": rows,
        "total": {
            **total,
            "total_tokens": total["input_tokens"] + total["output_tokens"],
        },
    }
    print(json.dumps(result, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
