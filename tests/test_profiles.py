import json
import os
import subprocess
import sys
import unittest
from unittest.mock import patch

import test_cli
from test_adapters import noether


class Profiles(unittest.TestCase):
    def setUp(self):
        tmp, self.repo = test_cli.NoetherCliTests().repo()
        self.addCleanup(tmp.cleanup)
        home = str(self.repo / "profile")
        env = patch.dict(os.environ, HOME=home, USERPROFILE=home)
        env.start()
        self.addCleanup(env.stop)

    def cli(self, *args, code=0):
        p = test_cli.NoetherCliTests().invoke(self.repo, *args)
        self.assertEqual(p.returncode, code, p.stderr)
        return p.stdout

    def test_scope_and_local(self):
        self.cli(
            "config", "--profile", "full", "--role", "builder", "--effort", "medium"
        )
        self.cli("config", "--scope", "project", "--execution", "local")
        cfg = json.loads(self.cli("config", "--show"))
        self.assertEqual((cfg["profile"], cfg["execution"]), ("full", "local"))
        self.assertEqual(cfg["roles"]["builder"]["effort"], "medium")
        with patch.dict(os.environ, NOETHER_PROFILE="medium"):
            self.assertEqual(
                json.loads(self.cli("status"))["settings"]["profile"], "standard"
            )
        self.cli("build", "--agent", "codex", "--task", "demo", code=2)

    def test_codex_role_and_explicit_precedence(self):
        test_cli.NoetherCliTests().approved(self.repo)
        self.cli(
            "config",
            "--scope",
            "project",
            "--role",
            "builder",
            "--model",
            "gpt-6.3-astra",
            "--effort",
            "medium",
        )
        with (
            patch.object(noether, "repo_root", return_value=self.repo),
            patch.object(noether, "PERSONAL", self.repo / "empty.json"),
            patch.object(noether, "approval", return_value={"base_sha": "stub"}),
            patch.object(noether.shutil, "which", return_value="codex"),
            patch.object(noether.subprocess, "run") as run,
        ):
            run.return_value.returncode = 9
            for flags, model, effort in [
                ([], "gpt-6.3-astra", "medium"),
                (["--model", "other", "--effort", "low"], "other", "low"),
            ]:
                args = noether.parser().parse_args(
                    ["build", "--task", "sample", "--agent", "codex", *flags]
                )
                self.assertEqual(noether.dispatch(args), 9)
                argv = run.call_args.args[0]
                self.assertEqual(argv[argv.index("--model") + 1], model)
                self.assertIn(f'model_reasoning_effort="{effort}"', argv)

    def test_failure_spends_call_and_preserves_reserve(self):
        self.cli("night", "--start", "--max-calls", "2", "--reserve", "1")
        self.cli("night", "--", sys.executable, "-c", "exit(7)", code=7)
        action = ("--", sys.executable, "-c", "print(123)")
        self.cli("night", *action, code=2)
        self.assertIn("123", self.cli("night", "--closing", *action))
        self.cli("night", "--closing", *action, code=2)

    def test_timeout_and_invalid_caps(self):
        self.cli("night", "--start", "--timeout", "nan", code=2)
        self.cli("night", "--start")
        self.cli(
            "night",
            "--timeout",
            "0.1",
            "--",
            sys.executable,
            "-c",
            "import time;time.sleep(5)",
            code=124,
        )
        self.assertEqual(json.loads(self.cli("status"))["night"]["calls"], 1)

    def test_challenge_deduplicates_without_new_branch(self):
        test_cli.NoetherCliTests().approved(self.repo)

        def branches():
            return subprocess.check_output(["git", "branch"], cwd=self.repo)

        before = branches()
        args = (
            "challenge",
            "--task",
            "sample",
            "--cost",
            "2 runs",
            "--falsify",
            "equal error",
            "--idea",
        )
        first = self.cli(*args, "Normalize inputs")
        self.assertEqual(
            json.loads(first), json.loads(self.cli(*args, " normalize  INPUTS "))
        )
        self.assertEqual(before, branches())
