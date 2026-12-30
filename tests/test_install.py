import importlib.util
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]
SPEC = importlib.util.spec_from_file_location("noether_install", ROOT / "install.py")
INSTALLER = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(INSTALLER)


class InstallTests(unittest.TestCase):
    def run_installer(self, home, *args):
        return subprocess.run(
            [sys.executable, str(ROOT / "install.py"), "--home", str(home), *args],
            capture_output=True,
            text=True,
        )

    def test_install_uninstall_isolated_home(self):
        with tempfile.TemporaryDirectory(prefix="noether ü ") as d:
            home = Path(d) / "home with spaces"
            p = self.run_installer(home)
            self.assertEqual(p.returncode, 0, p.stderr)
            dirs = [
                home / ".agents/skills/noether",
                home / ".claude/skills/noether",
                home / ".gemini/config/skills/noether",
            ]
            self.assertTrue(all((x / "SKILL.md").is_file() for x in dirs))
            command = (
                home / ".local/bin" / ("noether.cmd" if os.name == "nt" else "noether")
            )
            self.assertTrue(command.is_file())
            self.assertEqual(
                subprocess.run(
                    [str(command), "--version"], capture_output=True
                ).returncode,
                0,
            )
            self.assertEqual(self.run_installer(home).returncode, 0)
            self.assertEqual(self.run_installer(home, "--uninstall").returncode, 0)
            self.assertFalse(any(x.exists() for x in dirs))
            self.assertFalse(command.exists())

    def test_preflight_refuses_unowned_without_partial_install(self):
        with tempfile.TemporaryDirectory() as d:
            home = Path(d)
            bad = home / ".claude/skills/noether"
            bad.mkdir(parents=True)
            (bad / "keep").write_text("user")
            p = self.run_installer(home)
            self.assertNotEqual(p.returncode, 0)
            self.assertFalse((home / ".agents/skills/noether").exists())
            self.assertEqual((bad / "keep").read_text(), "user")

    def test_preflight_refuses_modified_owned_content(self):
        with tempfile.TemporaryDirectory() as d:
            home = Path(d)
            self.assertEqual(self.run_installer(home).returncode, 0)
            f = home / ".agents/skills/noether/SKILL.md"
            f.write_text("edited")
            p = self.run_installer(home)
            self.assertNotEqual(p.returncode, 0)
            self.assertEqual(f.read_text(), "edited")

    def snapshot(self, home):
        dirs, command = INSTALLER.targets(home)
        paths = [*dirs, command, command.with_name(command.name + ".noether-owned")]
        result = {}
        for path in paths:
            if path.is_dir():
                for child in path.rglob("*"):
                    if child.is_file():
                        result[child.relative_to(home)] = child.read_bytes()
            elif path.is_file():
                result[path.relative_to(home)] = path.read_bytes()
        return result

    def check_rollback(self, upgrade, failure_at):
        with tempfile.TemporaryDirectory() as d:
            home = Path(d) / "home"
            source = Path(d) / "version"
            source.mkdir()
            content = source / "SKILL.md"
            content.write_bytes(b"old")
            with mock.patch.object(INSTALLER, "source_dir", return_value=source):
                if upgrade:
                    INSTALLER.install(home)
                before = self.snapshot(home)
                content.write_bytes(b"new")
                real_replace = Path.replace
                count = 0

                def fail_once(path, target):
                    nonlocal count
                    count += 1
                    if count == failure_at:
                        raise OSError("simulated rename failure")
                    return real_replace(path, target)

                with mock.patch.object(Path, "replace", fail_once):
                    with self.assertRaisesRegex(OSError, "simulated rename failure"):
                        INSTALLER.install(home)
                self.assertEqual(self.snapshot(home), before)
                self.assertFalse(list(home.rglob(".noether-stage-*")))

    def test_every_fresh_install_swap_rolls_back(self):
        for position in range(1, 6):
            with self.subTest(position=position):
                self.check_rollback(False, position)

    def test_every_upgrade_swap_restores_prior_version(self):
        for position in range(1, 11):
            with self.subTest(position=position):
                self.check_rollback(True, position)

    def test_staged_copy_failure_leaves_no_partial_install(self):
        with tempfile.TemporaryDirectory() as d:
            home = Path(d) / "home"
            with mock.patch.object(
                INSTALLER.shutil, "copytree", side_effect=OSError("copy failed")
            ):
                with self.assertRaises(OSError):
                    INSTALLER.install(home)
            self.assertEqual(self.snapshot(home), {})

    def test_custom_target_install_upgrade_and_uninstall(self):
        with tempfile.TemporaryDirectory(prefix="noether ü ") as d:
            base = Path(d).resolve()
            home = base / "home"
            external = base / "custom agent" / "skills" / "noether"
            nested = home / ".cursor" / "skills" / "noether"
            p = self.run_installer(
                home,
                "--target",
                str(nested),
                "--target",
                str(external),
                "--target",
                str(external),
            )
            self.assertEqual(p.returncode, 0, p.stderr)
            self.assertTrue((home / ".agents/skills/noether/SKILL.md").is_file())
            self.assertTrue((nested / "SKILL.md").is_file())
            self.assertTrue((external / "SKILL.md").is_file())
            # Upgrade works for both inside-home and outside-home custom targets.
            p2 = self.run_installer(
                home, "--target", str(nested), "--target", str(external)
            )
            self.assertEqual(p2.returncode, 0, p2.stderr)
            self.assertTrue(
                list(external.parent.glob(".noether-backup-*-noether"))
            )
            # Uninstall removes defaults and specified custom targets.
            p3 = self.run_installer(
                home,
                "--uninstall",
                "--target",
                str(nested),
                "--target",
                str(external),
            )
            self.assertEqual(p3.returncode, 0, p3.stderr)
            self.assertFalse(nested.exists())
            self.assertFalse(external.exists())
            self.assertFalse((home / ".agents/skills/noether").exists())

    def test_unowned_custom_target_aborts_without_touching_defaults(self):
        with tempfile.TemporaryDirectory() as d:
            base = Path(d).resolve()
            home = base / "home"
            custom = base / "other-agent" / "noether"
            custom.mkdir(parents=True)
            (custom / "keep.txt").write_text("user", encoding="utf8")
            p = self.run_installer(home, "--target", str(custom))
            self.assertNotEqual(p.returncode, 0)
            self.assertFalse((home / ".agents/skills/noether").exists())
            self.assertEqual((custom / "keep.txt").read_text(encoding="utf8"), "user")

    def test_overlapping_custom_targets_rejected(self):
        with tempfile.TemporaryDirectory() as d:
            base = Path(d).resolve()
            home = base / "home"
            parent = base / "agent"
            child = parent / "noether"
            p = self.run_installer(
                home, "--target", str(parent), "--target", str(child)
            )
            self.assertNotEqual(p.returncode, 0)
            self.assertFalse((home / ".agents/skills/noether").exists())

    def test_companion_slash_command_skills_install_and_uninstall(self):
        expected = [
            "noether",
            "noether-audit",
            "noether-brief",
            "noether-help",
            "noether-interview",
            "noether-night",
        ]
        with tempfile.TemporaryDirectory() as d:
            base = Path(d).resolve()
            home = base / "home"
            custom = base / "cursor" / "skills" / "noether"
            p = self.run_installer(home, "--target", str(custom))
            self.assertEqual(p.returncode, 0, p.stderr)
            for name in expected:
                for root in (
                    home / ".agents/skills",
                    home / ".claude/skills",
                    home / ".gemini/config/skills",
                    custom.parent,
                ):
                    self.assertTrue((root / name / "SKILL.md").is_file(), f"missing {root / name}")
            p2 = self.run_installer(home, "--uninstall", "--target", str(custom))
            self.assertEqual(p2.returncode, 0, p2.stderr)
            for name in expected:
                self.assertFalse((home / ".agents/skills" / name).exists())
                self.assertFalse((custom.parent / name).exists())

    def test_user_symlink_parent_is_still_refused(self):
        with tempfile.TemporaryDirectory() as d:
            base = Path(d).resolve()
            home = base / "home"
            real_dir = base / "real"
            real_dir.mkdir()
            linked_parent = base / "linked"
            try:
                linked_parent.symlink_to(real_dir, target_is_directory=True)
            except OSError:
                self.skipTest("symlink creation not permitted in this environment")
            p = self.run_installer(home, "--target", str(linked_parent / "noether"))
            self.assertNotEqual(p.returncode, 0)
            self.assertIn("Refusing linked parent path", p.stderr)


if __name__ == "__main__":
    unittest.main()
