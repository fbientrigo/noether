import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

SCRIPT = Path(__file__).parents[1] / "skills/noether/scripts/noether.py"


class ProjectContextTests(unittest.TestCase):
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
        (repo / "seed.txt").write_text("seed\n", encoding="utf-8")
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

    def test_init_omits_project_context_when_absent(self):
        temp, repo = self.repo()
        with temp:
            self.assertEqual(self.invoke(repo, "init", "--task", "clean").returncode, 0)
            contract = (repo / ".noether/clean/01_CONTRACT.md").read_text(encoding="utf-8")
            self.assertNotIn("## Project context", contract)
            status = json.loads(self.invoke(repo, "status").stdout)
            self.assertEqual(status["project_context"], [])

    def test_init_and_status_discover_lauren_style_skills_and_docs(self):
        temp, repo = self.repo()
        with temp:
            p1 = repo / ".claude/skills/design-principles/SKILL.md"
            p2 = repo / ".claude/skills/project-goals/SKILL.md"
            p3 = repo / "DESIGN_PRINCIPLES.md"
            for p in (p1, p2, p3):
                p.parent.mkdir(parents=True, exist_ok=True)
                p.write_text("# doc\n", encoding="utf-8")
            self.assertEqual(self.invoke(repo, "init", "--task", "ctx").returncode, 0)
            contract = (repo / ".noether/ctx/01_CONTRACT.md").read_text(encoding="utf-8")
            self.assertIn("## Project context", contract)
            self.assertIn("- DESIGN_PRINCIPLES.md", contract)
            self.assertIn("- .claude/skills/design-principles/SKILL.md", contract)
            self.assertIn("- .claude/skills/project-goals/SKILL.md", contract)
            status = json.loads(self.invoke(repo, "status").stdout)
            self.assertEqual(
                status["project_context"],
                [
                    "DESIGN_PRINCIPLES.md",
                    ".claude/skills/design-principles/SKILL.md",
                    ".claude/skills/project-goals/SKILL.md",
                ],
            )
            # Approving still works normally once Goal and Acceptance criteria are filled
            (repo / ".noether/ctx/01_CONTRACT.md").write_text(
                contract.replace("Describe the outcome.", "Real goal.")
                .replace("- [ ] Define observable success", "- [ ] Observable check"),
                encoding="utf-8",
            )
            self.assertEqual(self.invoke(repo, "approve", "--task", "ctx").returncode, 0)


if __name__ == "__main__":
    unittest.main()
