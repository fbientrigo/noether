import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

SCRIPT = Path(__file__).parents[1] / "skills/noether/scripts/noether.py"


class NoetherCliTests(unittest.TestCase):
    def repo(self):
        temp = tempfile.TemporaryDirectory()
        repo = Path(temp.name)
        subprocess.run(["git", "init", "-q"], cwd=repo, check=True)
        subprocess.run(
            ["git", "config", "user.email", "test@example.invalid"],
            cwd=repo,
            check=True,
        )
        subprocess.run(["git", "config", "user.name", "Test"], cwd=repo, check=True)
        (repo / "seed.txt").write_text("seed\n")
        subprocess.run(["git", "add", "seed.txt"], cwd=repo, check=True)
        subprocess.run(["git", "commit", "-qm", "seed"], cwd=repo, check=True)
        return temp, repo

    def invoke(self, cwd, *args):
        return subprocess.run(
            [sys.executable, str(SCRIPT), *args],
            cwd=cwd,
            capture_output=True,
            text=True,
        )

    def test_init_rejects_mode_change_and_approval_rejects_incomplete_scientific_contract(
        self,
    ):
        temp, repo = self.repo()
        with temp:
            self.assertEqual(
                self.invoke(
                    repo, "init", "--task", "sample", "--mode", "scientific"
                ).returncode,
                0,
            )
            changed = self.invoke(
                repo, "init", "--task", "sample", "--mode", "standard"
            )
            self.assertEqual(changed.returncode, 2)
            approved = self.invoke(repo, "approve", "--task", "sample")
            self.assertEqual(approved.returncode, 2)
            self.assertFalse((repo / ".noether/sample/approval.json").exists())

    def test_scientific_approval_requires_protected_paths_and_invariants(self):
        temp, repo = self.repo()
        with temp:
            self.assertEqual(
                self.invoke(
                    repo, "init", "--task", "sample", "--mode", "scientific"
                ).returncode,
                0,
            )
            contract = repo / ".noether/sample/01_CONTRACT.md"
            contract.write_text(
                contract.read_text()
                .replace(
                    "Describe the outcome.", "Measure the seeded project behavior."
                )
                .replace(
                    "- [ ] Define observable success",
                    "- [ ] Seed file remains readable",
                )
            )
            rejected = self.invoke(repo, "approve", "--task", "sample")
            self.assertEqual(rejected.returncode, 2)
            self.assertFalse((repo / ".noether/sample/approval.json").exists())

    def test_agent_options_are_limited_to_model_commands(self):
        temp, repo = self.repo()
        with temp:
            for command in ("align", "validate"):
                result = self.invoke(
                    repo, command, "--task", "sample", "--agent", "generic"
                )
                self.assertEqual(result.returncode, 2)

    def approved(self, repo, task="sample"):
        self.assertEqual(self.invoke(repo, "init", "--task", task).returncode, 0)
        contract = repo / f".noether/{task}/01_CONTRACT.md"
        contract.write_text(
            contract.read_text()
            .replace("Describe the outcome.", "Preserve the seeded project behavior.")
            .replace(
                "- [ ] Define observable success", "- [ ] Seed file remains readable"
            )
        )
        result = self.invoke(repo, "approve", "--task", task)
        self.assertEqual(result.returncode, 0, result.stderr)
        built = self.invoke(repo, "build", "--task", task)
        self.assertEqual(built.returncode, 0, built.stderr)
        return result

    def test_init_approval_and_scoped_run_manifest(self):
        temp, repo = self.repo()
        with temp:
            self.assertEqual(self.approved(repo).returncode, 0)
            result = self.invoke(
                repo,
                "run",
                "--task",
                "sample",
                "--input",
                "seed.txt",
                "--output",
                "out.txt",
                "--",
                sys.executable,
                "-c",
                "from pathlib import Path; Path('out.txt').write_text('ok')",
            )
            self.assertEqual(result.returncode, 0, result.stderr)
            manifest = json.loads(
                (repo / ".noether/sample/02_RUN_MANIFEST.json").read_text()
            )
            step = manifest["steps"][0]
            self.assertEqual(step["step_id"], "STEP-01")
            self.assertEqual(len(step["parameters"]["explicit_inputs"]["seed.txt"]), 64)
            self.assertIn("out.txt", step["changed_paths"])
            self.assertTrue(
                (repo / ".git/info/exclude").read_text().find("/.noether/") >= 0
            )

    def test_failed_check_fails_validation(self):
        temp, repo = self.repo()
        with temp:
            self.assertEqual(self.approved(repo).returncode, 0)
            result = self.invoke(
                repo,
                "run",
                "--task",
                "sample",
                "--input",
                "seed.txt",
                "--output",
                "out.txt",
                "--",
                sys.executable,
                "-c",
                "from pathlib import Path; Path('out.txt').write_text('bad'); raise SystemExit(3)",
            )
            self.assertEqual(result.returncode, 3)
            valid = self.invoke(repo, "validate", "--task", "sample")
            self.assertEqual(valid.returncode, 1)
            self.assertIn("failed checks", valid.stdout)

    def test_generic_handoff_and_path_traversal_rejected(self):
        temp, repo = self.repo()
        with temp:
            prompt = repo / "prompt.md"
            prompt.write_text("review")
            result = self.invoke(
                repo,
                "invoke",
                "--agent",
                "generic",
                "--prompt-file",
                str(prompt),
                "--output-file",
                str(repo / "report.md"),
            )
            self.assertEqual(result.returncode, 0)
            self.assertEqual((repo / "report.md.request.md").read_text(), "review")
            self.assertNotEqual(
                self.invoke(repo, "init", "--task", "../bad").returncode, 0
            )

    def test_validator_rejects_stale_or_incomplete_reports_and_retry_overflow(self):
        temp, repo = self.repo()
        with temp:
            self.assertEqual(self.approved(repo).returncode, 0)
            contract = repo / ".noether/sample/01_CONTRACT.md"
            contract.write_text(
                contract.read_text() + "\n## Invariants\n- INV-01 preserves seed\n"
            )
            self.assertEqual(
                self.invoke(repo, "validate", "--task", "sample").returncode, 1
            )
            self.assertEqual(
                self.invoke(repo, "approve", "--task", "sample").returncode, 0
            )
            # Failed check evidence is rejected even when reports exist.
            self.invoke(
                repo,
                "run",
                "--task",
                "sample",
                "--input",
                "seed.txt",
                "--output",
                "out.txt",
                "--",
                sys.executable,
                "-c",
                "from pathlib import Path; Path('out.txt').write_text('bad'); raise SystemExit(1)",
            )
            d = repo / ".noether/sample"
            (d / "04_AUDIT_REPORT.md").write_text("INV-01: PASS\nSTEP-01\nPASS\n")
            (d / "05_BRIEF.md").write_text("STEP-01\n")
            self.assertEqual(
                self.invoke(repo, "validate", "--task", "sample").returncode, 1
            )
            self.assertIn(
                "failed checks",
                self.invoke(repo, "validate", "--task", "sample").stdout,
            )
            self.assertEqual(
                self.invoke(repo, "audit", "--task", "sample").returncode, 0
            )
            self.assertEqual(
                self.invoke(repo, "audit", "--task", "sample").returncode, 0
            )
            self.assertEqual(
                self.invoke(repo, "audit", "--task", "sample").returncode, 0
            )

    def test_real_worktree_positive_verdict_and_stale_fingerprint(self):
        temp, repo = self.repo()
        with temp:
            self.assertEqual(
                self.invoke(repo, "init", "--task", "sample").returncode, 0
            )
            contract = repo / ".noether/sample/01_CONTRACT.md"
            contract.write_text(
                contract.read_text()
                .replace(
                    "Describe the outcome.", "Preserve the seeded project behavior."
                )
                .replace(
                    "- [ ] Define observable success",
                    "- [ ] Seed file remains readable",
                )
                + "\n## Invariants\n- INV-01 seed stays readable\n"
            )
            self.assertEqual(
                self.invoke(repo, "approve", "--task", "sample").returncode, 0
            )
            self.assertEqual(
                self.invoke(repo, "build", "--task", "sample").returncode, 0
            )
            run = self.invoke(
                repo,
                "run",
                "--task",
                "sample",
                "--input",
                "seed.txt",
                "--output",
                "out.txt",
                "--",
                sys.executable,
                "-c",
                "from pathlib import Path; Path('out.txt').write_text(Path('seed.txt').read_text())",
            )
            self.assertEqual(run.returncode, 0, run.stderr)
            d = repo / ".noether/sample"
            (d / "04_AUDIT_REPORT.md").write_text(
                "- INV-01: VERIFIED\nEvidence: STEP-01\nPASS\n"
            )
            (d / "05_BRIEF.md").write_text("STEP-01 completed\n")
            passed = self.invoke(repo, "validate", "--task", "sample")
            self.assertEqual(passed.returncode, 0, passed.stdout + passed.stderr)
            (d / "worktree/out.txt").write_text("changed after check")
            stale = self.invoke(repo, "validate", "--task", "sample")
            self.assertEqual(stale.returncode, 1)
            self.assertIn("fingerprint is stale", stale.stdout)

    def test_run_paths_are_optional_but_validated_when_given(self):
        temp, repo = self.repo()
        with temp:
            self.assertEqual(self.approved(repo).returncode, 0)
            ordinary = self.invoke(
                repo, "run", "--task", "sample", "--", sys.executable, "-c", "pass"
            )
            self.assertEqual(ordinary.returncode, 0, ordinary.stderr)
            missing = self.invoke(
                repo,
                "run",
                "--task",
                "sample",
                "--input",
                "absent.txt",
                "--",
                sys.executable,
                "-c",
                "pass",
            )
            self.assertEqual(missing.returncode, 2)
            self.assertIn("existing file", missing.stderr)

    def test_missing_output_archives_reports_and_records_failed_step(self):
        temp, repo = self.repo()
        with temp:
            self.assertEqual(self.approved(repo).returncode, 0)
            d = repo / ".noether/sample"
            (d / "04_AUDIT_REPORT.md").write_text("PASS\n")
            (d / "05_BRIEF.md").write_text("STEP-01\n")
            result = self.invoke(
                repo,
                "run",
                "--task",
                "sample",
                "--input",
                "seed.txt",
                "--output",
                "missing.out",
                "--",
                sys.executable,
                "-c",
                "pass",
            )
            self.assertEqual(result.returncode, 1)
            manifest = json.loads((d / "02_RUN_MANIFEST.json").read_text())
            self.assertEqual(manifest["steps"][0]["exit_code"], 1)
            self.assertEqual(manifest["steps"][0]["missing_outputs"], ["missing.out"])
            self.assertFalse((d / "04_AUDIT_REPORT.md").exists())
            self.assertFalse((d / "05_BRIEF.md").exists())
            self.assertEqual(len(list((d / "archive").glob("*/04_AUDIT_REPORT.md"))), 1)

    def test_changed_contract_cannot_reapprove_existing_evidence(self):
        temp, repo = self.repo()
        with temp:
            self.assertEqual(self.approved(repo).returncode, 0)
            d = repo / ".noether/sample"
            self.invoke(
                repo,
                "run",
                "--task",
                "sample",
                "--input",
                "seed.txt",
                "--output",
                "out.txt",
                "--",
                sys.executable,
                "-c",
                "from pathlib import Path; Path('out.txt').write_text('ok')",
            )
            contract = d / "01_CONTRACT.md"
            contract.write_text(contract.read_text() + "\nchanged scope\n")
            self.assertEqual(
                self.invoke(repo, "approve", "--task", "sample").returncode, 2
            )


if __name__ == "__main__":
    unittest.main()
