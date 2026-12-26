#!/usr/bin/env python3
"""Install or remove the Noether skill and user CLI."""

from __future__ import annotations
import argparse, datetime, hashlib, json, os, shlex, shutil, sys, tempfile
from pathlib import Path

MARKER = ".noether-installed"


def source_dir() -> Path:
    return Path(__file__).resolve().parent / "skills" / "noether"


def normalize_target(path: Path) -> Path:
    return Path(os.path.abspath(os.path.expanduser(str(path))))


def targets(
    home: Path, extra_targets: list[Path] | None = None
) -> tuple[list[Path], Path]:
    raw = [
        home / ".agents/skills/noether",
        home / ".claude/skills/noether",
        home / ".gemini/config/skills/noether",
        *(normalize_target(p) for p in (extra_targets or [])),
    ]
    dirs: list[Path] = []
    seen: set[Path] = set()
    for p in raw:
        if p == p.parent:
            raise RuntimeError(f"Refusing root target path: {p}")
        if p not in seen:
            seen.add(p)
            dirs.append(p)
    for i, a in enumerate(dirs):
        for b in dirs[i + 1 :]:
            if a in b.parents or b in a.parents:
                raise RuntimeError(f"Refusing overlapping target paths: {a} and {b}")
    return (
        dirs,
        home / (".local/bin/noether.cmd" if os.name == "nt" else ".local/bin/noether"),
    )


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
    for p in [*paths, command]:
        for parent in p.parents:
            if parent.exists() and parent.is_symlink():
                raise RuntimeError(f"Refusing linked parent path: {parent}")


def install(home: Path, extra_targets: list[Path] | None = None) -> None:
    dirs, command = targets(home, extra_targets)
    preflight(dirs, command)
    src = source_dir()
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
            if dest in dirs:
                shutil.copytree(src, tmp, ignore=shutil.ignore_patterns("__pycache__"))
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
            for extra in dirs[3:]:
                print("Target:", extra)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
