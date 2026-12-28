#!/usr/bin/env python3
"""One-command project initializer for DevRail."""

from __future__ import annotations

import argparse
import datetime as dt
import os
import shutil
import stat
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
TEMPLATES = ROOT / "templates"
VERSION = "0.1.0"
MANAGED_MARKERS = ("# devrail-managed", ":: devrail-managed")
CONFIG_START = "# --- Project Configuration ---"
CONFIG_END = "# -----------------------------"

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


def is_within(path: Path, root: Path) -> bool:
    try:
        path.relative_to(root)
        return True
    except ValueError:
        return False


def hook_action(target: Path) -> str:
    """Keep existing hook setups intact, including those inherited from a parent repo."""
    try:
        res = subprocess.run(
            ["git", "-C", str(target), "rev-parse", "--show-toplevel"],
            capture_output=True, text=True,
        )
    except FileNotFoundError:
        return "write"
    if res.returncode:
        return "write"
    if Path(res.stdout.rstrip("\n")).resolve() != target:
        return "skip"
    git_cmd = ["git", "-C", str(target)]
    if subprocess.run([*git_cmd, "config", "--get", "core.hooksPath"], capture_output=True).returncode != 1:
        return "skip"
    hooks_res = subprocess.run([*git_cmd, "rev-parse", "--git-path", "hooks"], capture_output=True, text=True)
    if hooks_res.returncode == 0:
        hooks_path = target / hooks_res.stdout.rstrip("\n")
    else:
        git_dir = subprocess.check_output([*git_cmd, "rev-parse", "--git-dir"], text=True).rstrip("\n")
        hooks_path = (target / git_dir) / "hooks"
    for folder in (hooks_path, target / ".githooks"):
        if folder.is_symlink() or (folder.exists() and not folder.is_dir()):
            return "skip"
        if folder.exists() and any(not p.name.endswith(".sample") for p in folder.iterdir()):
            return "skip"
    return "enable"


def git(*args: str) -> str:
    return subprocess.check_output(["git", "-C", str(ROOT), *args], text=True).strip()


def version_string() -> str:
    try:
        sha = git("rev-parse", "--short", "HEAD")
    except (OSError, subprocess.CalledProcessError):
        return f"DevRail {VERSION}"
    return f"DevRail {VERSION} ({sha})" if sha else f"DevRail {VERSION}"


def extract_config_block(text: str) -> str | None:
    start = text.find(CONFIG_START)
    if start == -1:
        return None
    end = text.find(CONFIG_END, start + len(CONFIG_START))
    if end == -1:
        return None
    return text[start : end + len(CONFIG_END)]


def replace_config_block(template_text: str, config_block: str) -> str:
    existing = extract_config_block(template_text)
    if existing is None:
        raise RuntimeError("Template scripts/check is missing configuration markers.")
    return template_text.replace(existing, config_block, 1)


def current_branch() -> str:
    res = subprocess.run(
        ["git", "-C", str(ROOT), "symbolic-ref", "--quiet", "--short", "HEAD"],
        capture_output=True, text=True,
    )
    return res.stdout.strip() if res.returncode == 0 else ""


def is_managed_command(path: Path, entry: Path) -> bool:
    if path.is_symlink():
        try:
            target = Path(os.readlink(str(path)))
        except OSError:
            return False
        resolved = (path.parent / target).resolve() if not target.is_absolute() else target.resolve()
        return resolved == entry.resolve()
    if not path.is_file():
        return False
    try:
        if path.stat().st_size > 1024:
            return False
        text = path.read_text(encoding="utf-8")
    except (OSError, UnicodeDecodeError):
        return False
    candidates = {str(entry), entry.as_posix(), str(entry.resolve()), entry.resolve().as_posix()}
    return any(marker in text for marker in MANAGED_MARKERS) and any(c in text for c in candidates)


def rmtree(path: Path) -> None:
    def _force_writable(func, target, _exc) -> None:
        os.chmod(target, stat.S_IWRITE | stat.S_IREAD)
        func(target)

    if sys.version_info >= (3, 12):
        shutil.rmtree(str(path), onexc=_force_writable)
    else:
        shutil.rmtree(str(path), onerror=_force_writable)


