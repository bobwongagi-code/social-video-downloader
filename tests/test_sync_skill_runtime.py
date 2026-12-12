import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parent.parent
SCRIPT = ROOT / "scripts" / "sync_skill_runtime.py"


class SkillRuntimeSyncTests(unittest.TestCase):
    def invoke(self, home: Path, *args: str, **env: str) -> subprocess.CompletedProcess:
        return subprocess.run(
            [sys.executable, str(SCRIPT), *args], text=True, capture_output=True,
            env={"HOME": str(home), "PATH": os.environ["PATH"], **env},
        )

    def test_default_links_once_and_checks_without_copying(self):
        with tempfile.TemporaryDirectory() as temp:
            home = Path(temp)
            link = home / ".agents/skills/social-video-downloader"
            self.assertEqual(self.invoke(home, "--check").returncode, 1)
            self.assertFalse(link.parent.exists())
            for action in ("--install", "--install", "--check"):
                result = self.invoke(home, action, CODEX_HOME=str(home / ".codex"))
                self.assertEqual(result.returncode, 0, result.stderr)
                self.assertTrue(link.is_symlink())
                self.assertTrue(link.samefile(ROOT))
            self.assertFalse((home / ".codex").exists())

    def test_custom_home_and_legacy_copy_are_supported(self):
        with tempfile.TemporaryDirectory() as temp:
            home = Path(temp)
            custom = home / "custom"
            self.assertEqual(self.invoke(home, "--install", CODEX_HOME=str(custom)).returncode, 0)
            self.assertTrue((custom / "skills/social-video-downloader/SKILL.md").is_file())
            custom.rename(home / ".codex")
            self.assertEqual(self.invoke(home, "--check").returncode, 0)
            link = home / ".agents/skills/social-video-downloader"
            link.parent.mkdir(parents=True)
            link.symlink_to(ROOT, target_is_directory=True)
            self.assertIn("Two installations", self.invoke(home, "--install").stderr)

    def test_install_does_not_follow_a_foreign_or_broken_link(self):
        with tempfile.TemporaryDirectory() as temp:
            home = Path(temp)
            target = home / ".agents/skills/social-video-downloader"
            target.parent.mkdir(parents=True)
            other = home / "other"
            target.symlink_to(other, target_is_directory=True)
            self.assertEqual(self.invoke(home, "--install").returncode, 1)
            self.assertFalse(other.exists())
            other.mkdir()
            self.assertEqual(self.invoke(home, "--install").returncode, 1)
            self.assertEqual(list(other.iterdir()), [])

    def test_copy_refuses_linked_scripts_before_writing_files(self):
        with tempfile.TemporaryDirectory() as temp:
            home = Path(temp)
            target = home / "install/skills/social-video-downloader"
            target.mkdir(parents=True)
            other = home / "other"
            other.mkdir()
            (target / "scripts").symlink_to(other, target_is_directory=True)
            result = self.invoke(home, "--install", "--target-root", str(home / "install"))
            self.assertEqual(result.returncode, 1)
            self.assertFalse((target / "SKILL.md").exists())
            self.assertEqual(list(other.iterdir()), [])

    def test_install_then_check_matches_source(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            target_root = Path(temporary) / "codex-home"
            install = subprocess.run(
                [sys.executable, str(SCRIPT), "--install", "--target-root", str(target_root)],
                capture_output=True,
                text=True,
                check=False,
            )
            self.assertEqual(install.returncode, 0, install.stderr)

            check = subprocess.run(
                [sys.executable, str(SCRIPT), "--check", "--target-root", str(target_root)],
                capture_output=True,
                text=True,
                check=False,
            )
            self.assertEqual(check.returncode, 0, check.stderr)
            self.assertTrue(
                (target_root / "skills" / "social-video-downloader" / "scripts" / "download_workflow.py").is_file()
            )

    def test_check_rejects_stale_runtime_file(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            target_root = Path(temporary) / "codex-home"
            install = subprocess.run(
                [sys.executable, str(SCRIPT), "--install", "--target-root", str(target_root)],
                capture_output=True,
                text=True,
                check=False,
            )
            self.assertEqual(install.returncode, 0, install.stderr)

            installed_script = (
                target_root / "skills" / "social-video-downloader" / "scripts" / "constants.py"
            )
            installed_script.write_text(installed_script.read_text(encoding="utf-8") + "\n", encoding="utf-8")
            check = subprocess.run(
                [sys.executable, str(SCRIPT), "--check", "--target-root", str(target_root)],
                capture_output=True,
                text=True,
                check=False,
            )
            self.assertEqual(check.returncode, 1)
            self.assertIn("stale: scripts/constants.py", check.stderr)


if __name__ == "__main__":
    unittest.main()
