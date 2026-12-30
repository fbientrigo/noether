#!/usr/bin/env python3
"""Noether task and evidence CLI (Python 3.10+, standard library only)."""

from __future__ import annotations

import argparse
import datetime as dt
import hashlib
import itertools
import json
import math
import os
import platform
import re
import shlex
import shutil
import subprocess
import sys
import tempfile
import time
import uuid
from pathlib import Path

VERSION = "1.1.0"
AGENTS = ("codex", "claude", "agy", "pi", "opencode", "generic")


def repo_root() -> Path:
    here = Path.cwd().resolve()
    for path in (here, *here.parents):
        if (path / ".git").exists():
            return path
    return here


def git(*args: str, cwd: Path | None = None) -> str:
    p = subprocess.run(
        ["git", *args],
        check=False,
        cwd=cwd or repo_root(),
        text=True,
        capture_output=True,
        encoding="utf-8",
        errors="surrogateescape",
    )
    if p.returncode:
        raise ValueError(p.stderr.strip() or "Git command failed")
    return p.stdout.rstrip("\r\n")


def task_path(task: str) -> Path:
    if not re.fullmatch(r"[A-Za-z0-9_-]{1,64}", task):
        raise ValueError(
            "task id must use 1-64 letters, digits, hyphens, or underscores"
        )
    return repo_root() / ".noether" / task


