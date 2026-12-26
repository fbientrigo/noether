import json
import subprocess
import sys
import tempfile
import time
import unittest
from pathlib import Path

SCRIPT = Path(__file__).parents[1] / "skills/noether/scripts/noether.py"


class EvidenceTests(unittest.TestCase):
    def repo(self):
        tmp = tempfile.TemporaryDirectory()
        root = Path(tmp.name)
        subprocess.run(["git", "init", "-q"], cwd=root, check=True)
        for args in (
            ("config", "user.email", "x@y.invalid"),
            ("config", "user.name", "Test"),
        ):
            subprocess.run(["git", *args], cwd=root, check=True)
        (root / "tracked.txt").write_text("seed\n")
        subprocess.run(["git", "add", "tracked.txt"], cwd=root, check=True)
        subprocess.run(["git", "commit", "-qm", "seed"], cwd=root, check=True)
        return tmp, root

    def cli(self, root, *args):
        return subprocess.run(
            [sys.executable, str(SCRIPT), *args],
            cwd=root,
            capture_output=True,
            text=True,
        )

    def setup_task(self, root):
        self.assertEqual(self.cli(root, "init", "--task", "t").returncode, 0)
        contract = root / ".noether/t/01_CONTRACT.md"
        contract.write_text(
            contract.read_text()
            .replace("Describe the outcome.", "Preserve the tracked project behavior.")
            .replace(
                "- [ ] Define observable success", "- [ ] Tracked file remains readable"
            )
        )
        self.assertEqual(self.cli(root, "approve", "--task", "t").returncode, 0)
        self.assertEqual(self.cli(root, "build", "--task", "t").returncode, 0)

    def test_timeout_records_failure_and_logs(self):
        tmp, root = self.repo()
        with tmp:
            self.setup_task(root)
            result = self.cli(
                root,
                "run",
                "--task",
                "t",
                "--timeout",
                "2",
                "--",
                sys.executable,
                "-c",
                "import time; print('started', flush=True); time.sleep(20)",
            )
            self.assertEqual(result.returncode, 124)
            step = json.loads((root / ".noether/t/02_RUN_MANIFEST.json").read_text())[
                "steps"
            ][0]
            self.assertTrue(step["timed_out"])
            self.assertEqual(step["exit_code"], 124)
            self.assertIn(
                "started", (root / ".noether/t/STEP-01.stdout.log").read_text()
            )
            self.assertEqual(
                self.cli(
                    root,
                    "run",
                    "--task",
                    "t",
                    "--timeout",
                    "nan",
                    "--",
                    sys.executable,
                    "-c",
                    "pass",
                ).returncode,
                2,
            )

    def test_ignored_explicit_output_is_hashed_and_ignored_tree_is_omitted(self):
        tmp, root = self.repo()
        with tmp:
            self.setup_task(root)
            wt = root / ".noether/t/worktree"
            (wt / ".gitignore").write_text("cache/\nresult.bin\n")
            (wt / "cache").mkdir()
            (wt / "cache/blob").write_text("large")
            result = self.cli(
                root,
                "run",
                "--task",
                "t",
                "--output",
                "result.bin",
                "--",
                sys.executable,
                "-c",
                "from pathlib import Path; Path('result.bin').write_text('ok')",
            )
            self.assertEqual(result.returncode, 0, result.stderr)
            step = json.loads((root / ".noether/t/02_RUN_MANIFEST.json").read_text())[
                "steps"
            ][0]
            self.assertIn("result.bin", step["parameters"]["explicit_outputs"])
            self.assertNotIn("cache/blob", step["changed_paths"])
            d = root / ".noether/t"
            (d / "04_AUDIT_REPORT.md").write_text("STEP-01\nPASS\n")
            (d / "05_BRIEF.md").write_text("STEP-01\n")
            (wt / "result.bin").write_text("tampered")
            validation = self.cli(root, "validate", "--task", "t")
            self.assertEqual(validation.returncode, 1)
            self.assertIn("fingerprint is stale", validation.stdout)

    def test_task_lock_blocks_competing_mutation(self):
        tmp, root = self.repo()
        with tmp:
            self.setup_task(root)
            proc = subprocess.Popen(
                [
                    sys.executable,
                    str(SCRIPT),
                    "run",
                    "--task",
                    "t",
                    "--",
                    sys.executable,
                    "-c",
                    "from pathlib import Path; import time; Path('../../../.ready').write_text('1'); "
                    "exec(\"while not Path('../../../.release').exists(): time.sleep(.01)\")",
                ],
                cwd=root,
            )
            ready = root / ".ready"
            for _ in range(1000):
                if ready.exists():
                    break
                time.sleep(0.01)
            try:
                self.assertTrue(ready.exists(), "the first check did not start")
                blocked = self.cli(root, "approve", "--task", "t")
                self.assertEqual(blocked.returncode, 2)
                self.assertIn("locked", blocked.stderr)
            finally:
                (root / ".release").write_text("go")
                self.assertEqual(proc.wait(timeout=20), 0)


if __name__ == "__main__":
    unittest.main()
