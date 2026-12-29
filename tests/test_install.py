"""End-to-end tests for scripts/install.py against a local Git remote."""

from __future__ import annotations

import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
INSTALL_PY = ROOT / "scripts" / "install.py"


class InstallTests(unittest.TestCase):
    def setUp(self) -> None:
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.home = Path(tmp.name)
        self.remote = self.home / "remote"
        self.install_dir = self.home / ".local" / "share" / "shift-ward"
        self.bin_dir = self.home / ".local" / "bin"
        self.cmd = self.bin_dir / ("shiftw.cmd" if os.name == "nt" else "shiftw")
        self.env = dict(
            os.environ,
            HOME=str(self.home),
            USERPROFILE=str(self.home),
            GIT_CONFIG_NOSYSTEM="1",
            GIT_CONFIG_GLOBAL=os.devnull,
            GIT_CONFIG_COUNT="1",
            GIT_CONFIG_KEY_0=f"url.{self.remote}.insteadOf",
            GIT_CONFIG_VALUE_0="https://github.com/smtian/shift-ward.git",
        )
        self.run_cmd("git", "init", "-b", "main", str(self.remote))
        shutil.copy(ROOT / "init.py", self.remote / "init.py")
        shutil.copytree(ROOT / "templates", self.remote / "templates")
        self.commit("initial")

    def run_cmd(self, *args: str, success: bool = True) -> subprocess.CompletedProcess[str]:
        res = subprocess.run(
            [str(a) for a in args],
            cwd=str(self.home),
            env=self.env,
            capture_output=True,
            text=True,
        )
        self.assertEqual(res.returncode == 0, success, res.stdout + res.stderr)
        return res

    def commit(self, msg: str) -> None:
        (self.remote / "stamp.txt").write_text(msg, encoding="utf-8")
        self.run_cmd("git", "-C", str(self.remote), "add", ".")
        self.run_cmd(
            "git", "-C", str(self.remote),
            "-c", "user.name=Test", "-c", "user.email=test@example.org",
            "commit", "-m", msg,
        )

    def test_fresh_install_and_update(self) -> None:
        res = self.run_cmd(sys.executable, str(INSTALL_PY))
        self.assertIn("ShiftWard installed at", res.stdout)
        self.assertTrue((self.install_dir / "init.py").is_file())
        self.assertTrue(self.cmd.exists() or self.cmd.is_symlink())

        before = self.run_cmd(sys.executable, str(self.install_dir / "init.py"), "--version").stdout
        self.commit("second")
        self.run_cmd(sys.executable, str(INSTALL_PY))
        after = self.run_cmd(sys.executable, str(self.install_dir / "init.py"), "--version").stdout
        self.assertNotEqual(before, after)

    def test_refuses_unmanaged_command_and_dirty_checkout(self) -> None:
        self.bin_dir.mkdir(parents=True, exist_ok=True)
        self.cmd.write_text("#!/bin/sh\necho custom\n", encoding="utf-8")
        res = self.run_cmd(sys.executable, str(INSTALL_PY), success=False)
        self.assertIn("Refusing to replace", res.stderr)
        self.assertEqual(self.cmd.read_text(encoding="utf-8"), "#!/bin/sh\necho custom\n")

        self.cmd.unlink()
        self.run_cmd(sys.executable, str(INSTALL_PY))
        (self.install_dir / "dirty.txt").write_text("local change\n", encoding="utf-8")
        res = self.run_cmd(sys.executable, str(INSTALL_PY), success=False)
        self.assertIn("clean main branch", res.stderr)


if __name__ == "__main__":
    unittest.main()
