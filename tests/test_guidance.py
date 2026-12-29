"""End-to-end tests for init.py and templates/scripts/check."""

from __future__ import annotations

import os
import shutil
import stat
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
INIT_PY = ROOT / "init.py"


def check_cmd(repo: Path, *args: str) -> list[str]:
    return [sys.executable, str(repo / "scripts" / "check"), *args]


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
    def test_explicit_subcommands_required(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            repo = Path(tmp) / "no-accidental-init"
            repo.mkdir()
            init_git(repo)

            # Bare shiftw prints help and touches nothing
            bare = run([sys.executable, str(INIT_PY)], repo)
            self.assertEqual(bare.returncode, 0, bare.stderr)
            self.assertIn("init", bare.stdout)
            self.assertIn("update-gate", bare.stdout)
            self.assertIn("clean", bare.stdout)
            self.assertFalse((repo / "AGENTS.md").exists())
            self.assertFalse((repo / "scripts/check").exists())

            # Bare paths and removed legacy top-level flags are rejected and touch nothing
            for bad_args in ([str(repo)], ["--dry-run"], ["--bio"], ["--clean"], ["--update-gate"]):
                res = run([sys.executable, str(INIT_PY), *bad_args], repo)
                self.assertNotEqual(res.returncode, 0, f"Expected failure for {bad_args}")
                self.assertFalse((repo / "AGENTS.md").exists())

            # Explicit `shiftw init` initializes the current directory
            ok = run([sys.executable, str(INIT_PY), "init"], repo)
            self.assertEqual(ok.returncode, 0, ok.stdout + ok.stderr)
            self.assertTrue((repo / "AGENTS.md").exists())

            # `shiftw init update` initializes a directory literally named "update"
            literal_update = run([sys.executable, str(INIT_PY), "init", "update"], Path(tmp))
            self.assertEqual(literal_update.returncode, 0, literal_update.stdout + literal_update.stderr)
            self.assertTrue((Path(tmp) / "update" / "AGENTS.md").exists())

    def test_init_guidance_follows_successful_fast_check(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            repo = Path(tmp)
            init_git(repo)
            cmd = [sys.executable, str(INIT_PY), "init"]
            preview = run([*cmd, "--dry-run"], repo)
            self.assertEqual(preview.returncode, 0)
            self.assertNotIn("Next steps", preview.stdout)

            (repo / "AGENTS.md").write_text("[Missing](missing.md)\n", encoding="utf-8")
            failed = run(cmd, repo)
            self.assertNotEqual(failed.returncode, 0)
            self.assertIn("Broken link", failed.stderr)
            self.assertNotIn("Next steps", failed.stdout)

            success = run([*cmd, "--force"], repo)
            self.assertEqual(success.returncode, 0, success.stderr)
            self.assertIn("Next steps", success.stdout)
            self.assertIn("./scripts/check --strict", success.stdout)
            self.assertIn("Fix this and shift left.", success.stdout)

    def test_default_init_and_real_commit(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            repo = Path(tmp) / "demo-cli"
            repo.mkdir()
            init_git(repo)

            res = run([sys.executable, str(INIT_PY), "init", str(repo)], ROOT)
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

            self.assertEqual(run(check_cmd(repo), repo).returncode, 0)

            run(["git", "add", "."], repo)
            commit = run(["git", "commit", "-m", "chore: init"], repo)
            self.assertEqual(commit.returncode, 0, commit.stdout + commit.stderr)

    def test_bio_and_ci_flags(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            repo = Path(tmp) / "bio-tool"
            repo.mkdir()
            init_git(repo)

            res = run([sys.executable, str(INIT_PY), "init", str(repo), "--bio", "--ci"], ROOT)
            self.assertEqual(res.returncode, 0, res.stdout + res.stderr)
            self.assertTrue((repo / "docs/EXPERIMENTS.md").exists())
            self.assertTrue((repo / ".github/workflows/ci.yml").exists())
            self.assertIn("Scientific & Comp-Bio Invariants", (repo / "AGENTS.md").read_text(encoding="utf-8"))
            self.assertIn("BIO_MODE = True", (repo / "scripts/check").read_text(encoding="utf-8"))

    def test_dry_run_and_idempotency(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            repo = Path(tmp) / "existing-repo"
            repo.mkdir()

            dry = run([sys.executable, str(INIT_PY), "init", str(repo), "--dry-run"], ROOT)
            self.assertEqual(dry.returncode, 0)
            self.assertFalse((repo / "AGENTS.md").exists())

            (repo / "AGENTS.md").write_text("# Custom AGENTS\n", encoding="utf-8")
            res = run([sys.executable, str(INIT_PY), "init", str(repo)], ROOT)
            self.assertEqual(res.returncode, 0, res.stdout + res.stderr)
            self.assertEqual((repo / "AGENTS.md").read_text(encoding="utf-8"), "# Custom AGENTS\n")

            forced = run([sys.executable, str(INIT_PY), "init", str(repo), "--force"], ROOT)
            self.assertEqual(forced.returncode, 0)
            self.assertIn("existing-repo", (repo / "AGENTS.md").read_text(encoding="utf-8"))

    def test_doc_budgets_and_broken_links_block_commit(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            repo = Path(tmp) / "doc-gate"
            repo.mkdir()
            init_git(repo)
            self.assertEqual(run([sys.executable, str(INIT_PY), "init", str(repo)], ROOT).returncode, 0)

            # Exceed AGENTS.md line budget (>100 lines)
            (repo / "AGENTS.md").write_text("# AGENTS\n" + "line\n" * 105, encoding="utf-8")
            run(["git", "add", "AGENTS.md"], repo)
            commit = run(["git", "commit", "-m", "bloat"], repo)
            self.assertNotEqual(commit.returncode, 0)
            self.assertIn("AGENTS.md is 106 lines", commit.stderr)

            # Fix AGENTS.md, break a link in docs/DESIGN.md
            run([sys.executable, str(INIT_PY), "init", str(repo), "--force"], ROOT)
            (repo / "docs/DESIGN.md").write_text("# Design\nSee [missing](NO_SUCH_FILE.md).\n", encoding="utf-8")
            res = run(check_cmd(repo, "--fast"), repo)
            self.assertNotEqual(res.returncode, 0)
            self.assertIn("Broken link", res.stderr)

    def test_safety_and_bio_file_guards(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            repo = Path(tmp) / "bio-safety"
            repo.mkdir()
            init_git(repo)
            self.assertEqual(run([sys.executable, str(INIT_PY), "init", str(repo), "--bio"], ROOT).returncode, 0)

            # Block .env
            (repo / ".env").write_text("SECRET=123\n", encoding="utf-8")
            run(["git", "add", ".env"], repo)
            res = run(check_cmd(repo, "--fast"), repo)
            self.assertNotEqual(res.returncode, 0)
            self.assertIn("Blocked env/secret file", res.stderr)
            run(["git", "rm", "-f", "--cached", ".env"], repo)
            (repo / ".env").unlink()

            # Block private key
            (repo / "key.txt").write_text("-----BEGIN RSA PRIVATE KEY-----\nabc\n", encoding="utf-8")
            run(["git", "add", "key.txt"], repo)
            res = run(check_cmd(repo, "--fast"), repo)
            self.assertNotEqual(res.returncode, 0)
            self.assertIn("private key", res.stderr)
            run(["git", "rm", "-f", "--cached", "key.txt"], repo)
            (repo / "key.txt").unlink()

            # Block >5 MB file
            (repo / "big.bin").write_bytes(b"\x00" * (6 * 1024 * 1024))
            run(["git", "add", "big.bin"], repo)
            res = run(check_cmd(repo, "--fast"), repo)
            self.assertNotEqual(res.returncode, 0)
            self.assertIn("exceeds 5 MB", res.stderr)
            run(["git", "rm", "-f", "--cached", "big.bin"], repo)
            (repo / "big.bin").unlink()

            # Block raw bio data outside tests/fixtures/
            (repo / "data").mkdir()
            (repo / "data/sample.fastq.gz").write_bytes(b"fakegz")
            run(["git", "add", "data/sample.fastq.gz"], repo)
            res = run(check_cmd(repo, "--fast"), repo)
            self.assertNotEqual(res.returncode, 0)
            self.assertIn("Blocked raw bio/checkpoint file", res.stderr)
            run(["git", "rm", "-f", "--cached", "data/sample.fastq.gz"], repo)
            (repo / "data/sample.fastq.gz").unlink()

            # Allow tiny bio fixture inside tests/fixtures/
            (repo / "tests/fixtures").mkdir(parents=True)
            (repo / "tests/fixtures/tiny.fastq.gz").write_bytes(b"fakegz")
            run(["git", "add", "tests/fixtures/tiny.fastq.gz"], repo)
            res = run(check_cmd(repo, "--fast"), repo)
            self.assertEqual(res.returncode, 0, res.stdout + res.stderr)

    def test_existing_hooks_and_check_are_preserved(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            repo = Path(tmp)
            init_git(repo)
            run(["git", "config", "core.hooksPath", "custom-hooks"], repo)
            result = run([sys.executable, str(INIT_PY), "init"], repo)
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertEqual(run(["git", "config", "core.hooksPath"], repo).stdout.strip(), "custom-hooks")
            self.assertFalse((repo / ".githooks/pre-commit").exists())

        with tempfile.TemporaryDirectory() as tmp:
            repo = Path(tmp)
            init_git(repo)
            hook = repo / ".git/hooks/pre-commit"
            hook.write_text("#!/bin/sh\nexit 1\n")
            result = run([sys.executable, str(INIT_PY), "init"], repo)
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertEqual(run(["git", "config", "--get", "core.hooksPath"], repo).returncode, 1)

        with tempfile.TemporaryDirectory() as tmp:
            repo = Path(tmp)
            init_git(repo)
            (repo / "scripts").mkdir()
            (repo / "scripts/check").write_text("raise SystemExit(99)\n")
            result = run([sys.executable, str(INIT_PY), "init"], repo)
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertNotIn("--strict", result.stdout)
            self.assertIn("existing scripts/check", result.stdout)
            self.assertFalse((repo / ".githooks/pre-commit").exists())
            self.assertEqual(run(["git", "config", "--get", "core.hooksPath"], repo).returncode, 1)

    def test_nested_target_and_external_symlink(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            repo = Path(tmp)
            init_git(repo)
            child = repo / "child"
            result = run([sys.executable, str(INIT_PY), "init", str(child)], repo)
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertEqual(run(["git", "config", "--get", "core.hooksPath"], repo).returncode, 1)

            target = repo / "other"
            target.mkdir()
            (target / "scripts").symlink_to(repo, target_is_directory=True)
            result = run([sys.executable, str(INIT_PY), "init", str(target)], repo)
            self.assertNotEqual(result.returncode, 0)
            self.assertIn("symlink", result.stderr)
            self.assertFalse((repo / "check").exists())
            self.assertFalse((target / "AGENTS.md").exists())

    def test_partial_staging_and_unusual_filename(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            repo = Path(tmp)
            init_git(repo)
            self.assertEqual(run([sys.executable, str(INIT_PY), "init"], repo).returncode, 0)
            path = repo / ("key with spaces.txt" if os.name == "nt" else "key\nwith spaces.txt")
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
            full = run(check_cmd(repo), repo)
            self.assertNotEqual(full.returncode, 0)
            self.assertIn("private key", full.stderr)

    def test_partial_results_and_unittest_discovery(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            repo = Path(tmp)
            init_git(repo)
            self.assertEqual(run([sys.executable, str(INIT_PY), "init"], repo).returncode, 0)
            full = run(check_cmd(repo), repo)
            self.assertEqual(full.returncode, 0)
            self.assertIn("[PARTIAL]", full.stdout)
            self.assertIn("[SKIP]", full.stdout)
            self.assertNotIn("[PASS]", full.stdout)
            strict = run(check_cmd(repo, "--strict"), repo)
            self.assertNotEqual(strict.returncode, 0)
            self.assertIn("No project checks", strict.stdout)

            (repo / "tests").mkdir()
            case = repo / "tests/test_example.py"
            case.write_text("def test_example(): pass\n", encoding="utf-8")
            non_unittest = run(check_cmd(repo), repo)
            self.assertEqual(non_unittest.returncode, 0, non_unittest.stdout + non_unittest.stderr)
            self.assertIn("No project checks", non_unittest.stdout)
            case.write_text("import unittest\n", encoding="utf-8")
            empty = run(check_cmd(repo), repo)
            self.assertNotEqual(empty.returncode, 0)
            self.assertIn("No unittest cases", empty.stderr)
            case.write_text("import unittest\nclass Example(unittest.TestCase):\n    def test_ok(self): pass\n", encoding="utf-8")
            todo_fail = run(check_cmd(repo, "--strict"), repo)
            self.assertNotEqual(todo_fail.returncode, 0)
            self.assertIn("TODO placeholders", todo_fail.stderr)
            agents = repo / "AGENTS.md"
            agents.write_text(agents.read_text().replace("TODO:", "Done:"), encoding="utf-8")
            passed = run(check_cmd(repo, "--strict"), repo)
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
            self.assertEqual(run([sys.executable, str(INIT_PY), "init", str(repo)], ROOT).returncode, 0)

            # Add pyproject.toml + failing pytest test after init
            (repo / "pyproject.toml").write_text("[project]\nname = 'py-proj'\n", encoding="utf-8")
            (repo / "tests").mkdir()
            (repo / "tests/test_fail.py").write_text("def test_boom():\n    assert 1 == 2\n", encoding="utf-8")
            res = run(check_cmd(repo, "--strict"), repo)
            self.assertNotEqual(res.returncode, 0)

    def test_go_detection(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            repo = Path(tmp) / "go-proj"
            repo.mkdir()
            init_git(repo)
            self.assertEqual(run([sys.executable, str(INIT_PY), "init", str(repo)], ROOT).returncode, 0)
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
                passed = run(check_cmd(repo, "--strict"), repo)
                self.assertEqual(passed.returncode, 0, passed.stdout + passed.stderr)
                self.assertIn("[PASS] go vet", passed.stdout)
                self.assertIn("[PASS] go test", passed.stdout)
                (repo / "main_test.go").write_text(
                    "package main\n\nimport \"testing\"\n\nfunc TestAdd(t *testing.T) { t.Fatal(\"boom\") }\n",
                    encoding="utf-8",
                )
                failed = run(check_cmd(repo), repo)
                self.assertNotEqual(failed.returncode, 0)
            else:
                partial = run(check_cmd(repo), repo)
                self.assertEqual(partial.returncode, 0, partial.stdout + partial.stderr)
                self.assertIn("[SKIP] go vet requires go", partial.stdout)
                self.assertIn("[SKIP] go test requires go", partial.stdout)
                self.assertIn("[PARTIAL]", partial.stdout)
                self.assertNotEqual(run(check_cmd(repo, "--strict"), repo).returncode, 0)

    def test_update_gate_preserves_docs_and_config(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            repo = Path(tmp) / "upgrade-repo"
            repo.mkdir()
            init_git(repo)
            self.assertEqual(run([sys.executable, str(INIT_PY), "init", str(repo)], ROOT).returncode, 0)

            (repo / "AGENTS.md").write_text("# Custom AGENTS\n", encoding="utf-8")
            (repo / "docs/DESIGN.md").write_text("# Custom Design\n", encoding="utf-8")

            # Simulate an older scripts/check lacking IGNORE_SAFETY_PATHS and carrying a custom check
            old_gate = (
                "#!/usr/bin/env python3\n"
                "# --- Project Configuration ---\n"
                "BIO_MODE = True\n"
                "MAX_FILE_MB = 5\n"
                "DOC_BUDGETS = {'AGENTS.md': 100}\n"
                "CUSTOM_CHECKS = [[sys.executable, '-c', 'print(\"custom-ok\")']]\n"
                "# -----------------------------\n"
                "# OLD_SENTINEL\n"
            )
            (repo / "scripts/check").write_text(old_gate, encoding="utf-8")

            dry = run([sys.executable, str(INIT_PY), "update-gate", str(repo), "--dry-run"], ROOT)
            self.assertEqual(dry.returncode, 0, dry.stderr)
            self.assertIn("update scripts/check", dry.stdout)
            self.assertIn("OLD_SENTINEL", (repo / "scripts/check").read_text(encoding="utf-8"))

            upgraded = run([sys.executable, str(INIT_PY), "update-gate", str(repo)], ROOT)
            self.assertEqual(upgraded.returncode, 0, upgraded.stdout + upgraded.stderr)
            self.assertEqual((repo / "AGENTS.md").read_text(encoding="utf-8"), "# Custom AGENTS\n")
            self.assertEqual((repo / "docs/DESIGN.md").read_text(encoding="utf-8"), "# Custom Design\n")
            new_gate = (repo / "scripts/check").read_text(encoding="utf-8")
            self.assertNotIn("OLD_SENTINEL", new_gate)
            self.assertIn("BIO_MODE = True", new_gate)
            self.assertIn("custom-ok", new_gate)

            full = run(check_cmd(repo), repo)
            self.assertEqual(full.returncode, 0, full.stdout + full.stderr)
            self.assertIn("custom-ok", full.stdout)

            # Refuse when configuration markers are missing unless --force is passed
            (repo / "scripts/check").write_text("#!/usr/bin/env python3\nprint('custom')\n", encoding="utf-8")
            refused = run([sys.executable, str(INIT_PY), "update-gate", str(repo)], ROOT)
            self.assertNotEqual(refused.returncode, 0)
            self.assertIn("no ShiftWard configuration block", refused.stderr)

            forced = run([sys.executable, str(INIT_PY), "update-gate", str(repo), "--force"], ROOT)
            self.assertEqual(forced.returncode, 0, forced.stdout + forced.stderr)
            self.assertEqual((repo / "AGENTS.md").read_text(encoding="utf-8"), "# Custom AGENTS\n")
            self.assertIn("# --- Project Configuration ---", (repo / "scripts/check").read_text(encoding="utf-8"))

    def test_nested_unittest_cannot_disappear(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            repo = Path(tmp)
            init_git(repo)
            run([sys.executable, str(INIT_PY), "init"], repo)
            (repo / "AGENTS.md").write_text("# Demo")
            nested = repo / "tests/api"
            nested.mkdir(parents=True)
            case = "import unittest\nclass Case(unittest.TestCase):\n    def test_it(self): "
            (repo / "tests/test_ok.py").write_text(case + "pass")
            (nested / "test_bad.py").write_text(case + "self.fail('bad route')")
            result = run(check_cmd(repo, "--strict"), repo)
            self.assertNotEqual(result.returncode, 0)
            self.assertIn("__init__.py", result.stderr)
            (nested / "__init__.py").touch()
            failed = run(check_cmd(repo, "--strict"), repo)
            self.assertIn("bad route", failed.stderr)
            (nested / "test_bad.py").write_text(case + "pass")
            self.assertEqual(run(check_cmd(repo, "--strict"), repo).returncode, 0)

    def test_configured_ruff_missing(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            repo = Path(tmp)
            init_git(repo)
            run([sys.executable, str(INIT_PY), "init"], repo)
            (repo / "AGENTS.md").write_text("# Demo")
            gate = repo / "scripts/check"
            config = gate.read_text(encoding="utf-8")
            config = config.replace("CHECK_ENV: dict[str, str] = {}", "CHECK_ENV = {'PATH': ''}")
            config = config.replace("CUSTOM_CHECKS: list[list[str]] = []", "CUSTOM_CHECKS = [[sys.executable, '-V']]")
            gate.write_text(config, encoding="utf-8")
            self.assertEqual(run(check_cmd(repo, "--strict"), repo).returncode, 0)
            (repo / "pyproject.toml").write_text("[tool.ruff.lint]\n")
            full = run(check_cmd(repo), repo)
            self.assertIn("[SKIP] ruff unavailable", full.stdout)
            self.assertIn("[PARTIAL]", full.stdout)
            strict = run(check_cmd(repo, "--strict"), repo)
            self.assertIn("ruff unavailable", strict.stdout)
            self.assertNotEqual(strict.returncode, 0)

    def test_upgrade_keeps_custom_hook(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            repo = Path(tmp)
            init_git(repo)
            hook = repo / ".githooks/pre-commit"
            hook.parent.mkdir()
            custom = b"#!/bin/sh\n./scripts/check --fast\necho local\n"
            hook.write_bytes(custom)
            run([sys.executable, str(INIT_PY), "init"], repo)
            result = run([sys.executable, str(INIT_PY), "update-gate"], repo)
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertEqual(hook.read_bytes(), custom)

    def test_ci_requires_shiftward_gate(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            repo = Path(tmp)
            init_git(repo)
            gate = repo / "scripts/check"
            gate.parent.mkdir()
            gate.write_text("#!/bin/sh\nexit 0\n")
            ci = repo / ".github/workflows/ci.yml"
            cmd = [sys.executable, str(INIT_PY), "init"]
            result = run([*cmd, "--ci"], repo)
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertFalse(ci.exists())
            self.assertIn("custom scripts/check", result.stdout)
            gate.unlink()
            run(cmd, repo)
            run([*cmd, "--ci"], repo)
            self.assertIn("./scripts/check --strict", ci.read_text())

    def test_version_output_and_non_git_fallback(self) -> None:
        res = run([sys.executable, str(INIT_PY), "--version"], ROOT)
        self.assertEqual(res.returncode, 0, res.stderr)
        self.assertTrue(res.stdout.strip().startswith("ShiftWard 0.3.0"))

        with tempfile.TemporaryDirectory() as tmp:
            standalone = Path(tmp) / "init.py"
            shutil.copy(INIT_PY, standalone)
            res_nogit = run([sys.executable, str(standalone), "--version"], Path(tmp))
            self.assertEqual(res_nogit.returncode, 0, res_nogit.stderr)
            self.assertEqual(res_nogit.stdout.strip(), "ShiftWard 0.3.0")

    def test_node_package_managers_and_invalid_json(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            repo = Path(tmp) / "node-proj"
            repo.mkdir()
            init_git(repo)
            self.assertEqual(run([sys.executable, str(INIT_PY), "init", str(repo)], ROOT).returncode, 0)

            (repo / "package.json").write_text("{invalid json", encoding="utf-8")
            bad = run(check_cmd(repo), repo)
            self.assertNotEqual(bad.returncode, 0)
            self.assertIn("Invalid JSON in package.json", bad.stderr)
            self.assertNotIn("Traceback", bad.stderr)

            (repo / "package.json").write_text('{"scripts": {"test": "echo ok"}}', encoding="utf-8")
            for lockfile, expected_pm in (("yarn.lock", "yarn"), ("bun.lock", "bun"), ("pnpm-lock.yaml", "pnpm")):
                for lf in ("yarn.lock", "bun.lock", "pnpm-lock.yaml"):
                    p = repo / lf
                    if p.exists():
                        p.unlink()
                (repo / lockfile).write_text("", encoding="utf-8")
                res = run(check_cmd(repo), repo)
                combined = res.stdout + res.stderr
                self.assertIn(f"{expected_pm} test", combined)

    def test_ignore_safety_paths_and_venv_detection(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            repo = Path(tmp) / "safety-venv"
            repo.mkdir()
            init_git(repo)
            self.assertEqual(run([sys.executable, str(INIT_PY), "init", str(repo)], ROOT).returncode, 0)

            fixture = repo / "tests" / "fixtures" / "fake.pem"
            fixture.parent.mkdir(parents=True)
            fixture.write_text("-----BEGIN RSA PRIVATE KEY-----\nfake\n", encoding="utf-8")
            run(["git", "add", "tests/fixtures/fake.pem"], repo)
            blocked = run(check_cmd(repo, "--fast"), repo)
            self.assertNotEqual(blocked.returncode, 0)
            self.assertIn("private key", blocked.stderr)

            gate = repo / "scripts" / "check"
            gate.write_text(
                gate.read_text(encoding="utf-8").replace(
                    "IGNORE_SAFETY_PATHS: list[str] = []",
                    'IGNORE_SAFETY_PATHS: list[str] = ["tests/fixtures/*.pem"]',
                ),
                encoding="utf-8",
            )
            allowed = run(check_cmd(repo, "--fast"), repo)
            self.assertEqual(allowed.returncode, 0, allowed.stdout + allowed.stderr)

            # Verify .venv pytest auto-detection
            (repo / "pyproject.toml").write_text("[project]\nname = 'venv-demo'\n", encoding="utf-8")
            venv_dir = repo / ".venv" / ("Scripts" if os.name == "nt" else "bin")
            venv_dir.mkdir(parents=True)
            if os.name == "nt":
                fake_pytest = venv_dir / "pytest.cmd"
                fake_pytest.write_text("@echo off\r\necho venv-pytest-ran\r\n", encoding="utf-8")
            else:
                fake_pytest = venv_dir / "pytest"
                fake_pytest.write_text("#!/bin/sh\necho venv-pytest-ran\n", encoding="utf-8")
                fake_pytest.chmod(fake_pytest.stat().st_mode | stat.S_IXUSR | stat.S_IXGRP | stat.S_IXOTH)
            res = run(check_cmd(repo), repo)
            self.assertEqual(res.returncode, 0, res.stdout + res.stderr)
            self.assertIn("venv-pytest-ran", res.stdout)
            self.assertIn("[PASS] pytest", res.stdout)

    def test_node_typecheck_script_detection(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            repo = Path(tmp) / "ts-proj"
            repo.mkdir()
            init_git(repo)
            self.assertEqual(run([sys.executable, str(INIT_PY), "init", str(repo)], ROOT).returncode, 0)

            (repo / "package.json").write_text(
                '{"scripts": {"lint": "echo lint-ok", "typecheck": "echo ts-ok", "test": "echo test-ok"}}',
                encoding="utf-8",
            )
            res = run(check_cmd(repo), repo)
            combined = res.stdout + res.stderr
            self.assertIn("npm lint", combined)
            self.assertIn("npm typecheck", combined)
            self.assertIn("npm test", combined)
            self.assertLess(combined.index("npm lint"), combined.index("npm typecheck"))
            self.assertLess(combined.index("npm typecheck"), combined.index("npm test"))

    def test_python_opt_in_typecheck_detection(self) -> None:
        def make_fake_tool(venv_dir: Path, name: str, marker: str) -> None:
            if os.name == "nt":
                tool = venv_dir / f"{name}.cmd"
                tool.write_text(f"@echo off\r\necho {marker} %*\r\n", encoding="utf-8")
            else:
                tool = venv_dir / name
                tool.write_text(f"#!/bin/sh\necho {marker} \"$@\"\n", encoding="utf-8")
                tool.chmod(tool.stat().st_mode | stat.S_IXUSR | stat.S_IXGRP | stat.S_IXOTH)

        with tempfile.TemporaryDirectory() as tmp:
            repo = Path(tmp) / "typed-py"
            repo.mkdir()
            init_git(repo)
            self.assertEqual(run([sys.executable, str(INIT_PY), "init", str(repo)], ROOT).returncode, 0)
            agents = repo / "AGENTS.md"
            agents.write_text(agents.read_text(encoding="utf-8").replace("TODO:", "Done:"), encoding="utf-8")

            (repo / "tests").mkdir()
            venv_dir = repo / ".venv" / ("Scripts" if os.name == "nt" else "bin")
            venv_dir.mkdir(parents=True)
            make_fake_tool(venv_dir, "mypy", "venv-mypy-ran")
            make_fake_tool(venv_dir, "ty", "venv-ty-ran")
            make_fake_tool(venv_dir, "pytest", "venv-pytest-ran")

            # Unconfigured pyproject.toml must NOT invoke mypy or ty even if present in .venv
            (repo / "pyproject.toml").write_text("[project]\nname = 'typed-py'\n", encoding="utf-8")
            base = run(check_cmd(repo), repo)
            self.assertEqual(base.returncode, 0, base.stdout + base.stderr)
            self.assertNotIn("venv-mypy-ran", base.stdout)
            self.assertNotIn("venv-ty-ran", base.stdout)
            self.assertIn("[PASS] pytest", base.stdout)

            # Configuring [tool.mypy] and ty.toml runs both before pytest
            (repo / "pyproject.toml").write_text(
                "[project]\nname = 'typed-py'\n\n[tool.mypy]\nstrict = true\n",
                encoding="utf-8",
            )
            (repo / "ty.toml").write_text("[environment]\n", encoding="utf-8")
            configured = run(check_cmd(repo, "--strict"), repo)
            self.assertEqual(configured.returncode, 0, configured.stdout + configured.stderr)
            self.assertIn("venv-mypy-ran .", configured.stdout)
            self.assertIn("venv-ty-ran check", configured.stdout)
            self.assertLess(configured.stdout.index("[PASS] mypy"), configured.stdout.index("[PASS] pytest"))
            self.assertLess(configured.stdout.index("[PASS] ty"), configured.stdout.index("[PASS] pytest"))

            # Configured pyright without binary emits [SKIP] and fails in --strict
            (repo / "pyrightconfig.json").write_text("{}\n", encoding="utf-8")
            env = os.environ.copy()
            git_path = shutil.which("git")
            env["PATH"] = str(Path(git_path).parent) if git_path else ""
            partial = subprocess.run(check_cmd(repo), cwd=str(repo), capture_output=True, text=True, env=env)
            self.assertEqual(partial.returncode, 0, partial.stdout + partial.stderr)
            self.assertIn("[SKIP] pyright unavailable", partial.stdout)
            self.assertIn("[PARTIAL]", partial.stdout)
            strict_miss = subprocess.run(
                check_cmd(repo, "--strict"), cwd=str(repo), capture_output=True, text=True, env=env
            )
            self.assertNotEqual(strict_miss.returncode, 0)
            self.assertIn("[SKIP] pyright unavailable", strict_miss.stdout)

    def test_clean_removes_unmodified_and_preserves_user_files(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            repo = Path(tmp) / "accidental-repo"
            repo.mkdir()
            init_git(repo)
            (repo / "docs").mkdir()
            user_doc = repo / "docs" / "NOTES.md"
            user_doc.write_text("# My own notes\n", encoding="utf-8")

            # Accidentally initialize with --bio --ci
            res = run([sys.executable, str(INIT_PY), "init", str(repo), "--bio", "--ci"], ROOT)
            self.assertEqual(res.returncode, 0, res.stdout + res.stderr)
            self.assertEqual(run(["git", "config", "--local", "--get", "core.hooksPath"], repo).stdout.strip(), ".githooks")

            # Dry run previews removals without deleting anything
            dry = run([sys.executable, str(INIT_PY), "clean", str(repo), "--dry-run"], ROOT)
            self.assertEqual(dry.returncode, 0, dry.stdout + dry.stderr)
            self.assertIn("remove AGENTS.md", dry.stdout)
            self.assertIn("unhook git config --local --unset core.hooksPath", dry.stdout)
            self.assertTrue((repo / "AGENTS.md").exists())

            # Edit AGENTS.md (keeping ShiftWard signature) to verify clean keeps modified files by default
            (repo / "AGENTS.md").write_text(
                (repo / "AGENTS.md").read_text(encoding="utf-8") + "\n- Custom note\n",
                encoding="utf-8",
            )

            cleaned = run([sys.executable, str(INIT_PY), "clean", str(repo)], ROOT)
            self.assertEqual(cleaned.returncode, 0, cleaned.stdout + cleaned.stderr)
            self.assertIn("keep   AGENTS.md (modified ShiftWard file; pass 'shiftw clean --force' to review and remove)", cleaned.stdout)
            self.assertTrue((repo / "AGENTS.md").exists())
            self.assertTrue(user_doc.exists())
            self.assertFalse((repo / "docs" / "DESIGN.md").exists())
            self.assertFalse((repo / "docs" / "EXPERIMENTS.md").exists())
            self.assertFalse((repo / "scripts").exists())
            self.assertFalse((repo / ".githooks").exists())
            self.assertFalse((repo / ".github").exists())
            self.assertEqual(run(["git", "config", "--local", "--get", "core.hooksPath"], repo).returncode, 1)

            # clean --force prompts per file and removes AGENTS.md when confirmed with y
            forced = subprocess.run(
                [sys.executable, str(INIT_PY), "clean", str(repo), "--force"],
                cwd=str(ROOT),
                input="y\n",
                capture_output=True,
                text=True,
            )
            self.assertEqual(forced.returncode, 0, forced.stdout + forced.stderr)
            self.assertIn("Remove AGENTS.md [modified ShiftWard file]? [y/N]:", forced.stdout)
            self.assertFalse((repo / "AGENTS.md").exists())
            self.assertTrue(user_doc.exists())

    def test_clean_force_prompts_per_file_and_protects_user_ci(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            repo = Path(tmp) / "existing-ci-repo"
            repo.mkdir()
            init_git(repo)
            ci_file = repo / ".github" / "workflows" / "ci.yml"
            ci_file.parent.mkdir(parents=True)
            ci_file.write_text("name: User Custom CI\non: [push]\n", encoding="utf-8")

            # Accidentally run shiftw in a repo with its own CI workflow
            self.assertEqual(run([sys.executable, str(INIT_PY), "init", str(repo)], ROOT).returncode, 0)
            # Slightly edit ShiftWard's AGENTS.md so it becomes a modified ShiftWard file
            agents = repo / "AGENTS.md"
            agents.write_text(agents.read_text(encoding="utf-8") + "\n- Extra note\n", encoding="utf-8")

            # Non-force clean skips foreign ci.yml and keeps modified AGENTS.md
            non_force = run([sys.executable, str(INIT_PY), "clean", str(repo)], ROOT)
            self.assertEqual(non_force.returncode, 0, non_force.stdout + non_force.stderr)
            self.assertIn("not ShiftWard-managed", non_force.stdout)
            self.assertTrue(ci_file.exists())
            self.assertTrue(agents.exists())
            self.assertFalse((repo / "scripts" / "check").exists())

            # clean --force with empty stdin (EOF) defaults to N and deletes nothing
            eof_res = subprocess.run(
                [sys.executable, str(INIT_PY), "clean", str(repo), "--force"],
                cwd=str(ROOT),
                input="",
                capture_output=True,
                text=True,
            )
            self.assertEqual(eof_res.returncode, 0, eof_res.stdout + eof_res.stderr)
            self.assertTrue(ci_file.exists())
            self.assertTrue(agents.exists())
            self.assertIn("WARNING: not ShiftWard-managed", eof_res.stdout)

            # clean --force with y for AGENTS.md and n for user's ci.yml
            interactive = subprocess.run(
                [sys.executable, str(INIT_PY), "clean", str(repo), "--force"],
                cwd=str(ROOT),
                input="y\nn\n",
                capture_output=True,
                text=True,
            )
            self.assertEqual(interactive.returncode, 0, interactive.stdout + interactive.stderr)
            self.assertFalse(agents.exists())
            self.assertTrue(ci_file.exists())
            self.assertEqual(ci_file.read_text(encoding="utf-8"), "name: User Custom CI\non: [push]\n")

    def test_unittest_heuristic_in_mixed_repo(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            repo = Path(tmp) / "mixed-go-repo"
            repo.mkdir()
            init_git(repo)
            self.assertEqual(run([sys.executable, str(INIT_PY), "init", str(repo)], ROOT).returncode, 0)
            (repo / "go.mod").write_text("module example.com/mixed\n\ngo 1.22\n", encoding="utf-8")
            pty_test = repo / "tests" / "pty" / "test_pty_matrix.py"
            pty_test.parent.mkdir(parents=True)
            pty_test.write_text("raise RuntimeError('not a unittest module')\n", encoding="utf-8")

            res = run(check_cmd(repo), repo)
            self.assertNotIn("unittest", res.stdout + res.stderr)

            # Adding an explicit unittest file still triggers unittest discovery
            unit_test = repo / "tests" / "test_unit.py"
            unit_test.write_text(
                "import unittest\nclass Ok(unittest.TestCase):\n    def test_ok(self): pass\n",
                encoding="utf-8",
            )
            res2 = run(check_cmd(repo), repo)
            self.assertIn("[PASS] unittest", res2.stdout)

    def test_auto_checks_and_check_env(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            repo = Path(tmp) / "env-repo"
            repo.mkdir()
            init_git(repo)
            self.assertEqual(run([sys.executable, str(INIT_PY), "init", str(repo)], ROOT).returncode, 0)

            # Create a mock bin directory outside PATH containing a fake ruff tool
            mock_bin = repo / "mockbin"
            mock_bin.mkdir()
            marker = repo / "ruff_ran.txt"
            if os.name == "nt":
                ruff_bin = mock_bin / "ruff.cmd"
                ruff_bin.write_text(
                    f"@echo off\r\necho %SHIFTWARD_TEST_FLAG% > \"{marker}\"\r\nexit /b 0\r\n",
                    encoding="utf-8",
                )
            else:
                ruff_bin = mock_bin / "ruff"
                ruff_bin.write_text(
                    f"#!/bin/sh\nprintf '%s' \"$SHIFTWARD_TEST_FLAG\" > \"{marker}\"\nexit 0\n",
                    encoding="utf-8",
                )
                ruff_bin.chmod(0o755)

            # Stage a Python file so --fast considers ruff
            (repo / "sample.py").write_text("x = 1\n", encoding="utf-8")
            self.assertEqual(run(["git", "add", "sample.py"], repo).returncode, 0)

            # Also add a failing unittest to verify AUTO_CHECKS = False suppresses it
            (repo / "tests").mkdir()
            (repo / "tests" / "test_fail.py").write_text(
                "import unittest\nclass Bad(unittest.TestCase):\n    def test_bad(self): self.fail('boom')\n",
                encoding="utf-8",
            )

            check_file = repo / "scripts" / "check"
            orig = check_file.read_text(encoding="utf-8")
            path_expr = f"{str(mock_bin)!r} + os.pathsep + os.environ.get('PATH', '')"

            # 1) CHECK_ENV propagates env vars and PATH to both --fast and full mode
            cfg_env = orig.replace(
                "CHECK_ENV: dict[str, str] = {}",
                f"CHECK_ENV = {{'SHIFTWARD_TEST_FLAG': 'ok', 'PATH': {path_expr}}}",
            ).replace(
                "CUSTOM_CHECKS: list[list[str]] = []",
                "CUSTOM_CHECKS = [[sys.executable, '-c', \"import os, sys; sys.exit(0 if os.environ.get('SHIFTWARD_TEST_FLAG') == 'ok' else 1)\"]]",
            )
            check_file.write_text(cfg_env, encoding="utf-8")

            fast_res = run(check_cmd(repo, "--fast"), repo)
            self.assertEqual(fast_res.returncode, 0, fast_res.stdout + fast_res.stderr)
            self.assertIn("[PASS] ruff (working tree)", fast_res.stdout)
            self.assertTrue(marker.exists())
            self.assertEqual(marker.read_text(encoding="utf-8").strip(), "ok")

            # 2) AUTO_CHECKS = False suppresses built-in auto-detection in both --fast and full mode
            marker.unlink()
            cfg_no_auto = cfg_env.replace("AUTO_CHECKS = True", "AUTO_CHECKS = False")
            check_file.write_text(cfg_no_auto, encoding="utf-8")

            fast_no_auto = run(check_cmd(repo, "--fast"), repo)
            self.assertEqual(fast_no_auto.returncode, 0, fast_no_auto.stdout + fast_no_auto.stderr)
            self.assertNotIn("ruff", fast_no_auto.stdout)
            self.assertFalse(marker.exists())

            full_no_auto = run(check_cmd(repo), repo)
            self.assertEqual(full_no_auto.returncode, 0, full_no_auto.stdout + full_no_auto.stderr)
            self.assertNotIn("unittest", full_no_auto.stdout + full_no_auto.stderr)
            self.assertIn(f"[PASS] {sys.executable}", full_no_auto.stdout)


if __name__ == "__main__":
    unittest.main()
