"""Generate paired candidates only. Review them before running verify.sh."""

import argparse
import shutil
import subprocess
import tempfile
from pathlib import Path

TASKS = [
    "cancel-async-tasks",
    "regex-log",
    "distribution-search",
    "constraints-scheduling",
]
ROOT = Path(__file__).resolve().parents[1]
PREFIX = """You are the builder for an explicitly approved bounded implementation.
Return only a self-contained bash script to run in /app in the given environment.
No markdown, no tools, no questions. Do not access tests, logs or the network.
Create the requested artifacts. Check invariants and edge cases before answering.
"""
parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("checkout", type=Path)
parser.add_argument("output", type=Path)
args = parser.parse_args()
skill = (ROOT / "skills/noether/SKILL.md").read_text("utf8")
args.output.mkdir(parents=True, exist_ok=False)
for i, task in enumerate(TASKS):
    folder = args.checkout / task
    context = (folder / "instruction.md").read_text("utf8")
    for path in sorted((folder / "environment").rglob("*")):
        if path.is_file():
            context += (
                "\n"
                + path.relative_to(folder).as_posix()
                + "\n"
                + path.read_text("utf8")
            )
    for arm in ["base", "skill"] if i % 2 == 0 else ["skill", "base"]:
        name = task + "-" + arm
        print(name, flush=True)
        intro = (
            "Use no skills.\n"
            if arm == "base"
            else "Apply Noether as builder.\n" + skill + "\n"
        )
        dest = (args.output / (name + ".sh")).resolve()
        with (
            tempfile.TemporaryDirectory() as work,
            dest.with_suffix(".jsonl").open("xb") as log,
        ):
            subprocess.run(
                [
                    shutil.which("codex.cmd") or "codex",
                    "exec",
                    "--ephemeral",
                    "--skip-git-repo-check",
                    "--sandbox",
                    "read-only",
                    "--json",
                    "-m",
                    "gpt-6.3-astra",
                    "-c",
                    'model_reasoning_effort="medium"',
                    "-o",
                    str(dest),
                    "-",
                ],
                input=(intro + PREFIX + context).encode(),
                cwd=work,
                stdout=log,
                timeout=180,
                check=True,
            )
        if dest.read_bytes().startswith(b"```"):
            raise ValueError(f"Unexpected Markdown in {name}")
