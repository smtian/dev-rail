"""Exercise lifecycle commands against a local Git remote."""

import os
from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest


class ManageTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.home = Path(tmp.name)
        self.repo = self.home / "remote"
        self.root = self.home / ".local/share/dev-rail"
        self.link = self.home / ".local/bin/devr"
        self.env = dict(os.environ, HOME=str(self.home), GIT_CONFIG_NOSYSTEM="1",
                        GIT_CONFIG_GLOBAL=os.devnull, GIT_CONFIG_COUNT="1",
                        GIT_CONFIG_KEY_0=f"url.{self.repo}.insteadOf",
                        GIT_CONFIG_VALUE_0="https://github.com/smtian/dev-rail.git")
        self.call("git", "init", "-b", "main", self.repo)
        shutil.copy(Path(__file__).resolve().parents[1] / "init.py", self.repo)
        self.commit("first")
        self.call("git", "clone", self.env["GIT_CONFIG_VALUE_0"], self.root)
        self.link.parent.mkdir(parents=True)
        self.link.symlink_to(self.root / "init.py")

    def call(self, *args, success=True):
        res = subprocess.run(args, cwd=self.home, env=self.env, capture_output=True, text=True)
        self.assertEqual(res.returncode == 0, success, res.stderr)
        return res.stdout

    def commit(self, text):
        (self.repo / "change").write_text(text)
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
