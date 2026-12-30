#!/usr/bin/env python3
"""Install or remove the Noether skill and user CLI."""

from __future__ import annotations
import argparse, datetime, hashlib, json, os, shlex, shutil, sys, tempfile
from pathlib import Path

MARKER = ".noether-installed"


def source_dir() -> Path:
    return Path(__file__).resolve().parent / "skills" / "noether"


def skill_sources() -> list[Path]:
    primary = source_dir()
    companions = sorted(
        p
        for p in primary.parent.glob("noether-*")
        if p.is_dir() and (p / "SKILL.md").is_file()
    )
    return [primary, *companions]


def normalize_target(path: Path) -> Path:
    return Path(os.path.abspath(os.path.expanduser(str(path))))


def target_pairs(
    home: Path, extra_targets: list[Path] | None = None
) -> tuple[list[tuple[Path, Path]], Path]:
    sources = skill_sources()
    primary = sources[0]
    companions = sources[1:]
    raw: list[tuple[Path, Path]] = []
    for src in sources:
        raw.extend(
            [
                (home / ".agents/skills" / src.name, src),
                (home / ".claude/skills" / src.name, src),
                (home / ".gemini/config/skills" / src.name, src),
            ]
        )
    for extra in extra_targets or []:
        norm = normalize_target(extra)
        raw.append((norm, primary))
        if norm.name == primary.name:
            for comp in companions:
                raw.append((norm.parent / comp.name, comp))
    pairs: list[tuple[Path, Path]] = []
    seen: set[Path] = set()
    for dest, src in raw:
        if dest == dest.parent:
            raise RuntimeError(f"Refusing root target path: {dest}")
        if dest not in seen:
            seen.add(dest)
            pairs.append((dest, src))
    dirs = [dest for dest, _ in pairs]
    for i, a in enumerate(dirs):
        for b in dirs[i + 1 :]:
            if a in b.parents or b in a.parents:
                raise RuntimeError(f"Refusing overlapping target paths: {a} and {b}")
    return (
        pairs,
        home / (".local/bin/noether.cmd" if os.name == "nt" else ".local/bin/noether"),
    )


def targets(
    home: Path, extra_targets: list[Path] | None = None
) -> tuple[list[Path], Path]:
    pairs, command = target_pairs(home, extra_targets)
    return ([dest for dest, _ in pairs], command)


def tree_hash(path: Path) -> str:
    h = hashlib.sha256()
    for p in sorted(
        x
        for x in path.rglob("*")
        if x.is_file() and x.name != MARKER and "__pycache__" not in x.parts
    ):
        h.update(p.relative_to(path).as_posix().encode())
        h.update(p.read_bytes())
    return h.hexdigest()


def owned(path: Path) -> bool:
    if path.is_symlink() or not path.is_dir():
        return False
    try:
        m = json.loads((path / MARKER).read_text(encoding="utf8"))
        if m.get("hash") != tree_hash(path):
            return False
        return not any(p.is_symlink() for p in path.rglob("*"))
    except (OSError, ValueError, AttributeError):
        return False


def preflight(paths: list[Path], command: Path) -> None:
    for p in paths:
        if p.is_symlink() or (p.exists() and not owned(p)):
            raise RuntimeError(
                f"Refusing to replace unowned, modified, or linked path: {p}"
            )
    marker = command.with_name(command.name + ".noether-owned")
    if (
        marker.is_symlink()
        or (marker.exists() and not command.exists())
        or command.is_symlink()
        or (
            command.exists()
            and not (
                marker.is_file()
                and marker.read_text(encoding="utf8").strip()
                == hashlib.sha256(command.read_bytes()).hexdigest()
            )
        )
    ):
        raise RuntimeError(f"Refusing to replace unowned or linked command: {command}")
    system_symlinks = (
        {Path("/var"), Path("/tmp"), Path("/etc")}
        if sys.platform == "darwin"
        else set()
    )
    for p in [*paths, command]:
        for parent in p.parents:
            if parent in system_symlinks:
                continue
            if parent.exists() and parent.is_symlink():
                raise RuntimeError(f"Refusing linked parent path: {parent}")


