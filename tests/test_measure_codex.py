import json
import tempfile
import unittest
from pathlib import Path

from scripts.measure_codex import measure


class MeasureCodexTests(unittest.TestCase):
    def log(self, events):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        path = Path(folder.name) / "run.jsonl"
        path.write_text(
            "".join(json.dumps(event) + "\n" for event in events), encoding="utf-8"
        )
        return path

    def test_sums_completed_turns_and_ignores_warnings(self):
        path = self.log(
            [
                {"type": "warning", "message": "ignored"},
                {
                    "type": "turn.completed",
                    "usage": {
                        "input_tokens": 10,
                        "cached_input_tokens": 4,
                        "output_tokens": 3,
                        "reasoning_tokens": 2,
                    },
                },
                {
                    "type": "turn.completed",
                    "usage": {
                        "input_tokens": 5,
                        "cached_input_tokens": 1,
                        "output_tokens": 2,
                    },
                },
            ]
        )
        row = measure(path)
        self.assertEqual(
            (
                row["input_tokens"],
                row["cached_input_tokens"],
                row["output_tokens"],
                row["total_tokens"],
            ),
            (15, 5, 5, 20),
        )

    def test_rejects_missing_or_negative_usage(self):
        for usage in (
            {"input_tokens": 1, "output_tokens": 1},
            {"input_tokens": -1, "cached_input_tokens": 0, "output_tokens": 1},
        ):
            with self.subTest(usage=usage), self.assertRaises(ValueError):
                measure(self.log([{"type": "turn.completed", "usage": usage}]))

    def test_rejects_error_and_incomplete_session(self):
        with self.assertRaises(ValueError):
            measure(self.log([{"type": "error"}]))
        with self.assertRaises(ValueError):
            measure(self.log([{"type": "item.completed"}]))

    def test_rejects_unclosed_started_turn(self):
        with self.assertRaisesRegex(ValueError, "incomplete session"):
            measure(
                self.log(
                    [
                        {
                            "type": "turn.completed",
                            "usage": {
                                "input_tokens": 1,
                                "cached_input_tokens": 0,
                                "output_tokens": 1,
                            },
                        },
                        {"type": "turn.started"},
                    ]
                )
            )

    def test_rejects_error_items_but_ignores_warning_items(self):
        turn = {
            "type": "turn.completed",
            "usage": {"input_tokens": 1, "cached_input_tokens": 0, "output_tokens": 1},
        }
        measure(
            self.log(
                [
                    {
                        "type": "item.completed",
                        "item": {"type": "error", "severity": "warning"},
                    },
                    turn,
                ]
            )
        )
        with self.assertRaises(ValueError):
            measure(
                self.log(
                    [
                        {
                            "type": "item.completed",
                            "item": {"type": "error", "severity": "fatal"},
                        },
                        turn,
                    ]
                )
            )

    def test_rejects_cached_tokens_above_input(self):
        with self.assertRaisesRegex(ValueError, "exceeds"):
            measure(
                self.log(
                    [
                        {
                            "type": "turn.completed",
                            "usage": {
                                "input_tokens": 1,
                                "cached_input_tokens": 2,
                                "output_tokens": 1,
                            },
                        }
                    ]
                )
            )

    def test_rejects_invalid_cached_ratio_in_later_turn(self):
        valid = {
            "type": "turn.completed",
            "usage": {"input_tokens": 10, "cached_input_tokens": 0, "output_tokens": 1},
        }
        invalid = {
            "type": "turn.completed",
            "usage": {"input_tokens": 1, "cached_input_tokens": 2, "output_tokens": 1},
        }
        with self.assertRaisesRegex(ValueError, "exceeds"):
            measure(self.log([valid, invalid]))


if __name__ == "__main__":
    unittest.main()
