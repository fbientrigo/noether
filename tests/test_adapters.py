import subprocess
import sys
import tempfile
import unittest
from unittest import mock
from pathlib import Path
import importlib.util

SCRIPT = Path(__file__).parents[1] / "skills/noether/scripts/noether.py"
SPEC = importlib.util.spec_from_file_location("noether", SCRIPT)
noether = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(noether)


class AdapterTests(unittest.TestCase):
    def test_generic_file_output_wins_over_noisy_stdout(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            prompt, output = root / "prompt", root / "out"
            prompt.write_text("please review")
            code = "import pathlib,sys; print('noise'); pathlib.Path(sys.argv[1]).write_text('report')"
            template = f'"{sys.executable}" -c "{code}" {{output_file}}'
            result = subprocess.run(
                [
                    sys.executable,
                    str(SCRIPT),
                    "invoke",
                    "--agent",
                    "generic",
                    "--prompt-file",
                    str(prompt),
                    "--output-file",
                    str(output),
                    "--command-template",
                    template,
                ],
                capture_output=True,
            )
            self.assertEqual(result.returncode, 0, result.stderr.decode())
            self.assertEqual(output.read_text(), "report")
            self.assertIn(b"noise", Path(str(output) + ".stdout.log").read_bytes())

    def test_generic_missing_or_empty_file_fails_without_replacing_old_output(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            prompt, output = root / "prompt", root / "out"
            prompt.write_text("review")
            output.write_text("old")
            for code in (
                "print('no file')",
                "import pathlib,sys; pathlib.Path(sys.argv[1]).write_text('')",
            ):
                template = f'"{sys.executable}" -c "{code}" {{output_file}}'
                result = subprocess.run(
                    [
                        sys.executable,
                        str(SCRIPT),
                        "invoke",
                        "--agent",
                        "generic",
                        "--prompt-file",
                        str(prompt),
                        "--output-file",
                        str(output),
                        "--command-template",
                        template,
                    ],
                    capture_output=True,
                )
                self.assertEqual(result.returncode, 1)
                self.assertEqual(output.read_text(), "old")

    def test_timeout_is_finite_and_supported_by_invoke(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            prompt, output = root / "prompt", root / "out"
            prompt.write_text("review")
            template = f'"{sys.executable}" -c "import time; time.sleep(2)"'
            result = subprocess.run(
                [
                    sys.executable,
                    str(SCRIPT),
                    "invoke",
                    "--agent",
                    "generic",
                    "--prompt-file",
                    str(prompt),
                    "--output-file",
                    str(output),
                    "--command-template",
                    template,
                    "--timeout",
                    "0.1",
                ],
                capture_output=True,
            )
            self.assertEqual(result.returncode, 124)

    def test_all_native_adapters_receive_expected_flags_and_prompt(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            prompt, cwd = root / "prompt", root / "work"
            cwd.mkdir()
            prompt.write_text("adapter prompt")
            expected = {
                "codex": ["exec", "--sandbox", "read-only", "--model", "unit", "-o"],
                "claude": ["-p", "--tools", "Read,Grep,Glob", "--model", "unit"],
                "agy": ["--mode", "plan", "--sandbox", "--model", "unit", "-p=adapter prompt"],
                "pi": [
                    "-p",
                    "--tools",
                    "read,grep,find,ls",
                    "--no-mcp",
                    "--no-extensions",
                    "--model",
                    "unit",
                ],
                "opencode": ["run", "--agent", "plan", "--model", "unit"],
            }
            for agent, flags in expected.items():
                output = root / f"{agent}.out"
                seen = {}

                def fake_run(argv, **kwargs):
                    seen.update(argv=argv, kwargs=kwargs)
                    seen["prompt"] = kwargs["input"]
                    if agent == "codex":
                        Path(argv[argv.index("-o") + 1]).write_text("answer")
                    else:
                        kwargs["stdout"].write(b"answer")

                    class Result:
                        returncode = 0

                    return Result()

                with (
                    mock.patch.object(
                        noether.shutil, "which", return_value=sys.executable
                    ),
                    mock.patch.object(noether.subprocess, "run", side_effect=fake_run),
                ):
                    self.assertEqual(
                        noether.invoke(agent, prompt, output, "unit", None, cwd, True),
                        0,
                    )
                self.assertEqual(output.read_text(), "answer")
                argv = seen["argv"][1:]  # executable is resolved through shutil.which
                self.assertEqual(argv[: len(flags)], flags)
                self.assertEqual(seen["kwargs"]["cwd"], cwd)
                self.assertEqual(seen["prompt"], b"adapter prompt")

    def test_adapter_failure_and_timeout_preserve_previous_output(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            prompt, output = root / "prompt", root / "out"
            prompt.write_text("review")
            output.write_text("old")
            for failure in (subprocess.TimeoutExpired("fake", 1),):
                with (
                    mock.patch.object(
                        noether.shutil, "which", return_value=sys.executable
                    ),
                    mock.patch.object(noether.subprocess, "run", side_effect=failure),
                ):
                    self.assertEqual(
                        noether.invoke(
                            "claude", prompt, output, None, None, timeout=0.01
                        ),
                        124,
                    )
                self.assertEqual(output.read_text(), "old")

    def test_audit_invalidation_archives_audit_and_brief_together(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            audit, brief = root / "04_AUDIT_REPORT.md", root / "05_BRIEF.md"
            audit.write_text("old audit")
            brief.write_text("old brief")
            noether.archive_reports(root, ("04_AUDIT_REPORT.md", "05_BRIEF.md"))
            self.assertFalse(audit.exists())
            self.assertFalse(brief.exists())
            archives = list((root / "archive").iterdir())
            self.assertEqual(len(archives), 1)
            self.assertEqual((archives[0] / audit.name).read_text(), "old audit")
            self.assertEqual((archives[0] / brief.name).read_text(), "old brief")


if __name__ == "__main__":
    unittest.main()