def install(home: Path, extra_targets: list[Path] | None = None) -> None:
    pairs, command = target_pairs(home, extra_targets)
    dirs = [dest for dest, _ in pairs]
    src_by_dest = dict(pairs)
    preflight(dirs, command)
    for src in {s for _, s in pairs}:
        if not src.is_dir():
            raise RuntimeError(f"Skill source missing: {src}")
    marker = command.with_name(command.name + ".noether-owned")
    stamp = datetime.datetime.now(datetime.timezone.utc).strftime("%Y%m%d-%H%M%S-%f")
    destinations = [*dirs, command, marker]
    staged: dict[Path, Path] = {}
    backups: dict[Path, Path] = {}
    swapped: list[Path] = []
    created_parents: list[Path] = []

    def ensure_parent(parent: Path) -> None:
        missing = []
        current = parent
        while not current.exists():
            missing.append(current)
            current = current.parent
        parent.mkdir(parents=True, exist_ok=True)
        created_parents.extend(reversed(missing))

    try:
        for dest in destinations:
            ensure_parent(dest.parent)
            temp_dir = Path(tempfile.mkdtemp(prefix=".noether-stage-", dir=dest.parent))
            tmp = temp_dir / dest.name
            staged[dest] = tmp
            if dest in src_by_dest:
                shutil.copytree(
                    src_by_dest[dest], tmp, ignore=shutil.ignore_patterns("__pycache__")
                )
                (tmp / MARKER).write_text(
                    json.dumps({"hash": tree_hash(tmp)}) + "\n", encoding="utf8"
                )
        if os.name == "nt":
            body = '@echo off\r\npython "%~dp0..\\..\\.agents\\skills\\noether\\scripts\\noether.py" %*\r\n'
        else:
            body = (
                "#!/bin/sh\nexec python3 "
                + shlex.quote(str(dirs[0] / "scripts/noether.py"))
                + ' "$@"\n'
            )
        staged[command].write_text(body, encoding="utf8", newline="")
        if os.name != "nt":
            staged[command].chmod(0o755)
        staged[marker].write_text(
            hashlib.sha256(staged[command].read_bytes()).hexdigest() + "\n",
            encoding="utf8",
        )

        backup_root = dirs[0].parent.parent / (".noether-backup-" + stamp)
        for dest in destinations:
            if dest.exists():
                try:
                    rel = dest.relative_to(home)
                except ValueError:
                    backup = dest.parent / f".noether-backup-{stamp}-{dest.name}"
                else:
                    backup = backup_root / rel
                ensure_parent(backup.parent)
                dest.replace(backup)
                backups[dest] = backup
            staged[dest].replace(dest)
            swapped.append(dest)
    except Exception:
        rollback_failed = False
        for dest in reversed(swapped):
            try:
                if dest.is_dir() and not dest.is_symlink():
                    shutil.rmtree(dest)
                elif dest.exists() or dest.is_symlink():
                    dest.unlink()
                if dest in backups:
                    backups[dest].replace(dest)
            except OSError:
                rollback_failed = True
        # A backup may have been moved before the install rename failed.
        for dest, backup in reversed(list(backups.items())):
            if dest not in swapped and backup.exists():
                try:
                    backup.replace(dest)
                except OSError:
                    rollback_failed = True
        if rollback_failed:
            raise RuntimeError(
                "Install failed and rollback was incomplete; backups were preserved"
            )
        raise
    finally:
        for tmp in staged.values():
            if tmp.parent.exists():
                shutil.rmtree(tmp.parent, ignore_errors=True)
        for parent in reversed(created_parents):
            try:
                parent.rmdir()
            except OSError:
                pass


def uninstall(home: Path, extra_targets: list[Path] | None = None) -> None:
    dirs, command = targets(home, extra_targets)
    preflight(dirs, command)
    for p in dirs:
        if p.exists():
            shutil.rmtree(p)
    if command.exists():
        command.unlink()
    marker = command.with_name(command.name + ".noether-owned")
    if marker.exists():
        marker.unlink()


def main() -> int:
    ap = argparse.ArgumentParser(
        description="Install or remove the Noether skill and user CLI."
    )
    ap.add_argument("--uninstall", action="store_true")
    ap.add_argument("--home", type=Path, default=Path.home())
    ap.add_argument(
        "--target",
        action="append",
        type=Path,
        default=[],
        metavar="PATH",
        help="Additional skill directory to install or remove (repeatable).",
    )
    a = ap.parse_args()
    home = a.home.expanduser().resolve()
    try:
        (uninstall if a.uninstall else install)(home, a.target)
    except (OSError, RuntimeError) as e:
        print(e, file=sys.stderr)
        return 1
    if a.uninstall:
        print("Noether removed.")
    else:
        dirs, command = targets(home, a.target)
        print("Noether installed. Open a new assistant session.")
        print("CLI:", command)
        if a.target:
            default_count = len(skill_sources()) * 3
            for extra in dirs[default_count:]:
                print("Target:", extra)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
