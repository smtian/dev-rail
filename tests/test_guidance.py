"""End-to-end tests for init.py and templates/scripts/check."""

from __future__ import annotations

import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
INIT_PY = ROOT / "init.py"


def run(cmd: list[str], cwd: Path) -> subprocess.CompletedProcess[str]:
    env = os.environ.copy()
    env["GIT_CONFIG_GLOBAL"] = os.devnull
    env["GIT_CONFIG_NOSYSTEM"] = "1"
    env.setdefault("GIT_AUTHOR_NAME", "Test User")
    env.setdefault("GIT_AUTHOR_EMAIL", "test@example.com")
    env.setdefault("GIT_COMMITTER_NAME", "Test User")
    env.setdefault("GIT_COMMITTER_EMAIL", "test@example.com")
    return subprocess.run(cmd, cwd=str(cwd), capture_output=True, text=True, env=env, check=False)


def init_git(repo: Path) -> None:
    res = run(["git", "init", "-q"], repo)
    assert res.returncode == 0, res.stderr


class DevGuidanceTests(unittest.TestCase):
    def test_default_init_and_real_commit(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            repo = Path(tmp) / "demo-cli"
            repo.mkdir()
            init_git(repo)

            res = run([sys.executable, str(INIT_PY), str(repo)], ROOT)
            self.assertEqual(res.returncode, 0, res.stdout + res.stderr)

            expected = [
                "AGENTS.md",
                "docs/DESIGN.md",
                "docs/STATUS.md",
                "docs/LESSONS.md",
                "scripts/check",
                ".githooks/pre-commit",
            ]
            for rel in expected:
                self.assertTrue((repo / rel).exists(), f"Missing {rel}")
            self.assertFalse((repo / "CLAUDE.md").exists())
            self.assertFalse((repo / "GEMINI.md").exists())
            self.assertFalse((repo / "docs/EXPERIMENTS.md").exists())

            agents = (repo / "AGENTS.md").read_text(encoding="utf-8")
            self.assertIn("demo-cli", agents)
            self.assertNotIn("{{", agents)

            hooks_path = run(["git", "config", "--get", "core.hooksPath"], repo)
            self.assertEqual(hooks_path.stdout.strip(), ".githooks")

            self.assertEqual(run([str(repo / "scripts/check")], repo).returncode, 0)

            run(["git", "add", "."], repo)
            commit = run(["git", "commit", "-m", "chore: init"], repo)
            self.assertEqual(commit.returncode, 0, commit.stdout + commit.stderr)

    def test_bio_and_ci_flags(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            repo = Path(tmp) / "bio-tool"
            repo.mkdir()
            init_git(repo)

            res = run([sys.executable, str(INIT_PY), str(repo), "--bio", "--ci"], ROOT)
            self.assertEqual(res.returncode, 0, res.stdout + res.stderr)
            self.assertTrue((repo / "docs/EXPERIMENTS.md").exists())
            self.assertTrue((repo / ".github/workflows/ci.yml").exists())
            self.assertIn("Scientific & Comp-Bio Invariants", (repo / "AGENTS.md").read_text(encoding="utf-8"))
            self.assertIn("BIO_MODE = True", (repo / "scripts/check").read_text(encoding="utf-8"))

    def test_dry_run_and_idempotency(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            repo = Path(tmp) / "existing-repo"
            repo.mkdir()

            dry = run([sys.executable, str(INIT_PY), str(repo), "--dry-run"], ROOT)
            self.assertEqual(dry.returncode, 0)
            self.assertFalse((repo / "AGENTS.md").exists())

            (repo / "AGENTS.md").write_text("# Custom AGENTS\n", encoding="utf-8")
            res = run([sys.executable, str(INIT_PY), str(repo)], ROOT)
            self.assertEqual(res.returncode, 0, res.stdout + res.stderr)
            self.assertEqual((repo / "AGENTS.md").read_text(encoding="utf-8"), "# Custom AGENTS\n")

            forced = run([sys.executable, str(INIT_PY), str(repo), "--force"], ROOT)
            self.assertEqual(forced.returncode, 0)
            self.assertIn("existing-repo", (repo / "AGENTS.md").read_text(encoding="utf-8"))

    def test_doc_budgets_and_broken_links_block_commit(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            repo = Path(tmp) / "doc-gate"
            repo.mkdir()
            init_git(repo)
            self.assertEqual(run([sys.executable, str(INIT_PY), str(repo)], ROOT).returncode, 0)

            # Exceed AGENTS.md line budget (>100 lines)
            (repo / "AGENTS.md").write_text("# AGENTS\n" + "line\n" * 105, encoding="utf-8")
            run(["git", "add", "AGENTS.md"], repo)
            commit = run(["git", "commit", "-m", "bloat"], repo)
            self.assertNotEqual(commit.returncode, 0)
            self.assertIn("AGENTS.md is 106 lines", commit.stderr)

            # Fix AGENTS.md, break a link in docs/DESIGN.md
            run([sys.executable, str(INIT_PY), str(repo), "--force"], ROOT)
            (repo / "docs/DESIGN.md").write_text("# Design\nSee [missing](NO_SUCH_FILE.md).\n", encoding="utf-8")
            res = run([str(repo / "scripts/check"), "--fast"], repo)
            self.assertNotEqual(res.returncode, 0)
            self.assertIn("Broken link", res.stderr)

    def test_safety_and_bio_file_guards(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            repo = Path(tmp) / "bio-safety"
            repo.mkdir()
            init_git(repo)
            self.assertEqual(run([sys.executable, str(INIT_PY), str(repo), "--bio"], ROOT).returncode, 0)

            # Block .env
            (repo / ".env").write_text("SECRET=123\n", encoding="utf-8")
            run(["git", "add", ".env"], repo)
            res = run([str(repo / "scripts/check"), "--fast"], repo)
            self.assertNotEqual(res.returncode, 0)
            self.assertIn("Blocked env/secret file", res.stderr)
            run(["git", "rm", "-f", "--cached", ".env"], repo)
            (repo / ".env").unlink()

            # Block private key
            (repo / "key.txt").write_text("-----BEGIN RSA PRIVATE KEY-----\nabc\n", encoding="utf-8")
            run(["git", "add", "key.txt"], repo)
            res = run([str(repo / "scripts/check"), "--fast"], repo)
            self.assertNotEqual(res.returncode, 0)
            self.assertIn("private key", res.stderr)
            run(["git", "rm", "-f", "--cached", "key.txt"], repo)
            (repo / "key.txt").unlink()

            # Block >5 MB file
            (repo / "big.bin").write_bytes(b"\x00" * (6 * 1024 * 1024))
            run(["git", "add", "big.bin"], repo)
            res = run([str(repo / "scripts/check"), "--fast"], repo)
            self.assertNotEqual(res.returncode, 0)
            self.assertIn("exceeds 5 MB", res.stderr)
            run(["git", "rm", "-f", "--cached", "big.bin"], repo)
            (repo / "big.bin").unlink()

            # Block raw bio data outside tests/fixtures/
            (repo / "data").mkdir()
            (repo / "data/sample.fastq.gz").write_bytes(b"fakegz")
            run(["git", "add", "data/sample.fastq.gz"], repo)
            res = run([str(repo / "scripts/check"), "--fast"], repo)
            self.assertNotEqual(res.returncode, 0)
            self.assertIn("Blocked raw bio/checkpoint file", res.stderr)
            run(["git", "rm", "-f", "--cached", "data/sample.fastq.gz"], repo)
            (repo / "data/sample.fastq.gz").unlink()

            # Allow tiny bio fixture inside tests/fixtures/
            (repo / "tests/fixtures").mkdir(parents=True)
            (repo / "tests/fixtures/tiny.fastq.gz").write_bytes(b"fakegz")
            run(["git", "add", "tests/fixtures/tiny.fastq.gz"], repo)
            res = run([str(repo / "scripts/check"), "--fast"], repo)
            self.assertEqual(res.returncode, 0, res.stdout + res.stderr)

    def test_existing_hooks_and_check_are_preserved(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            repo = Path(tmp)
            init_git(repo)
            run(["git", "config", "core.hooksPath", "custom-hooks"], repo)
            result = run([sys.executable, str(INIT_PY)], repo)
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertEqual(run(["git", "config", "core.hooksPath"], repo).stdout.strip(), "custom-hooks")
            self.assertFalse((repo / ".githooks/pre-commit").exists())

        with tempfile.TemporaryDirectory() as tmp:
            repo = Path(tmp)
            init_git(repo)
            hook = repo / ".git/hooks/pre-commit"
            hook.write_text("#!/bin/sh\nexit 1\n")
            result = run([sys.executable, str(INIT_PY)], repo)
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertEqual(run(["git", "config", "--get", "core.hooksPath"], repo).returncode, 1)

        with tempfile.TemporaryDirectory() as tmp:
            repo = Path(tmp)
            init_git(repo)
            (repo / "scripts").mkdir()
            (repo / "scripts/check").write_text("raise SystemExit(99)\n")
            result = run([sys.executable, str(INIT_PY)], repo)
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertFalse((repo / ".githooks/pre-commit").exists())
            self.assertEqual(run(["git", "config", "--get", "core.hooksPath"], repo).returncode, 1)

    def test_nested_target_and_external_symlink(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            repo = Path(tmp)
            init_git(repo)
            child = repo / "child"
            result = run([sys.executable, str(INIT_PY), str(child)], repo)
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertEqual(run(["git", "config", "--get", "core.hooksPath"], repo).returncode, 1)

            target = repo / "other"
            target.mkdir()
            (target / "scripts").symlink_to(repo, target_is_directory=True)
            result = run([sys.executable, str(INIT_PY), str(target)], repo)
            self.assertNotEqual(result.returncode, 0)
            self.assertIn("symlink", result.stderr)
            self.assertFalse((repo / "check").exists())
            self.assertFalse((target / "AGENTS.md").exists())

    def test_partial_staging_and_unusual_filename(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            repo = Path(tmp)
            init_git(repo)
            self.assertEqual(run([sys.executable, str(INIT_PY)], repo).returncode, 0)
            path = repo / "key\nwith spaces.txt"
            marker = "-----BEGIN RSA PRIVATE KEY-----\n"
            path.write_text(marker)
            self.assertEqual(run(["git", "add", path.name], repo).returncode, 0)
            path.write_text("clean\n")
            commit = run(["git", "commit", "-m", "unsafe"], repo)
            self.assertNotEqual(commit.returncode, 0)
            self.assertIn("private key", commit.stderr)
            self.assertEqual(run(["git", "add", path.name], repo).returncode, 0)
            path.write_text(marker)
            commit = run(["git", "commit", "-m", "safe"], repo)
            self.assertEqual(commit.returncode, 0, commit.stderr)
            full = run(["./scripts/check"], repo)
            self.assertNotEqual(full.returncode, 0)
            self.assertIn("private key", full.stderr)

    def test_partial_results_and_unittest_discovery(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            repo = Path(tmp)
            init_git(repo)
            self.assertEqual(run([sys.executable, str(INIT_PY)], repo).returncode, 0)
            full = run(["./scripts/check"], repo)
            self.assertEqual(full.returncode, 0)
            self.assertIn("[PARTIAL]", full.stdout)
            self.assertIn("[SKIP]", full.stdout)
            self.assertNotIn("[PASS]", full.stdout)
            strict = run(["./scripts/check", "--strict"], repo)
            self.assertNotEqual(strict.returncode, 0)
            self.assertIn("No project checks", strict.stdout)

            (repo / "tests").mkdir()
            case = repo / "tests/test_example.py"
            case.write_text("def test_example(): pass\n")
            empty = run(["./scripts/check"], repo)
            self.assertNotEqual(empty.returncode, 0)
            self.assertIn("No unittest cases", empty.stderr)
            case.write_text("import unittest\nclass Example(unittest.TestCase):\n    def test_ok(self): pass\n")
            todo_fail = run(["./scripts/check", "--strict"], repo)
            self.assertNotEqual(todo_fail.returncode, 0)
            self.assertIn("TODO placeholders", todo_fail.stderr)
            agents = repo / "AGENTS.md"
            agents.write_text(agents.read_text().replace("TODO:", "Done:"), encoding="utf-8")
            passed = run(["./scripts/check", "--strict"], repo)
            self.assertEqual(passed.returncode, 0, passed.stderr)
            self.assertIn("[PASS] unittest", passed.stdout)

            (repo / "pyproject.toml").touch()
            isolated = [sys.executable, "-I", "-S", "scripts/check"]
            missing = run(isolated, repo)
            self.assertIn("[SKIP] pytest", missing.stdout)
            self.assertIn("[PARTIAL]", missing.stdout)
            self.assertNotEqual(run([*isolated, "--strict"], repo).returncode, 0)

    def test_runtime_python_detection_strict(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            repo = Path(tmp) / "py-proj"
            repo.mkdir()
            init_git(repo)
            self.assertEqual(run([sys.executable, str(INIT_PY), str(repo)], ROOT).returncode, 0)

            # Add pyproject.toml + failing pytest test after init
            (repo / "pyproject.toml").write_text("[project]\nname = 'py-proj'\n", encoding="utf-8")
            (repo / "tests").mkdir()
            (repo / "tests/test_fail.py").write_text("def test_boom():\n    assert 1 == 2\n", encoding="utf-8")
            res = run([str(repo / "scripts/check"), "--strict"], repo)
            self.assertNotEqual(res.returncode, 0)

    def test_go_detection(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            repo = Path(tmp) / "go-proj"
            repo.mkdir()
            init_git(repo)
            self.assertEqual(run([sys.executable, str(INIT_PY), str(repo)], ROOT).returncode, 0)
            agents = repo / "AGENTS.md"
            agents.write_text(agents.read_text().replace("TODO:", "Done:"), encoding="utf-8")
            (repo / "go.mod").write_text("module example.com/goproj\n\ngo 1.22\n", encoding="utf-8")
            (repo / "main.go").write_text("package main\n\nfunc Add(a, b int) int { return a + b }\n", encoding="utf-8")
            (repo / "main_test.go").write_text(
                "package main\n\nimport \"testing\"\n\nfunc TestAdd(t *testing.T) {\n"
                "\tif Add(1, 2) != 3 {\n\t\tt.Fatal(\"bad sum\")\n\t}\n}\n",
                encoding="utf-8",
            )
            if shutil.which("go"):
                passed = run(["./scripts/check", "--strict"], repo)
                self.assertEqual(passed.returncode, 0, passed.stdout + passed.stderr)
                self.assertIn("[PASS] go vet", passed.stdout)
                self.assertIn("[PASS] go test", passed.stdout)
                (repo / "main_test.go").write_text(
                    "package main\n\nimport \"testing\"\n\nfunc TestAdd(t *testing.T) { t.Fatal(\"boom\") }\n",
                    encoding="utf-8",
                )
                failed = run(["./scripts/check"], repo)
                self.assertNotEqual(failed.returncode, 0)
            else:
                partial = run(["./scripts/check"], repo)
                self.assertEqual(partial.returncode, 0, partial.stdout + partial.stderr)
                self.assertIn("[SKIP] go vet requires go", partial.stdout)
                self.assertIn("[SKIP] go test requires go", partial.stdout)
                self.assertIn("[PARTIAL]", partial.stdout)
                self.assertNotEqual(run(["./scripts/check", "--strict"], repo).returncode, 0)


if __name__ == "__main__":
    unittest.main()