def manage(action: str) -> None:
    link = Path.home() / ".local/bin/devr"
    cmd_link = Path.home() / ".local/bin/devr.cmd"
    install = Path.home() / ".local/share/dev-rail"
    entry = install / "init.py"
    has_managed_link = is_managed_command(link, entry) or (
        os.name == "nt" and is_managed_command(cmd_link, entry)
    )
    if (install.is_symlink() or ROOT != install.resolve() or not has_managed_link
            or not (ROOT / ".git").is_dir()
            or git("config", "--get", "remote.origin.url") != "https://github.com/smtian/dev-rail.git"):
        sys.exit("Only the senmao.org installation can be managed here.")
    if current_branch() != "main" or git("status", "--porcelain", "--ignored"):
        sys.exit("Expected a clean main checkout. Preserve your changes first.")
    if action == "update":
        git("fetch", "origin", "main")
        git("merge-base", "--is-ancestor", "HEAD", "FETCH_HEAD")
        git("merge", "--ff-only", "FETCH_HEAD")
        print(version_string())
        return
    if git("for-each-ref", "--format=%(refname)", "refs/heads", "refs/stash") != "refs/heads/main":
        sys.exit("Refusing to remove local branches or stashes.")
    git("merge-base", "--is-ancestor", "HEAD", "origin/main")
    for target_link in (link, cmd_link):
        if is_managed_command(target_link, entry):
            target_link.unlink()
    rmtree(ROOT)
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
        except (OSError, RuntimeError, subprocess.CalledProcessError) as error:
            sys.exit(f"DevRail {argv[0]} failed: {error}")
        return 0
    if argv == ["--version"]:
        print(version_string())
        return 0
    parser = argparse.ArgumentParser(
        epilog="Manage: devr --version | devr update | devr uninstall [--purge]",
        prog="devr",
        description="Initialize minimal, Shift-Left agent guidance in a repository.",
    )
    parser.add_argument("target", nargs="?", default=".", help="Target directory (default: .)")
    parser.add_argument("--bio", action="store_true", help="Enable computational biology invariants and guards")
    parser.add_argument("--ci", action="store_true", help="Add .github/workflows/ci.yml running ./scripts/check --strict")
    parser.add_argument(
        "--update-gate",
        action="store_true",
        help="Update scripts/check (and existing .githooks/pre-commit) while preserving docs and config",
    )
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

    if args.update_gate:
        check_bin = target / "scripts" / "check"
        hook_bin = target / ".githooks" / "pre-commit"
        if check_bin.is_symlink() or not is_within(check_bin.resolve(), target):
            parser.error(f"Refusing to write through a symlink: {check_bin}")
        if not check_bin.is_file():
            sys.exit("No existing scripts/check found. Run `devr` to initialize the project first.")
        update_hook = hook_bin.exists() or hook_bin.is_symlink()
        if update_hook and (hook_bin.is_symlink() or not is_within(hook_bin.resolve(), target)):
            parser.error(f"Refusing to write through a symlink: {hook_bin}")

        old_text = check_bin.read_text(encoding="utf-8")
        config_block = extract_config_block(old_text)
        if config_block is None and not args.force:
            sys.exit(
                "Existing scripts/check has no DevRail configuration block. "
                "Review manually or pass --update-gate --force to reset it."
            )
        rendered_check = render((TEMPLATES / "scripts" / "check").read_text(encoding="utf-8"), mapping)
        if config_block is not None and not args.force:
            rendered_check = replace_config_block(rendered_check, config_block)

        print("update scripts/check")
        if update_hook:
            print("update .githooks/pre-commit")
        if args.dry_run:
            print("dry-run complete (no files written)")
            return 0

        check_bin.write_text(rendered_check, encoding="utf-8")
        check_bin.chmod(check_bin.stat().st_mode | stat.S_IXUSR | stat.S_IXGRP | stat.S_IXOTH)
        if update_hook:
            hook_content = render((TEMPLATES / "githooks" / "pre-commit").read_text(encoding="utf-8"), mapping)
            hook_bin.write_text(hook_content, encoding="utf-8")
            hook_bin.chmod(hook_bin.stat().st_mode | stat.S_IXUSR | stat.S_IXGRP | stat.S_IXOTH)

        res = subprocess.run([sys.executable, str(check_bin), "--fast"], cwd=str(target), check=False)
        return res.returncode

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
        if dst.is_symlink() or not is_within(dst.resolve(), target):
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
