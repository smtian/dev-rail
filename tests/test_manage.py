"""Exercise lifecycle commands against a local Git remote."""

import os
from pathlib import Path
import shutil
import stat
import subprocess
import sys
import tempfile
import unittest


@unittest.skipIf(os.name == "nt", "POSIX symlink and shell wrapper lifecycle tests")
class ManageTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.home = Path(tmp.name)
        self.repo = self.home / "remote"
        self.root = self.home / ".local/share/shift-ward"
        self.link = self.home / ".local/bin/shiftw"
        self.env = dict(os.environ, HOME=str(self.home), GIT_CONFIG_NOSYSTEM="1",
                        GIT_CONFIG_GLOBAL=os.devnull, GIT_CONFIG_COUNT="1",
                        GIT_CONFIG_KEY_0=f"url.{self.repo}.insteadOf",
                        GIT_CONFIG_VALUE_0="https://github.com/smtian/shift-ward.git")
        self.call("git", "init", "-b", "main", str(self.repo))
        shutil.copy(Path(__file__).resolve().parents[1] / "init.py", self.repo)
        self.commit("first")
        self.call("git", "clone", self.env["GIT_CONFIG_VALUE_0"], str(self.root))
        self.link.parent.mkdir(parents=True)
        self.link.symlink_to(self.root / "init.py")

    def call(self, *args, success=True, env=None):
        res = subprocess.run(
            [str(a) for a in args],
            cwd=str(self.home),
            env=self.env if env is None else env,
            capture_output=True,
            text=True,
        )
        self.assertEqual(res.returncode == 0, success, res.stderr)
        return res.stdout

    def commit(self, text):
        (self.repo / "change").write_text(text, encoding="utf-8")
        self.call("git", "-C", self.repo, "add", ".")
        self.call("git", "-C", self.repo, "-c", "user.name=Test",
                  "-c", "user.email=test@example.org", "commit", "-m", text)

    def test_update_and_uninstall(self):
        before = self.call(self.link, "--version")
        self.commit("second")
        self.call(self.link, "update")
        self.assertNotEqual(before, self.call(self.link, "--version"))
        self.call(self.link, "uninstall", "--purge")
        self.assertFalse(self.root.exists())
        self.assertFalse(self.link.is_symlink())
        self.assertTrue(self.repo.exists())

    def test_protect_changes_and_unrelated_links(self):
        extra = self.root / "private"
        extra.touch()
        self.call(self.link, "uninstall", success=False)
        self.assertTrue(extra.exists())
        extra.unlink()
        self.link.unlink()
        self.link.symlink_to(self.repo / "init.py")
        self.call(self.root / "init.py", "uninstall", success=False)
        self.assertTrue(self.root.exists())
        self.assertTrue(self.link.is_symlink())

    def test_managed_wrapper_and_readonly_uninstall(self):
        self.link.unlink()
        self.link.write_text(
            f"#!/bin/sh\n# shiftward-managed\nexec '{sys.executable}' '{self.root / 'init.py'}' \"$@\"\n",
            encoding="utf-8",
        )
        self.link.chmod(0o755)
        self.commit("second")
        self.call(self.link, "update")
        # Simulate read-only files in .git (common on Windows packfiles)
        ro = next((self.root / ".git").rglob("*"))
        if ro.is_file():
            ro.chmod(stat.S_IREAD)
        self.call(self.link, "uninstall")
        self.assertFalse(self.root.exists())
        self.assertFalse(self.link.exists())

    def test_reject_unmanaged_wrapper_and_allow_symlinked_home(self):
        self.link.unlink()
        self.link.write_text("#!/bin/sh\necho custom\n", encoding="utf-8")
        self.link.chmod(0o755)
        self.call(sys.executable, self.root / "init.py", "uninstall", success=False)
        self.assertTrue(self.root.exists())

        self.link.unlink()
        self.link.symlink_to(self.root / "init.py")
        sym_home = self.home.parent / (self.home.name + "-sym")
        sym_home.symlink_to(self.home)
        self.addCleanup(sym_home.unlink)
        sym_env = dict(self.env, HOME=str(sym_home))
        self.call(self.link, "uninstall", env=sym_env)
        self.assertFalse(self.root.exists())
        self.assertFalse(self.link.is_symlink())
