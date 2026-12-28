#!/usr/bin/env python3
"""One-command project initializer for DevRail."""

from __future__ import annotations

import argparse
import datetime as dt
import shutil
import stat
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
TEMPLATES = ROOT / "templates"

BIO_DOC_LINE = "- `docs/EXPERIMENTS.md` — Reproducible benchmark & algorithm evaluation ledger.\n"

BIO_INVARIANTS = """
## Scientific & Comp-Bio Invariants

- **Conventions**: State 0-based `[start, end)` vs. 1-based `[start, end]` coordinates, strand, reference build, and `0` vs. `NA`/`NaN` semantics explicitly in `docs/DESIGN.md` and tests.
- **Math & Calibration**: Confirm changes to formulas, normalization, statistical tests or biological conventions; never present uncalibrated ranking scores as probabilities.
- **Controls & Anti-Leakage**: Verify invariants, synthetic ground truth, edge cases, and null controls; fit preprocessing inside CV folds and split by biological unit (donor/sample/batch).
- **Reproducibility & Scale**: Require explicit RNG seeds, stream/chunk compressed bio I/O (`.gz`/`.zstd`), and avoid densifying large sparse matrices.
- **Experiments**: Compare against a baseline and log reproducible evidence in `docs/EXPERIMENTS.md`. Label exploratory findings.
"""


def render(text: str, mapping: dict[str, str]) -> str:
    for key, val in mapping.items():
        text = text.replace(key, val)
    return text


def hook_action(target: Path) -> str:
    """Keep existing hook setups intact, including those inherited from a parent repo."""
    res = subprocess.run(
        ["git", "-C", str(target), "rev-parse", "--show-toplevel"],
        capture_output=True, text=True,
    )
    if res.returncode:
        return "write"
    if Path(res.stdout.rstrip("\n")).resolve() != target:
        return "skip"
    git = ["git", "-C", str(target)]
    if subprocess.run([*git, "config", "--get", "core.hooksPath"], capture_output=True).returncode != 1:
        return "skip"
    hooks = subprocess.check_output([*git, "rev-parse", "--git-path", "hooks"], text=True)
    for folder in (target / hooks.rstrip("\n"), target / ".githooks"):
        if folder.is_symlink() or (folder.exists() and not folder.is_dir()):
            return "skip"
        if folder.exists() and any(not p.name.endswith(".sample") for p in folder.iterdir()):
            return "skip"
    return "enable"


def git(*args: str) -> str:
    return subprocess.check_output(["git", "-C", str(ROOT), *args], text=True).strip()


def manage(action: str) -> None:
    link = Path.home() / ".local/bin/devr"
    install = Path.home() / ".local/share/dev-rail"
    if (install.is_symlink() or ROOT != install.resolve() or not link.is_symlink()
            or link.readlink() != install / "init.py" or not (ROOT / ".git").is_dir()
            or git("config", "--get", "remote.origin.url") != "https://github.com/smtian/dev-rail.git"):
        sys.exit("Only the senmao.org installation can be managed here.")
    if git("branch", "--show-current") != "main" or git("status", "--porcelain", "--ignored"):
        sys.exit("Expected a clean main checkout. Preserve your changes first.")
    if action == "update":
        git("fetch", "origin", "main")
        git("merge-base", "--is-ancestor", "HEAD", "FETCH_HEAD")
        git("merge", "--ff-only", "FETCH_HEAD")
        print("DevRail " + git("rev-parse", "--short", "HEAD"))
        return
    if git("for-each-ref", "--format=%(refname)", "refs/heads", "refs/stash") != "refs/heads/main":
        sys.exit("Refusing to remove local branches or stashes.")
    git("merge-base", "--is-ancestor", "HEAD", "origin/main")
    link.unlink()
    shutil.rmtree(ROOT)
    print("DevRail removed. Project files and hooks are unchanged.")


