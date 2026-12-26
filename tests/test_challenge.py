"""Black-box checks using real repositories, valid controls and deliberate mutations."""

import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

SCRIPT = Path(__file__).resolve().parents[1] / "skills/noether/scripts/noether.py"
PROTECTED = "src/a\u00f1o de c\u00e1lculo/\u8a66\u9a13.txt"


class WorkflowChallenge(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory(prefix="two tasks ")
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.git(self.root, "init", "-q")
        self.git(self.root, "config", "user.email", "test@example.invalid")
        self.git(self.root, "config", "user.name", "Noether tests")
        self.git(self.root, "config", "core.quotePath", "true")
        self.git(self.root, "config", "commit.gpgSign", "false")
        f = self.root / PROTECTED
        f.parent.mkdir(parents=True)
        f.write_bytes(b"reference\n")
        (self.root / "model.txt").write_bytes(b"v1\n")
        self.git(self.root, "add", ".")
        self.git(self.root, "commit", "-qm", "initial")

    def git(self, cwd, *args):
        subprocess.run(
            ["git", *args], cwd=cwd, capture_output=True, check=True, timeout=20
        )

    def cli(self, task, name, *args, success=True):
        p = subprocess.run(
            [sys.executable, str(SCRIPT), name, "--task", task, *args],
            cwd=self.root,
            capture_output=True,
            timeout=30,
        )
        self.assertNotIn(b"Traceback", p.stderr)
        self.assertEqual(
            p.returncode == 0, success, (name, p.returncode, p.stdout, p.stderr)
        )
        return p

    def ready(self, task, mode="standard"):
        self.cli(task, "init", "--mode", mode)
        d = self.root / ".noether" / task
        c = d / "01_CONTRACT.md"
        text = c.read_text(encoding="utf8")
        text = text.replace("Describe the outcome.", "Exercise the numerical model.")
        text = text.replace("Define observable success", "Print the model version.")
        text = text.replace(
            "## Protected paths\n- None", "## Protected paths\n- " + PROTECTED
        )
        text = text.replace(
            "## Invariants\n- None", "## Invariants\n- INV-01 Preserve reference values"
        )
        self.assertIn(PROTECTED, text)
        c.write_text(text, encoding="utf8")
        self.cli(task, "approve")
        self.cli(task, "build")
        return d / "worktree"

    def check_model(self, task):
        self.cli(
            task,
            "run",
            "--input",
            "model.txt",
            "--",
            sys.executable,
            "-c",
            'from pathlib import Path; print(Path("model.txt").read_text())',
        )
        d = self.root / ".noether" / task
        audit = d / "04_AUDIT_REPORT.md"
        audit.write_bytes(b"INV-01: VERIFIED\nSTEP-01 model.txt checked\nPASS\n")
        (d / "05_BRIEF.md").write_bytes(b"STEP-01 checked model.txt\n")
        return audit

    def test_staged_rename_with_quoted_path_and_independent_task(self):
        first = self.ready("first")
        second = self.ready("second")
        # One task stages a rename, the other keeps the identical base file.
        (first / PROTECTED).rename(first / "relocated.txt")
        self.git(first, "add", "-A")
        self.check_model("first")
        self.check_model("second")
        self.cli("second", "validate")
        self.assertTrue((second / PROTECTED).exists())
        self.cli("first", "validate", success=False)

    def test_scientific_mode_cannot_be_downgraded_by_reinitializing(self):
        wt = self.ready("science", "scientific")
        (wt / "model.txt").write_bytes(b"v2\n")
        self.check_model("science")
        self.cli("science", "validate", success=False)
        self.cli("science", "init", "--mode", "standard", success=False)
        self.cli("science", "validate", success=False)

    def test_duplicate_verdict_both_orders_and_negative_prose(self):
        self.ready("review")
        report = self.check_model("review")
        self.cli("review", "validate")
        for verdicts in [
            "INV-01: VERIFIED\nINV-01: fail",
            "INV-01: untestable\nINV-01: PASS",
            "INV-01: PASS\nINV-01: PASS",
            "INV-01: PASS\nfail_closed",
        ]:
            with self.subTest(verdicts=verdicts):
                report.write_text(
                    verdicts + "\nSTEP-01 model.txt\nPASS\n", encoding="utf8"
                )
                self.cli("review", "validate", success=False)

    def test_second_step_does_not_cover_first_after_implementation_change(self):
        wt = self.ready("versions")
        report = self.check_model("versions")
        self.cli("versions", "validate")
        (wt / "model.txt").write_bytes(b"v2\n")
        p = subprocess.run(
            [
                sys.executable,
                str(SCRIPT),
                "run",
                "--task",
                "versions",
                "--",
                sys.executable,
                "-c",
                "pass",
            ],
            cwd=self.root,
            capture_output=True,
            timeout=30,
        )
        self.assertNotIn(b"Traceback", p.stderr)
        if p.returncode == 0:
            report.write_bytes(b"INV-01: VERIFIED\nSTEP-01 STEP-02 model.txt\nPASS\n")
            (report.parent / "05_BRIEF.md").write_bytes(b"STEP-01 STEP-02 model.txt\n")
        self.cli("versions", "validate", success=False)

    def test_manual_packets_do_not_spend_automatic_retries(self):
        wt = self.ready("handoff")
        d = wt.parent
        (wt / "new feature.py").write_text(
            "print('new file evidence')", encoding="utf8"
        )
        (wt / "data.bin").write_bytes(b"\0never inline")
        (wt / "large.txt").write_bytes(b"x" * 65536)
        self.check_model("handoff")
        for _ in range(4):
            self.cli("handoff", "audit")
        self.cli("handoff", "validate", success=False)
        request = (d / "audit.request.md").read_text(encoding="utf8")
        self.assertIn("new file evidence", request)
        self.assertIn("data.bin", request)
        self.assertIn("large.txt", request)
        self.assertNotIn("never inline", request)
        self.assertNotIn("x" * 65536, request)
        self.assertFalse((d / "05_BRIEF.md").exists())
        self.assertFalse((d / "04_AUDIT_REPORT.md").exists())
        command = f'"{sys.executable}" -c "print(123)"'
        for _ in range(3):
            self.cli("handoff", "audit", "--command-template", command)
        self.cli("handoff", "audit", "--command-template", command, success=False)
        self.assertEqual((d / "04_AUDIT_REPORT.md").read_text().strip(), "123")

    def test_failed_automatic_audits_spend_three_attempt_cap_before_archiving(self):
        wt = self.ready("failed-audits")
        d = wt.parent
        self.check_model("failed-audits")
        command = f'"{sys.executable}" -c "raise SystemExit(7)"'
        for _ in range(3):
            self.cli(
                "failed-audits", "audit", "--command-template", command, success=False
            )
        state = __import__("json").loads((d / "audit-state.json").read_text())
        self.assertEqual(state["count"], 3)
        report = d / "04_AUDIT_REPORT.md"
        report.write_text("keep current report")
        rejected = self.cli(
            "failed-audits", "audit", "--command-template", command, success=False
        )
        self.assertIn(b"retry limit", rejected.stderr)
        self.assertEqual(report.read_text(), "keep current report")

    def test_failed_audit_launches_spend_three_attempt_cap(self):
        d = self.ready("failed-launches").parent
        self.check_model("failed-launches")
        command = f'"{(self.root / "missing-auditor.exe").as_posix()}"'
        for count in range(1, 4):
            failed = self.cli(
                "failed-launches", "audit", "--command-template", command, success=False
            )
            self.assertEqual(failed.returncode, 2)
            self.assertNotIn(b"retry limit", failed.stderr)
            state = __import__("json").loads((d / "audit-state.json").read_text())
            self.assertEqual(state["count"], count)
        rejected = self.cli(
            "failed-launches", "audit", "--command-template", command, success=False
        )
        self.assertIn(b"retry limit", rejected.stderr)

    def test_run_rejects_tracked_source_mutation_even_when_declared_output(self):
        wt = self.ready("mutating-step")
        result = self.cli(
            "mutating-step",
            "run",
            "--output",
            "model.txt",
            "--",
            sys.executable,
            "-c",
            'from pathlib import Path; Path("model.txt").write_text("v2\\n")',
            success=False,
        )
        self.assertEqual(result.returncode, 1)
        step = __import__("json").loads(
            (wt.parent / "02_RUN_MANIFEST.json").read_text()
        )["steps"][-1]
        self.assertEqual(step["implementation_mutation"], ["model.txt"])
        self.cli("mutating-step", "validate", success=False)

    def test_flags_and_empty_contract_rejected(self):
        for cmd in ("align", "validate"):
            self.assertIn(
                b"unrecognized arguments",
                self.cli("dummy", cmd, "--agent", "pi", success=False).stderr,
            )
        for mode in ["scientific", "standard"]:
            self.cli(mode, "init", "--mode", mode)
            self.cli(mode, "approve", success=False)
            self.assertFalse((self.root / ".noether" / mode / "approval.json").exists())

    def test_ignored_input_preserved_across_different_step_arguments(self):
        wt = self.ready("experiment")
        (wt / ".gitignore").write_text("data.csv\ncache/\n")
        (wt / "data.csv").write_bytes(b"1,2")
        (wt / "cache").mkdir()
        self.cli(
            "experiment",
            "run",
            "--input",
            "data.csv",
            "--",
            sys.executable,
            "-c",
            "pass",
        )
        (wt / "cache" / "ignored").write_bytes(b"negligible")
        self.cli("experiment", "run", "--", sys.executable, "-c", "pass")
        (wt.parent / "04_AUDIT_REPORT.md").write_bytes(
            b"INV-01: VERIFIED\nSTEP-01 STEP-02 model.txt\nPASS\n"
        )
        (wt.parent / "05_BRIEF.md").write_bytes(b"STEP-01 STEP-02 model.txt\n")
        self.cli("experiment", "validate")
        (wt / "data.csv").write_bytes(b"1,3")
        self.cli("experiment", "validate", success=False)