def digest(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for block in iter(lambda: f.read(1024 * 1024), b""):
            h.update(block)
    return h.hexdigest()


def write_json(path: Path, value: object) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, name = tempfile.mkstemp(prefix=path.name + ".", suffix=".tmp", dir=path.parent)
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as stream:
            stream.write(json.dumps(value, indent=2, sort_keys=True) + "\n")
            stream.flush()
            os.fsync(stream.fileno())
        os.replace(name, path)
    finally:
        try:
            os.unlink(name)
        except FileNotFoundError:
            pass


def approval(d: Path) -> dict | None:
    try:
        value = json.loads((d / "approval.json").read_text(encoding="utf-8"))
        if value == {
            "base_sha": git("rev-parse", "HEAD"),
            "contract_sha256": digest(d / "01_CONTRACT.md"),
        }:
            return value
    except (OSError, ValueError, json.JSONDecodeError):
        pass
    return None


def manual_packet(prompt: Path, out: Path, why: str) -> int:
    packet = out.with_suffix(out.suffix + ".request.md")
    packet.parent.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(prompt, packet)
    print(f"{why}; manual handoff: {packet}")
    return 0


def archive_reports(d: Path, names: tuple[str, ...]) -> None:
    present = [name for name in names if (d / name).exists()]
    if not present:
        return
    archive = (
        d
        / "archive"
        / (
            dt.datetime.now(dt.timezone.utc).strftime("%Y%m%dT%H%M%S%fZ")
            + "-"
            + uuid.uuid4().hex[:8]
        )
    )
    archive.mkdir(parents=True, exist_ok=True)
    for name in present:
        (d / name).replace(archive / name)


def invoke(
    agent: str,
    prompt: Path,
    out: Path,
    model: str | None,
    template: str | None,
    cwd: Path | None = None,
    readonly: bool = True,
    timeout: float = 300.0,
    effort: str | None = None,
) -> int:
    if not math.isfinite(timeout) or timeout <= 0:
        raise ValueError("timeout must be positive and finite")
    exe = shutil.which(agent) if agent != "generic" else None
    if not exe and not (agent == "generic" and template):
        return manual_packet(prompt, out, f"{agent} unavailable or not configured")
    out = out.absolute()
    out.parent.mkdir(parents=True, exist_ok=True)
    temporary = out.with_name(f".{out.name}.{uuid.uuid4().hex}.tmp")
    from_file = agent == "codex" or (agent == "generic" and "{output_file}" in template)
    if agent == "generic":
        argv = [
            x.replace("{prompt_file}", str(prompt.absolute()))
            .replace("{output_file}", str(temporary))
            .replace("{model}", model or "")
            for x in shlex.split(template)
        ]
        if not argv:
            raise ValueError("empty command template")
    elif agent == "codex":
        argv = [
            exe,
            "exec",
            *(["-c", f'model_reasoning_effort="{effort}"'] if effort else []),
            *(["--sandbox", "read-only"] if readonly else []),
            *(["--model", model] if model else []),
            "-o",
            str(temporary),
            "-",
        ]
    elif agent == "claude":
        argv = [
            exe,
            "-p",
            *(["--tools", "Read,Grep,Glob"] if readonly else []),
            *(["--model", model] if model else []),
        ]
    elif agent == "agy":
        argv = [
            exe,
            *(["--mode", "plan", "--sandbox"] if readonly else []),
            *(["--model", model] if model else []),
            "-p=" + prompt.read_text(encoding="utf-8"),
        ]
    elif agent == "pi":
        argv = [
            exe,
            "-p",
            *(
                ["--tools", "read,grep,find,ls", "--no-mcp", "--no-extensions"]
                if readonly
                else []
            ),
            *(["--model", model] if model else []),
        ]
    else:
        argv = [
            exe,
            "run",
            *(["--agent", "plan"] if readonly else []),
            *(["--model", model] if model else []),
        ]
    stdout_path, stderr_path = (
        out.with_suffix(out.suffix + ".stdout.log"),
        out.with_suffix(out.suffix + ".stderr.log"),
    )
    try:
        with (
            stdout_path.open("wb") as stdout,
            stderr_path.open("wb") as stderr,
        ):
            try:
                p = subprocess.run(
                    argv,
                    check=False,
                    input=prompt.read_bytes(),
                    stdout=stdout,
                    stderr=stderr,
                    cwd=cwd or repo_root(),
                    timeout=timeout,
                )
            except subprocess.TimeoutExpired:
                return 124
        if p.returncode:
            return p.returncode
        if not from_file:
            shutil.copyfile(stdout_path, temporary)
        if (
            temporary.is_symlink()
            or not temporary.is_file()
            or temporary.stat().st_size == 0
        ):
            return 1
        os.replace(temporary, out)
        return 0
    finally:
        temporary.unlink(missing_ok=True)


def evidence_paths(cwd: Path) -> list[str]:
    tracked = subprocess.run(
        ["git", "ls-files", "-z"], cwd=cwd, capture_output=True, check=True
    ).stdout
    untracked = subprocess.run(
        ["git", "ls-files", "--others", "--exclude-standard", "-z"],
        cwd=cwd,
        capture_output=True,
        check=True,
    ).stdout
    return sorted(
        {
            x.decode("utf-8", "surrogateescape")
            for x in (tracked + untracked).split(b"\0")
            if x
        }
    )


def files_fingerprint(cwd: Path, explicit: list[str] | None = None) -> dict[str, str]:
    names = set(evidence_paths(cwd)) | set(explicit or [])
    return {name: digest(cwd / name) for name in names if (cwd / name).is_file()}


class TaskLock:
    def __init__(self, path: Path):
        self.path, self.file = path / ".lock", None

    def __enter__(self):
        self.path.parent.mkdir(parents=True, exist_ok=True)
        try:
            self.file = self.path.open("a+b")
        except OSError as exc:
            raise ValueError("task is locked by another command") from exc
        if os.name == "nt":
            import msvcrt

            self.file.seek(0)
            if os.fstat(self.file.fileno()).st_size == 0:
                self.file.seek(0)
                self.file.write(b"0")
                self.file.flush()
            self.file.seek(0)
            try:
                msvcrt.locking(self.file.fileno(), msvcrt.LK_NBLCK, 1)
            except OSError:
                self.file.close()
                raise ValueError("task is locked by another command")
        else:
            import fcntl

            try:
                fcntl.flock(self.file.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
            except OSError:
                self.file.close()
                raise ValueError("task is locked by another command")
        return self

    def __exit__(self, *_):
        if self.file:
            if os.name == "nt":
                import msvcrt

                self.file.seek(0)
                msvcrt.locking(self.file.fileno(), msvcrt.LK_UNLCK, 1)
            else:
                import fcntl

                fcntl.flock(self.file.fileno(), fcntl.LOCK_UN)
            self.file.close()


def parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(prog="noether")
    p.add_argument("--version", action="version", version=VERSION)
    s = p.add_subparsers(dest="cmd", required=True)
    q = s.add_parser("init")
    q.add_argument("--task", required=True)
    q.add_argument("--mode", choices=("standard", "scientific"), default="standard")
    q = s.add_parser("approve")
    q.add_argument("--task", required=True)
    for name in ("align", "build", "audit", "brief", "validate"):
        q = s.add_parser(name)
        q.add_argument("--task", required=True)
        if name in ("build", "audit", "brief"):
            q.add_argument("--agent", choices=AGENTS, default="generic")
            q.add_argument("--model")
            q.add_argument("--command-template")
            q.add_argument("--effort", choices=EFFORTS)
            q.add_argument("--timeout", type=float, default=300.0)
        if name in ("audit", "brief"):
            q.add_argument("--compact", action="store_true")
        if name == "brief":
            q.add_argument("--style", choices=("delta", "system"), default="delta")
    q = s.add_parser("run")
    q.add_argument("--task", required=True)
    q.add_argument("--input", action="append", default=[])
    q.add_argument("--output", action="append", default=[])
    q.add_argument("--timeout", type=float, default=300.0)
    q.add_argument("argv", nargs=argparse.REMAINDER)
    q = s.add_parser("invoke")
    q.add_argument("--agent", choices=AGENTS, required=True)
    q.add_argument("--prompt-file", required=True)
    q.add_argument("--output-file", required=True)
    q.add_argument("--model")
    q.add_argument("--command-template")
    q.add_argument("--timeout", type=float, default=300.0)
    q = s.add_parser("config")
    q.add_argument("--scope", choices=("personal", "project"), default="personal")
    q.add_argument("--profile", choices=("lite", "standard", "medium", "full", "local"))
    q.add_argument("--show", action="store_true")
    q.add_argument("--execution", choices=("local", "parallel"))
    q.add_argument("--role", choices=("builder", "reviewer", "orchestrator", "brief"))
    q.add_argument("--model")
    q.add_argument("--effort", choices=EFFORTS)
    s.add_parser("help")
    q = s.add_parser("status")
    q.add_argument("--task")
    q = s.add_parser("challenge")
    for field in ("task", "idea", "cost", "falsify"):
        q.add_argument("--" + field, required=True)
    q = s.add_parser("night")
    q.add_argument(
        "--profile", choices=("lite", "standard", "medium", "full"), default="standard"
    )
    q.add_argument("--timeout", type=float, default=3600)
    q.add_argument("--max-calls", type=int, default=1)
    q.add_argument(
        "--start", action="store_true", help="start a persisted night budget"
    )
    q.add_argument(
        "--reserve", type=int, default=0, help="calls reserved for review and delivery"
    )
    q.add_argument("--closing", action="store_true", help="use closing reserve")
    q.add_argument("argv", nargs=argparse.REMAINDER)
    s.add_parser("doctor")
    return p


def declared_paths(steps):
    return sorted(
        {
            name
            for step in steps
            for key in ("explicit_inputs", "explicit_outputs")
            for name in step["parameters"][key]
        }
    )


def state_digest(files):
    return hashlib.sha256(json.dumps(files, sort_keys=True).encode()).hexdigest()


def run_check(a: argparse.Namespace, d: Path, ap: dict) -> int:
    if not math.isfinite(a.timeout) or a.timeout <= 0:
        raise ValueError("--timeout must be a finite positive number of seconds")
    argv = a.argv[1:] if a.argv and a.argv[0] == "--" else a.argv
    if not argv:
        raise ValueError("command required after --")
    cwd = d / "worktree"
    if not cwd.is_dir():
        raise ValueError("build worktree is required before recording checks")
    for name in a.input + a.output:
        if not (cwd / name).resolve().is_relative_to(cwd.resolve()):
            raise ValueError("evidence must be inside the worktree")
    tracked_raw = subprocess.run(
        ["git", "ls-files", "-z"], cwd=cwd, capture_output=True, check=True
    ).stdout
    tracked_files = {
        x.decode("utf-8", "surrogateescape") for x in tracked_raw.split(b"\0") if x
    }
    inputs = {
        x: digest((cwd / x).resolve()) for x in a.input if (cwd / x).resolve().is_file()
    }
    if len(inputs) != len(a.input):
        raise ValueError("every --input must name an existing file inside the worktree")
    archive_reports(d, ("04_AUDIT_REPORT.md", "05_BRIEF.md"))
    mp = d / "02_RUN_MANIFEST.json"
    manifest = (
        json.loads(mp.read_text(encoding="utf-8"))
        if mp.exists()
        else {"task_id": a.task, "steps": []}
    )
    # Include previously declared ignored artifacts across subsequent commands.
    previous = declared_paths(manifest["steps"])
    before = files_fingerprint(cwd, previous)
    pre_digest = state_digest(before)
    if manifest["steps"] and manifest["steps"][-1].get("post_digest") != pre_digest:
        raise ValueError("worktree changed since prior check; refusing mixed evidence")
    for name in a.input + a.output:
        if name not in before and (cwd / name).is_file():
            before[name] = digest(cwd / name)
    start, t = dt.datetime.now(dt.timezone.utc).isoformat(), time.monotonic()
    timed_out = False
    # Stream to files directly so timeout keeps partial output.
    step_id = f"STEP-{len(manifest['steps']) + 1:02}"
    try:
        with (
            (d / f"{step_id}.stdout.log").open("wb") as stdout,
            (d / f"{step_id}.stderr.log").open("wb") as stderr,
        ):
            proc = subprocess.run(
                argv,
                check=False,
                cwd=cwd,
                stdout=stdout,
                stderr=stderr,
                timeout=a.timeout,
            )
            rc = proc.returncode
    except subprocess.TimeoutExpired:
        timed_out, rc = True, 124
    after = files_fingerprint(cwd, previous + a.input + a.output)
    post_digest = state_digest(after)
    changed = sorted(set(before) | set(after))
    changed = [x for x in changed if before.get(x) != after.get(x)]
    declared_outputs = {Path(name).as_posix() for name in a.output}
    unsafe_changes = []
    for name in changed:
        normalized = Path(name).as_posix()
        if normalized in tracked_files or normalized not in declared_outputs:
            unsafe_changes.append(name)
    if unsafe_changes:
        rc = rc or 1
    outputs = {
        x: (digest((cwd / x).resolve()) if (cwd / x).resolve().is_file() else None)
        for x in a.output
    }
    missing = [x for x, value in outputs.items() if value is None]
    rc = rc if not missing else (rc or 1)
    step = {
        "step_id": step_id,
        "command": argv,
        "parameters": {"explicit_inputs": inputs, "explicit_outputs": outputs},
        "pre_digest": pre_digest,
        "post_digest": post_digest,
        "changed_paths": changed,
        "implementation_mutation": unsafe_changes,
        "exit_code": rc,
        "timed_out": timed_out,
        "missing_outputs": missing,
        "started_utc": start,
        "duration_seconds": round(time.monotonic() - t, 3),
    }
    for stream in ("stdout", "stderr"):
        log = d / f"{step_id}.{stream}.log"
        step[stream + "_sha256"], step[stream + "_log"] = digest(log), log.name
    manifest["steps"].append(step)
    manifest.update(
        contract_sha256=ap["contract_sha256"],
        base_sha=ap["base_sha"],
        git_head=git("rev-parse", "HEAD", cwd=cwd),
        git_status=git("status", "--porcelain", cwd=cwd),
        recorded_utc=dt.datetime.now(dt.timezone.utc).isoformat(),
    )
    write_json(mp, manifest)
    return rc


def validate_task(a: argparse.Namespace, d: Path, contract: Path) -> int:
    errors = []
    ap = approval(d)
    mp = d / "02_RUN_MANIFEST.json"
    steps = []
    m = {"steps": steps}
    if not ap:
        errors.append("missing or stale approval")
    if not mp.exists():
        errors.append("missing run manifest")
    else:
        m = json.loads(mp.read_text(encoding="utf-8"))
        steps = m.get("steps", [])
        if not steps:
            errors.append("no run steps")
        if any(s.get("exit_code") != 0 for s in steps):
            errors.append("failed checks present")
        if ap and any(m.get(key) != value for key, value in ap.items()):
            errors.append("manifest contract or base SHA is stale")
        if any(
            left.get("post_digest") != right.get("pre_digest")
            for left, right in itertools.pairwise(steps)
        ):
            errors.append("checks do not form a continuous history")
        for i, step in enumerate(steps, 1):
            if step.get("implementation_mutation"):
                errors.append(
                    f"STEP-{i:02} changed implementation paths: "
                    + ", ".join(step["implementation_mutation"])
                )
            for stream in ("stdout", "stderr"):
                log = d / f"STEP-{i:02}.{stream}.log"
                if not log.is_file() or digest(log) != step.get(stream + "_sha256"):
                    errors.append(f"missing or changed log: {log.name}")
    for name in ("04_AUDIT_REPORT.md", "05_BRIEF.md"):
        if not (d / name).is_file():
            errors.append("missing " + name)
        elif (d / name).stat().st_size == 0:
            errors.append("empty " + name)
    wt = d / "worktree"
    cwd = wt if wt.is_dir() else repo_root()
    if not wt.is_dir() or not (wt / ".git").is_file():
        errors.append("missing build worktree")
    elif ap:
        if steps and git("rev-parse", "HEAD", cwd=cwd) != m.get("git_head"):
            errors.append("worktree HEAD changed since checks were recorded")
        status = git("status", "--porcelain", cwd=cwd)
        if "Mode: scientific" in contract.read_text(encoding="utf-8") and status:
            errors.append("scientific task requires clean worktree")
        if steps and state_digest(
            files_fingerprint(cwd, declared_paths(steps))
        ) != steps[-1].get("post_digest"):
            errors.append("worktree fingerprint is stale")
        protected = []
        section = False
        for line in contract.read_text(encoding="utf-8").splitlines():
            if line.startswith("## "):
                section = line.lower().endswith("protected paths")
            elif (
                section
                and line.strip().startswith("- ")
                and line.strip()[2:].strip().lower() != "none"
            ):
                protected.append(line.strip()[2:].strip().strip("`\"'"))
        changed = subprocess.run(
            ["git", "diff", "--no-renames", "--name-only", "-z", ap["base_sha"]],
            cwd=cwd,
            capture_output=True,
            check=True,
        ).stdout
        changed = [
            x.decode("utf-8", "surrogateescape") for x in changed.split(b"\0") if x
        ]
        untracked = subprocess.run(
            ["git", "ls-files", "--others", "--exclude-standard", "-z"],
            cwd=cwd,
            capture_output=True,
            check=True,
        ).stdout
        changed += [
            x.decode("utf-8", "surrogateescape") for x in untracked.split(b"\0") if x
        ]
        if any(
            x == p or x.startswith(p.rstrip("/") + "/")
            for x in changed
            for p in protected
        ):
            errors.append("protected path changed")
    report = (
        (d / "04_AUDIT_REPORT.md").read_text(encoding="utf-8")
        if (d / "04_AUDIT_REPORT.md").exists()
        else ""
    )
    brief = (
        (d / "05_BRIEF.md").read_text(encoding="utf-8")
        if (d / "05_BRIEF.md").exists()
        else ""
    )
    negative_verdict = re.search(
        r"(?im)^[ \t]*(?:[-*][ \t]*)?(?:INV-\d+[ \t]*:[ \t]*)?(?:FAIL_CLOSED|VIOLATED|UNTESTABLE|FAIL)[ \t]*$",
        report,
    )
    if report.strip().splitlines()[-1:] != ["PASS"] or negative_verdict:
        errors.append("audit requires a final PASS without negative verdicts")
    invariants = re.findall(
        r"(?m)^[ \t]*(?:[-*][ \t]*)?(INV-\d+)\b(.*)$",
        contract.read_text(encoding="utf-8"),
    )
    declared = [inv for inv, _ in invariants]
    verdicts = {}
    for inv, verdict in re.findall(
        r"(?im)^[ \t]*(?:[-*][ \t]*)?(INV-\d+)[ \t]*:[ \t]*(.*)$",
        report,
    ):
        verdicts.setdefault(inv.upper(), []).append(verdict.strip().upper())
    for inv in declared:
        values = verdicts.get(inv.upper(), [])
        if len(values) != 1 or values[0] not in ("PASS", "VERIFIED"):
            errors.append("audit requires exactly one passing verdict for " + inv)
    if len(declared) != len(set(declared)):
        errors.append("contract contains duplicate invariant IDs")
    real_steps = {step.get("step_id") for step in steps}
    audit_steps = set(re.findall(r"\bSTEP-\d+\b", report))
    brief_steps = set(re.findall(r"\bSTEP-\d+\b", brief))
    if audit_steps - real_steps or brief_steps - real_steps:
        errors.append(
            "reports cite unknown steps: "
            + ", ".join(sorted((audit_steps | brief_steps) - real_steps))
        )
    if audit_steps != real_steps:
        errors.append("audit must cite every recorded step")
    if mp.exists():
        for step in steps:
            if step.get("step_id") not in brief_steps:
                errors.append("brief missing " + step.get("step_id", "STEP"))
    if errors:
        print("FAIL_CLOSED\n" + "\n".join(errors))
        return 1
    print("Evidence recorded; human review required.")
    return 0


def review_task(a, d, contract):
    if not approval(d):
        raise ValueError("task approval is missing or stale")
    if not (d / "worktree" / ".git").is_file():
        raise ValueError("build worktree is required")
    mp = d / "02_RUN_MANIFEST.json"
    if not mp.is_file():
        raise ValueError("run manifest is required")
    if a.cmd == "brief" and not (d / "04_AUDIT_REPORT.md").is_file():
        raise ValueError("a prior audit report is required before briefing")
    if a.cmd == "audit":
        state = d / "audit-state.json"
        count = json.loads(state.read_text()).get("count", 0) if state.exists() else 0
        automatic = (a.agent != "generic" and bool(shutil.which(a.agent))) or (
            a.agent == "generic" and bool(a.command_template)
        )
        if count >= 3 and automatic:
            raise ValueError("audit retry limit reached; fail closed")
    archive_reports(
        d,
        ("04_AUDIT_REPORT.md", "05_BRIEF.md") if a.cmd == "audit" else ("05_BRIEF.md",),
    )
    wt = d / "worktree"
    cwd = wt if wt.exists() else repo_root()
    base = json.loads((d / "approval.json").read_text())["base_sha"]
    compact = bool(getattr(a, "compact", False)) or preferences()["execution"] == "local"
    if compact:
        m, diff, additions_text, prior = review_stage_compact(d, mp, cwd, base, a.cmd)
    else:
        m = mp.read_text(encoding="utf-8")
        diff = git("diff", base, "--", cwd=cwd)
        additions = subprocess.run(
            ["git", "ls-files", "--others", "--exclude-standard", "-z"],
            cwd=cwd,
            capture_output=True,
            check=True,
        ).stdout
        new_files = []
        budget = 262144
        for raw_name in additions.split(b"\0"):
            if not raw_name:
                continue
            name = raw_name.decode("utf-8", "surrogateescape")
            path = cwd / name
            if not path.is_file():
                continue
            if path.is_symlink() or not path.resolve().is_relative_to(cwd.resolve()):
                new_files.append(f"{name} [link omitted]")
                continue
            size = path.stat().st_size
            if size > min(32768, budget):
                new_files.append(
                    f"{name} [large file or review limit, {size} bytes; content omitted]"
                )
                continue
            with path.open("rb") as source:
                data = source.read(32769)
            budget -= len(data)
            if len(data) > 32768 or b"\0" in data:
                new_files.append(
                    f"{name} [binary or large file, {len(data)} bytes; content omitted]"
                )
            else:
                new_files.append(f"--- {name} ---\n" + data.decode("utf-8", "replace"))
        additions_text = "\n".join(new_files) if new_files else "None"
        prior = (
            (d / "04_AUDIT_REPORT.md").read_text(encoding="utf-8")
            if a.cmd == "brief" and (d / "04_AUDIT_REPORT.md").exists()
            else "No audit report yet."
        )
    kind = (
        "audit. Report hidden assumptions, protected tests, complexity and evidence per invariant. "
        "End with a standalone PASS only if every check is supported, otherwise FAIL_CLOSED"
        if a.cmd == "audit"
        else f"brief ({a.style}). Explain {'the complete system' if a.style == 'system' else 'before and after'}. "
        "Include flow, complexity, risks and a table of every STEP ID, command, inputs, outputs and exit code"
    )
    compact_note = (
        "Compact mode: inspect referenced files on demand before issuing verdicts.\n"
        if compact
        else ""
    )
    prompt = d / f"{a.cmd}.request.md"
    prompt.write_text(
        f"Independent {kind}. Ground every claim in evidence; do not edit files.\n{compact_note}For each contract INV-xx, report exactly one verdict line: INV-xx: PASS, INV-xx: VERIFIED, INV-xx: FAIL, or INV-xx: UNTESTABLE. Cite real STEP-xx IDs. Never claim unsupported success.\nCONTRACT\n{contract.read_text(encoding='utf-8')}\nMANIFEST\n{m}\nAUDIT REPORT\n{prior}\nTASK DIFF FROM APPROVED BASE (includes staged and committed changes)\n{diff}\nNEW UNTRACKED NONIGNORED FILES\n{additions_text}\n",
        encoding="utf-8",
    )
    out = d / ("04_AUDIT_REPORT.md" if a.cmd == "audit" else "05_BRIEF.md")
    if a.cmd == "audit" and automatic:
        write_json(state, {"count": count + 1})
    return invoke(
        a.agent,
        prompt,
        out,
        a.model,
        a.command_template,
        cwd,
        True,
        a.timeout,
        a.effort,
    )


def compact_manifest(mp: Path) -> str:
    data = json.loads(mp.read_text(encoding="utf-8"))
    steps = data.get("steps", []) if isinstance(data, dict) else data
    lines = [f"Full manifest: {mp}"]
    for s in steps:
        if not isinstance(s, dict):
            continue
        sid = s.get("step_id") or s.get("id") or "STEP"
        rc = s.get("exit_code", "?")
        cmd = (
            " ".join(s.get("command", []))
            if isinstance(s.get("command"), list)
            else str(s.get("command", ""))
        )
        params = s.get("parameters") or {}
        raw_ins = params.get("explicit_inputs", s.get("inputs", []))
        raw_outs = params.get("explicit_outputs", s.get("outputs", []))
        ins = list(raw_ins.keys()) if isinstance(raw_ins, dict) else raw_ins
        outs = list(raw_outs.keys()) if isinstance(raw_outs, dict) else raw_outs
        pre = str(s.get("pre_digest", ""))[:12]
        post = str(s.get("post_digest", ""))[:12]
        lines.append(
            f"- {sid} | exit={rc} | cmd={cmd} | inputs={ins} | outputs={outs} | pre={pre} post={post}"
        )
    return "\n".join(lines)


def compact_audit_summary(audit_path: Path) -> str:
    if not audit_path.exists():
        return "No audit report yet."
    kept = []
    for raw in audit_path.read_text(encoding="utf-8").splitlines():
        s = raw.strip()
        if re.match(r"^[-*]?\s*INV-\d+:", s, re.IGNORECASE) or s in ("PASS", "FAIL_CLOSED"):
            kept.append(s)
    header = f"Full audit report: {audit_path}"
    return header + (
        "\n" + "\n".join(kept) if kept else "\n(Read full audit report at path above.)"
    )


def review_stage_compact(
    d: Path, mp: Path, cwd: Path, base: str, cmd: str
) -> tuple[str, str, str, str]:
    m_text = compact_manifest(mp)
    stat = git("diff", "--stat", base, "--", cwd=cwd) or "No diff."
    diff_text = (
        f"Worktree: {cwd}\nBase SHA: {base}\n"
        f'Inspect file diff on demand: git -C "{cwd}" diff {base} -- <path>\n{stat}'
    )
    additions = subprocess.run(
        ["git", "ls-files", "--others", "--exclude-standard", "-z"],
        cwd=cwd,
        capture_output=True,
        check=True,
    ).stdout
    listed = []
    for raw_name in additions.split(b"\0"):
        if not raw_name:
            continue
        name = raw_name.decode("utf-8", "surrogateescape")
        path = cwd / name
        if not path.is_file():
            continue
        if path.is_symlink() or not path.resolve().is_relative_to(cwd.resolve()):
            listed.append(f"{name} [link omitted]")
        else:
            listed.append(f"{name} ({path.stat().st_size} bytes)")
    additions_text = "\n".join(listed) if listed else "None"
    prior = (
        compact_audit_summary(d / "04_AUDIT_REPORT.md")
        if cmd == "brief"
        else "No audit report yet."
    )
    return m_text, diff_text, additions_text, prior


def main() -> int:
    a = parser().parse_args()
    try:
        if a.cmd in (
            "challenge",
            "init",
            "approve",
            "build",
            "run",
            "audit",
            "brief",
            "validate",
        ):
            with TaskLock(task_path(a.task)):
                return dispatch(a)
        return dispatch(a)
    except (OSError, ValueError, json.JSONDecodeError) as e:
        print(f"noether: {e}", file=sys.stderr)
        return 2


EFFORTS = ("low", "medium", "high", "xhigh")
PERSONAL = Path.home() / ".config/noether/config.json"
PROJECT_CONTEXT_CANDIDATES = (
    ".noether/PRINCIPLES.md",
    ".noether/GOALS.md",
    "DESIGN_PRINCIPLES.md",
    "PROJECT_GOALS.md",
    "docs/design-principles.md",
    "docs/project-goals.md",
    ".claude/skills/design-principles/SKILL.md",
    ".claude/skills/project-goals/SKILL.md",
    ".agents/skills/design-principles/SKILL.md",
    ".agents/skills/project-goals/SKILL.md",
    ".cursor/skills/design-principles/SKILL.md",
    ".cursor/skills/project-goals/SKILL.md",
    "skills/design-principles/SKILL.md",
    "skills/project-goals/SKILL.md",
)


def discover_project_context(root: Path | None = None) -> list[str]:
    base = (root or repo_root()).resolve()
    found: list[str] = []
    for rel in PROJECT_CONTEXT_CANDIDATES:
        candidate = base / rel
        if candidate.is_symlink() or not candidate.is_file():
            continue
        try:
            resolved = candidate.resolve()
        except OSError:
            continue
        if resolved.is_relative_to(base):
            found.append(rel)
    return found


def read_settings(path):
    data = json.loads(path.read_text(encoding="utf-8")) if path.exists() else {}
    if type(data) is not dict or type(data.get("roles", {})) is not dict:
        raise ValueError(f"invalid settings in {path}")
    return data


def preferences():
    merged = {"profile": "standard", "execution": "parallel", "roles": {}}
    for source in (PERSONAL, repo_root() / ".noether/config.json"):
        data = read_settings(source)
        merged.update({k: data[k] for k in ("profile", "execution") if k in data})
        for role, settings in data.get("roles", {}).items():
            if type(settings) is not dict:
                raise ValueError("invalid role settings")
            merged["roles"].setdefault(role, {}).update(settings)
    profile = os.getenv("NOETHER_PROFILE", merged["profile"])
    merged["profile"] = "standard" if profile == "medium" else profile
    merged["execution"] = os.getenv("NOETHER_EXECUTION", merged["execution"])
    if merged["profile"] not in ("lite", "standard", "full") or merged[
        "execution"
    ] not in ("local", "parallel"):
        raise ValueError("invalid profile or execution setting")
    return merged


def configure(a):
    path = repo_root() / ".noether/config.json" if a.scope == "project" else PERSONAL
    if a.show or not any((a.profile, a.execution, a.role, a.model, a.effort)):
        print(json.dumps(preferences(), indent=2))
        return 0
    if bool(a.role) != bool(a.model or a.effort):
        raise ValueError("provide --role with --model or --effort")
    with TaskLock(path.parent / ".config-lock"):
        data = read_settings(path)
        if a.profile == "local":
            a.execution = "local"
        elif a.profile:
            data["profile"] = "standard" if a.profile == "medium" else a.profile
        if a.execution:
            data["execution"] = a.execution
        if a.role:
            role = data.setdefault("roles", {}).setdefault(a.role, {})
            if not isinstance(role, dict):
                raise ValueError("invalid role")
            if a.model:
                role["model"] = a.model
            if a.effort:
                role["effort"] = a.effort
        write_json(path, data)
    print(path)
    return 0


def night(a):
    if (
        not math.isfinite(a.timeout)
        or a.timeout <= 0
        or a.max_calls < 1
        or not 0 <= a.reserve < a.max_calls
    ):
        raise ValueError("invalid night limits")
    root = repo_root()
    path = root / ".noether/night.json"
    argv = a.argv[1:] if a.argv and a.argv[0] == "--" else a.argv
    with TaskLock(path.parent / ".night-lock"):
        if a.start:
            if argv:
                raise ValueError("start the budget separately from running a command")
            profile = "standard" if a.profile == "medium" else a.profile
            state = {
                "deadline": time.time() + a.timeout,
                "max_calls": a.max_calls,
                "calls": 0,
                "reserve": a.reserve,
                "profile": profile,
            }
            write_json(path, state)
            print(json.dumps(state))
            return 0
        state = read_settings(path)
        if not argv or not state:
            raise ValueError("use night --start first, then night -- COMMAND")
        try:
            remaining = state["deadline"] - time.time()
            limit = state["max_calls"] - (0 if a.closing else state["reserve"])
            if (
                not math.isfinite(remaining)
                or remaining <= 0
                or state["calls"] >= limit
            ):
                raise ValueError("night budget exhausted or reserved for closing")
            state["calls"] += 1
        except (KeyError, TypeError) as exc:
            raise ValueError("invalid night state") from exc
        write_json(path, state)
        try:
            return subprocess.run(
                argv,
                check=False,
                cwd=root,
                timeout=min(a.timeout, remaining),
                env={**os.environ, "NOETHER_PROFILE": state["profile"]},
            ).returncode
        except subprocess.TimeoutExpired:
            print("night command timed out", file=sys.stderr)
            return 124


def dispatch(a: argparse.Namespace) -> int:
    if a.cmd == "help":
        parser().print_help()
        return 0
    if a.cmd == "config":
        return configure(a)
    if a.cmd == "night":
        return night(a)
    if a.cmd == "status":
        root = repo_root()
        state = read_settings(root / ".noether/night.json")
        result = {
            "settings": preferences(),
            "night": state or None,
            "project_context": discover_project_context(root),
        }
        if a.task:
            d = task_path(a.task)
            result.update(
                approved=bool(approval(d)),
                files=sorted(p.name for p in d.glob("*")),
                challenges=read_settings(d / "challenges.json"),
            )
        print(json.dumps(result, indent=2))
        return 0
    if a.cmd == "challenge":
        d = task_path(a.task)
        ap = approval(d)
        if not ap or not all(v.strip() for v in (a.idea, a.cost, a.falsify)):
            raise ValueError(
                "require approved baseline, idea, cost and falsification test"
            )
        path = d / "challenges.json"
        ideas = read_settings(path)
        key = " ".join(a.idea.casefold().split())
        item = ideas.setdefault(
            key,
            {
                "id": f"B-{len(ideas) + 1:02}",
                "idea": a.idea,
                "cost": a.cost,
                "falsify": a.falsify,
                "baseline": ap["base_sha"],
                "contract": ap["contract_sha256"],
            },
        )
        write_json(path, ideas)
        print(json.dumps(item))
        return 0
    if a.cmd in ("build", "audit", "brief"):
        cfg = preferences()
        if cfg["execution"] == "local" and (a.agent != "generic" or a.command_template):
            raise ValueError("local execution requires manual handoff")
        if a.agent == "codex":
            role = {"build": "builder", "audit": "reviewer", "brief": "brief"}[a.cmd]
            settings = cfg["roles"].get(role, {})
            a.model = a.model or settings.get("model")
            a.effort = a.effort or settings.get("effort")
            if a.effort and a.effort not in EFFORTS:
                raise ValueError("invalid reasoning effort")
            if a.model is not None and (
                not isinstance(a.model, str)
                or not re.fullmatch(r"[a-zA-Z0-9][a-zA-Z0-9._/-]*", a.model)
            ):
                raise ValueError("invalid Codex model")
        elif a.effort:
            raise ValueError("--effort is supported only for Codex")
    if a.cmd == "doctor":
        print(
            f"Noether {VERSION}\nPython {platform.python_version()}\nGit {git('--version')}"
        )
        return 0
    if a.cmd == "invoke":
        return invoke(
            a.agent,
            Path(a.prompt_file),
            Path(a.output_file),
            a.model,
            a.command_template,
            timeout=a.timeout,
        )
    d = task_path(a.task)
    contract = d / "01_CONTRACT.md"
    if a.cmd == "init":
        d.mkdir(parents=True, exist_ok=True)
        init_meta = d / "init.json"
        if not contract.exists():
            base = git("rev-parse", "HEAD")
            write_json(init_meta, {"mode": a.mode})
            ctx = discover_project_context(repo_root())
            ctx_block = (
                "\n## Project context\n"
                + "\n".join(f"- {path}" for path in ctx)
                + "\n"
                if ctx
                else ""
            )
            contract.write_text(
                f"# {a.task}\n\nMode: {a.mode}\nBase SHA: {base}\n\n## Goal\nDescribe the outcome.\n{ctx_block}\n## Acceptance criteria\n- [ ] Define observable success\n\n## Assumptions\n- None\n\n## Protected paths\n- None\n\n## Invariants\n- None\n\n## Approval\nPending\n",
                encoding="utf-8",
            )
        else:
            recorded = (
                json.loads(init_meta.read_text(encoding="utf-8"))
                if init_meta.exists()
                else {}
            )
            match = re.search(
                r"(?m)^Mode: (standard|scientific)$",
                contract.read_text(encoding="utf-8"),
            )
            if (
                not recorded
                or not match
                or recorded.get("mode") != match.group(1)
                or a.mode != match.group(1)
            ):
                raise ValueError(
                    "task already initialized with a different or edited mode"
                )
        excl = repo_root() / git("rev-parse", "--git-path", "info/exclude")
        excl.parent.mkdir(parents=True, exist_ok=True)
        line = "/.noether/\n"
        current = excl.read_text(encoding="utf-8") if excl.exists() else ""
        if line not in current:
            with excl.open("a", encoding="utf-8") as stream:
                stream.write(
                    ("\n" if current and not current.endswith("\n") else "") + line
                )
        print(contract)
        return 0
    if not contract.is_file():
        raise ValueError("unknown task")
    if a.cmd == "align":
        print(contract.read_text(encoding="utf-8"))
        return 0
    if a.cmd == "approve":
        content = contract.read_text(encoding="utf-8")
        metadata = d / "init.json"
        mode_match = re.search(r"(?m)^Mode: (standard|scientific)$", content)
        recorded = (
            json.loads(metadata.read_text(encoding="utf-8"))
            if metadata.exists()
            else {}
        )
        if (
            not mode_match
            or len(re.findall(r"(?m)^Mode:", content)) != 1
            or recorded.get("mode") != mode_match.group(1)
        ):
            raise ValueError("contract mode changed since init")

        def section(title):
            match = re.search(
                rf"(?ms)^## {re.escape(title)}[ \t]*\n(.*?)(?=^## |\Z)", content
            )
            return match.group(1).strip() if match else ""

        goal = section("Goal")
        criteria = section("Acceptance criteria")
        if (
            not goal
            or goal == "Describe the outcome."
            or not criteria
            or criteria == "- [ ] Define observable success"
        ):
            raise ValueError(
                "contract needs a real Goal and Acceptance criteria before approval"
            )
        if mode_match.group(1) == "scientific":
            paths = [
                line.strip()[2:].strip().strip("`\"'")
                for line in section("Protected paths").splitlines()
                if line.strip().startswith("- ")
                and line.strip()[2:].strip().lower() != "none"
            ]
            invariants = re.findall(
                r"(?m)^[ \t]*-[ \t]*(INV-\d{2,})[ \t]+([^\n]+)$", section("Invariants")
            )
            if (
                not paths
                or not invariants
                or len({inv for inv, _ in invariants}) != len(invariants)
            ):
                raise ValueError(
                    "scientific contract needs protected paths and unique, described INV-xx invariants"
                )
            for path in paths:
                if subprocess.run(
                    ["git", "cat-file", "-e", f"HEAD:{path}"],
                    check=False,
                    capture_output=True,
                ).returncode:
                    raise ValueError(
                        "scientific protected paths must exist in base Git: " + path
                    )
            if any(text.lower() in ("none", "todo", "tbd") for _, text in invariants):
                raise ValueError("scientific invariants need real descriptions")
        if (
            f"Base SHA: {git('rev-parse', 'HEAD')}"
            not in contract.read_text(encoding="utf-8").splitlines()
        ):
            raise ValueError("base changed since init; start a new task")
        manifest = d / "02_RUN_MANIFEST.json"
        if manifest.exists():
            recorded = json.loads(manifest.read_text(encoding="utf-8"))
            if recorded.get("contract_sha256") != digest(contract):
                raise ValueError(
                    "contract changed after evidence was recorded; start a new task"
                )
        write_json(
            d / "approval.json",
            {"base_sha": git("rev-parse", "HEAD"), "contract_sha256": digest(contract)},
        )
        print("Approved and pinned.")
        return 0
    if a.cmd == "build":
        ap = approval(d)
        if not ap:
            raise ValueError("contract approval is missing or stale")
        wt = d / "worktree"
        branch = "feat/" + a.task
        if not wt.exists():
            git("worktree", "add", "-b", branch, str(wt), ap["base_sha"])
        prompt = d / "build.request.md"
        prompt.write_text(
            "Implement the approved task in this worktree.\n\n"
            + contract.read_text(encoding="utf-8"),
            encoding="utf-8",
        )
        return invoke(
            a.agent,
            prompt,
            d / "03_BUILD_LOG.md",
            a.model,
            a.command_template,
            wt,
            False,
            a.timeout,
            a.effort,
        )
    if a.cmd == "run":
        ap = approval(d)
        if not ap:
            raise ValueError("task approval is missing or stale")
        return run_check(a, d, ap)
    if a.cmd in ("audit", "brief"):
        return review_task(a, d, contract)
    return validate_task(a, d, contract)


if __name__ == "__main__":
    raise SystemExit(main())
