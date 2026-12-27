import importlib.util
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
NOETHER = ROOT / "skills/noether/scripts/noether.py"
SPEC = importlib.util.spec_from_file_location("noether_install", ROOT / "install.py")
INSTALLER = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(INSTALLER)


def run_cmd(cmd, cwd, env=None):
    merged = os.environ.copy()
    if env:
        merged.update(env)
    return subprocess.run(cmd, cwd=cwd, env=merged, capture_output=True, text=True)


def run_noether(cwd, *args, env=None):
    return run_cmd([sys.executable, str(NOETHER), *args], cwd=cwd, env=env)


def init_sample_repo(path: Path):
    run_cmd(["git", "init"], cwd=path)
    run_cmd(["git", "config", "user.email", "test@example.com"], cwd=path)
    run_cmd(["git", "config", "user.name", "Test"], cwd=path)
    (path / "app.py").write_text("VALUE = 1\n", encoding="utf-8")
    run_cmd(["git", "add", "app.py"], cwd=path)
    run_cmd(["git", "commit", "-m", "init"], cwd=path)


class CompactPacketTests(unittest.TestCase):
    def _prepare_checked_task(self, repo: Path, task: str = "demo"):
        self.assertEqual(run_noether(repo, "init", "--task", task).returncode, 0)
        contract = repo / ".noether" / task / "01_CONTRACT.md"
        text = contract.read_text(encoding="utf-8")
        text = text.replace("Describe the outcome.", "Update VALUE to 2.")
        text = text.replace(
            "- [ ] Define observable success", "- [ ] app.py sets VALUE = 2"
        )
        text = text.replace(
            "- None\n\n## Approval",
            "- INV-01 Keep VALUE numeric\n\n## Approval",
        )
        contract.write_text(text, encoding="utf-8")
        p_ap = run_noether(repo, "approve", "--task", task)
        self.assertEqual(p_ap.returncode, 0, p_ap.stderr)
        self.assertEqual(run_noether(repo, "build", "--task", task).returncode, 0)
        wt = repo / ".noether" / task / "worktree"
        # Add a large diff and a new untracked file to verify compact omission.
        (wt / "app.py").write_text(
            "VALUE = 2\n" + "".join(f"# line {i}\n" for i in range(200)),
            encoding="utf-8",
        )
        (wt / "extra.txt").write_text("EXTRA_SECRET_BODY " * 100, encoding="utf-8")
        p = run_noether(
            repo,
            "run",
            "--task",
            task,
            "--input",
            "app.py",
            "--output",
            "out.txt",
            "--",
            sys.executable,
            "-c",
            "open('out.txt', 'w').write('ok')",
        )
        self.assertEqual(p.returncode, 0, p.stderr)
        return repo / ".noether" / task

    def test_compact_flag_and_local_execution_produce_compact_packets(self):
        with tempfile.TemporaryDirectory() as d:
            repo = Path(d)
            init_sample_repo(repo)
            task_dir = self._prepare_checked_task(repo, "demo")

            # Default parallel audit embeds full diff and untracked file body.
            p_full = run_noether(
                repo, "audit", "--task", "demo", env={"NOETHER_EXECUTION": "parallel"}
            )
            self.assertEqual(p_full.returncode, 0, p_full.stderr)
            full_audit = (task_dir / "04_AUDIT_REPORT.md.request.md").read_text(
                encoding="utf-8"
            )
            self.assertIn("EXTRA_SECRET_BODY", full_audit)
            self.assertIn("# line 150", full_audit)

            # Explicit --compact omits full diff and untracked file body.
            p_compact = run_noether(
                repo,
                "audit",
                "--task",
                "demo",
                "--compact",
                env={"NOETHER_EXECUTION": "parallel"},
            )
            self.assertEqual(p_compact.returncode, 0, p_compact.stderr)
            compact_audit = (task_dir / "04_AUDIT_REPORT.md.request.md").read_text(
                encoding="utf-8"
            )
            self.assertLess(len(compact_audit), len(full_audit))
            self.assertNotIn("EXTRA_SECRET_BODY", compact_audit)
            self.assertNotIn("# line 150", compact_audit)
            self.assertIn("Compact mode:", compact_audit)
            self.assertIn("extra.txt (", compact_audit)
            self.assertIn("STEP-01", compact_audit)
            self.assertIn("app.py", compact_audit)
            self.assertIn("out.txt", compact_audit)
            self.assertIn("inputs=['app.py']", compact_audit)
            self.assertIn("outputs=['out.txt']", compact_audit)

            # Write a prior audit report and test automatic compact brief under NOETHER_EXECUTION=local.
            (task_dir / "04_AUDIT_REPORT.md").write_text(
                "Long narrative " * 300 + "\nINV-01: PASS\nPASS\n",
                encoding="utf-8",
            )
            p_brief_local = run_noether(
                repo,
                "brief",
                "--task",
                "demo",
                "--style",
                "delta",
                env={"NOETHER_EXECUTION": "local"},
            )
            self.assertEqual(p_brief_local.returncode, 0, p_brief_local.stderr)
            compact_brief = (task_dir / "05_BRIEF.md.request.md").read_text(
                encoding="utf-8"
            )
            self.assertIn("Compact mode:", compact_brief)
            self.assertIn("INV-01: PASS", compact_brief)
            self.assertNotIn("Long narrative Long narrative", compact_brief)
            self.assertNotIn("EXTRA_SECRET_BODY", compact_brief)

    def test_installer_installs_and_removes_skill_references(self):
        with tempfile.TemporaryDirectory() as d:
            home = Path(d).resolve() / "home"
            INSTALLER.install(home)
            ref1 = home / ".agents/skills/noether/references/science-and-night.md"
            ref2 = home / ".agents/skills/noether/references/workflow-cli.md"
            self.assertTrue(ref1.is_file())
            self.assertTrue(ref2.is_file())
            # Upgrade and uninstall succeed with references present.
            INSTALLER.install(home)
            INSTALLER.uninstall(home)
            self.assertFalse((home / ".agents/skills/noether").exists())


if __name__ == "__main__":
    unittest.main()