def main(argv: list[str] | None = None) -> int:
    argv = sys.argv[1:] if argv is None else argv
    if argv and argv[0] in ("update", "uninstall"):
        command = argparse.ArgumentParser(prog=f"devr {argv[0]}", allow_abbrev=False)
        if argv[0] == "uninstall":
            command.add_argument("--purge", action="store_true", help="No separate user config to remove")
        command.parse_args(argv[1:])
        try:
            manage(argv[0])
        except (OSError, subprocess.CalledProcessError) as error:
            sys.exit(f"DevRail {argv[0]} failed: {error}")
        return 0
    if argv == ["--version"]:
        print("DevRail " + git("rev-parse", "--short", "HEAD"))
        return 0
    parser = argparse.ArgumentParser(
        epilog="Manage: devr --version | devr update | devr uninstall [--purge]",
        prog="devr",
        description="Initialize minimal, Shift-Left agent guidance in a repository.",
    )
    parser.add_argument("target", nargs="?", default=".", help="Target directory (default: .)")
    parser.add_argument("--bio", action="store_true", help="Enable computational biology invariants and guards")
    parser.add_argument("--ci", action="store_true", help="Add .github/workflows/ci.yml running ./scripts/check --strict")
    parser.add_argument("--dry-run", action="store_true", help="Preview actions without modifying files")
    parser.add_argument("--force", action="store_true", help="Overwrite existing files")
    args = parser.parse_args(argv)

    target = Path(args.target).resolve()
    project_name = target.name
    today = dt.date.today().isoformat()

    mapping = {
        "{{PROJECT_NAME}}": project_name,
        "{{DATE}}": today,
        "{{BIO_DOCS}}": BIO_DOC_LINE if args.bio else "",
        "{{BIO_INVARIANTS}}": BIO_INVARIANTS if args.bio else "",
        "{{BIO_MODE}}": "True" if args.bio else "False",
    }

    files: list[tuple[Path, Path, bool]] = [
        (TEMPLATES / "AGENTS.md", target / "AGENTS.md", False),
        (TEMPLATES / "docs" / "DESIGN.md", target / "docs" / "DESIGN.md", False),
        (TEMPLATES / "docs" / "STATUS.md", target / "docs" / "STATUS.md", False),
        (TEMPLATES / "docs" / "LESSONS.md", target / "docs" / "LESSONS.md", False),
        (TEMPLATES / "scripts" / "check", target / "scripts" / "check", True),
        (TEMPLATES / "githooks" / "pre-commit", target / ".githooks" / "pre-commit", True),
    ]
    if args.bio:
        files.append((TEMPLATES / "docs" / "EXPERIMENTS.md", target / "docs" / "EXPERIMENTS.md", False))
    if args.ci:
        files.append((TEMPLATES / "github" / "ci.yml", target / ".github" / "workflows" / "ci.yml", False))

    if not args.dry_run:
        target.mkdir(parents=True, exist_ok=True)

    check_bin = target / "scripts" / "check"
    write_check = args.force or not (check_bin.exists() or check_bin.is_symlink())
    hook = hook_action(target) if write_check else "skip"
    for _, dst, _ in files:
        if not args.force and (dst.exists() or dst.is_symlink()):
            continue
        if dst.is_symlink() or not dst.resolve().is_relative_to(target):
            parser.error(f"Refusing to write through a symlink: {dst}")
    for src, dst, executable in files:
        rel = dst.relative_to(target)
        if rel == Path(".githooks/pre-commit") and hook == "skip" and not args.force:
            print(f"skip   {rel} (existing check, hooks or parent repo)")
            continue
        exists = dst.exists() or dst.is_symlink()
        if exists and not args.force:
            print(f"skip   {rel} (exists)")
            continue
        action = "write " if not exists else "update"
        print(f"{action} {rel}")
        if args.dry_run:
            continue
        dst.parent.mkdir(parents=True, exist_ok=True)
        content = render(src.read_text(encoding="utf-8"), mapping)
        dst.write_text(content, encoding="utf-8")
        if executable:
            mode = dst.stat().st_mode
            dst.chmod(mode | stat.S_IXUSR | stat.S_IXGRP | stat.S_IXOTH)

    if hook == "enable":
        print("hook   git config core.hooksPath .githooks")
    else:
        print("note   hook configuration unchanged; review before enabling manually")
    if args.dry_run:
        print("dry-run complete (no files written)")
        return 0

    if hook == "enable":
        subprocess.run(
            ["git", "-C", str(target), "config", "core.hooksPath", ".githooks"],
            check=True,
        )

    if write_check:
        res = subprocess.run([sys.executable, str(check_bin), "--fast"], cwd=str(target), check=False)
        return res.returncode
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
