#!/usr/bin/env python3
"""One-command project initializer for ShiftWard."""

from __future__ import annotations

import argparse
import datetime as dt
import os
import re
import shutil
import stat
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
TEMPLATES = ROOT / "templates"
VERSION = "0.3.0"
MANAGED_MARKERS = ("# shiftward-managed", ":: shiftward-managed")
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


DATE_RE = re.compile(r"\b\d{4}-\d{2}-\d{2}\b")

MANAGED_TEMPLATES: tuple[tuple[Path, Path], ...] = (
    (Path("AGENTS.md"), Path("AGENTS.md")),
    (Path("docs/DESIGN.md"), Path("docs/DESIGN.md")),
    (Path("docs/STATUS.md"), Path("docs/STATUS.md")),
    (Path("docs/LESSONS.md"), Path("docs/LESSONS.md")),
    (Path("docs/EXPERIMENTS.md"), Path("docs/EXPERIMENTS.md")),
    (Path("scripts/check"), Path("scripts/check")),
    (Path("githooks/pre-commit"), Path(".githooks/pre-commit")),
    (Path("github/ci.yml"), Path(".github/workflows/ci.yml")),
)

CLEANUP_DIRS: tuple[Path, ...] = (
    Path("docs"),
    Path("scripts"),
    Path(".githooks"),
    Path(".github/workflows"),
    Path(".github"),
)

SHIFTWARD_SIGNATURES: dict[Path, tuple[str, ...]] = {
    Path("AGENTS.md"): ("./scripts/check", "docs/LESSONS.md", "docs/STATUS.md"),
    Path("docs/DESIGN.md"): ("Describe the system **as it exists today**", "## Decision Log (ADR)"),
    Path("docs/STATUS.md"): ("Keep only what the next session cannot easily recover from Git",),
    Path("docs/LESSONS.md"): ("Only for pitfalls that cannot be enforced", "Curated pitfalls only"),
    Path("docs/EXPERIMENTS.md"): ("# Experiment Ledger", "Log every benchmark or algorithm evaluation reproducibly"),
    Path("scripts/check"): ("# --- Project Configuration ---", "Shift-Left repository gate"),
    Path(".githooks/pre-commit"): ("./scripts/check --fast",),
    Path(".github/workflows/ci.yml"): ("Run Shift-Left Check", "./scripts/check --strict"),
}

CLEAN_LABELS: dict[str, str] = {
    "template": "matches ShiftWard template",
    "modified": "modified ShiftWard file",
    "foreign": "WARNING: not ShiftWard-managed",
}


def classify_clean_file(rel_src: Path, rel_dst: Path, content: str, project_name: str) -> str:
    if matches_template(TEMPLATES / rel_src, content, project_name):
        return "template"
    sigs = SHIFTWARD_SIGNATURES.get(rel_dst, ())
    if any(sig in content for sig in sigs):
        return "modified"
    return "foreign"


def confirm_remove(rel: Path, status: str) -> bool:
    prompt = f"Remove {rel} [{CLEAN_LABELS[status]}]? [y/N]: "
    try:
        answer = input(prompt)
    except EOFError:
        print()
        return False
    return answer.strip().lower() in ("y", "yes")


def make_mapping(project_name: str, today: str, bio: bool) -> dict[str, str]:
    return {
        "{{PROJECT_NAME}}": project_name,
        "{{DATE}}": today,
        "{{BIO_DOCS}}": BIO_DOC_LINE if bio else "",
        "{{BIO_INVARIANTS}}": BIO_INVARIANTS if bio else "",
        "{{BIO_MODE}}": "True" if bio else "False",
    }


def normalize_dates(text: str) -> str:
    return DATE_RE.sub("{{DATE}}", text)


def matches_template(src: Path, content: str, project_name: str) -> bool:
    template_text = src.read_text(encoding="utf-8")
    norm_content = normalize_dates(content)
    for bio in (False, True):
        rendered = render(template_text, make_mapping(project_name, "{{DATE}}", bio))
        if norm_content == rendered:
            return True
    return False


def is_shiftward_hook_configured(target: Path) -> bool:
    try:
        top = subprocess.run(
            ["git", "-C", str(target), "rev-parse", "--show-toplevel"],
            capture_output=True, text=True,
        )
    except FileNotFoundError:
        return False
    if top.returncode != 0 or Path(top.stdout.rstrip("\n")).resolve() != target:
        return False
    cfg = subprocess.run(
        ["git", "-C", str(target), "config", "--local", "--get", "core.hooksPath"],
        capture_output=True, text=True,
    )
    return cfg.returncode == 0 and cfg.stdout.strip() == ".githooks"


def clean_target(target: Path, project_name: str, dry_run: bool, force: bool, parser: argparse.ArgumentParser) -> int:
    if not target.exists():
        print("nothing to clean (target directory does not exist)")
        return 0

    candidates: list[tuple[Path, str]] = []
    for rel_src, rel_dst in MANAGED_TEMPLATES:
        dst = target / rel_dst
        if not dst.exists() and not dst.is_symlink():
            continue
        if dst.is_symlink() or not is_within(dst.resolve(), target):
            parser.error(f"Refusing to remove through a symlink: {dst}")
        if not dst.is_file():
            continue
        try:
            content = dst.read_text(encoding="utf-8")
        except (OSError, UnicodeDecodeError):
            candidates.append((dst, "foreign"))
            continue
        status = classify_clean_file(rel_src, rel_dst, content, project_name)
        candidates.append((dst, status))

    hook_dst = target / ".githooks" / "pre-commit"
    hook_configured = is_shiftward_hook_configured(target)

    if not candidates and not (hook_configured and not hook_dst.exists()):
        print("nothing to clean")
        return 0

    if force:
        if dry_run:
            for dst, status in candidates:
                print(f"prompt {dst.relative_to(target)} ({CLEAN_LABELS[status]})")
            if hook_configured:
                print("unhook git config --local --unset core.hooksPath (if .githooks/pre-commit is removed)")
            print("dry-run complete (no files removed)")
            return 0

        for dst, status in candidates:
            rel = dst.relative_to(target)
            if confirm_remove(rel, status):
                dst.unlink()
                print(f"remove {rel}")
            else:
                print(f"keep   {rel}")
    else:
        to_remove = [dst for dst, status in candidates if status == "template"]
        kept = [dst for dst, status in candidates if status == "modified"]
        skipped = [dst for dst, status in candidates if status == "foreign"]
        unhook_preview = hook_configured and (hook_dst in to_remove or not hook_dst.exists())

        for dst in to_remove:
            print(f"remove {dst.relative_to(target)}")
        for dst in kept:
            print(f"keep   {dst.relative_to(target)} (modified ShiftWard file; pass 'shiftw clean --force' to review and remove)")
        for dst in skipped:
            print(f"skip   {dst.relative_to(target)} (not ShiftWard-managed)")
        if unhook_preview:
            print("unhook git config --local --unset core.hooksPath")

        if dry_run:
            print("dry-run complete (no files removed)")
            return 0

        for dst in to_remove:
            dst.unlink()

    for rel_dir in CLEANUP_DIRS:
        folder = target / rel_dir
        if folder.is_dir() and not folder.is_symlink() and not any(folder.iterdir()):
            folder.rmdir()

    if hook_configured and not hook_dst.exists():
        if force:
            print("unhook git config --local --unset core.hooksPath")
        subprocess.run(
            ["git", "-C", str(target), "config", "--local", "--unset", "core.hooksPath"],
            check=True,
        )
    return 0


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
        return f"ShiftWard {VERSION}"
    return f"ShiftWard {VERSION} ({sha})" if sha else f"ShiftWard {VERSION}"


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
    link = Path.home() / ".local/bin/shiftw"
    cmd_link = Path.home() / ".local/bin/shiftw.cmd"
    install = Path.home() / ".local/share/shift-ward"
    entry = install / "init.py"
    has_managed_link = is_managed_command(link, entry) or (
        os.name == "nt" and is_managed_command(cmd_link, entry)
    )
    if (install.is_symlink() or ROOT != install.resolve() or not has_managed_link
            or not (ROOT / ".git").is_dir()
            or git("config", "--get", "remote.origin.url") != "https://github.com/smtian/shift-ward.git"):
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
    print("ShiftWard removed. Project files and hooks are unchanged.")


def init_target(
    target: Path,
    project_name: str,
    today: str,
    bio: bool,
    ci: bool,
    dry_run: bool,
    force: bool,
    parser: argparse.ArgumentParser,
) -> int:
    mapping = make_mapping(project_name, today, bio)
    files: list[tuple[Path, Path, bool]] = [
        (TEMPLATES / "AGENTS.md", target / "AGENTS.md", False),
        (TEMPLATES / "docs" / "DESIGN.md", target / "docs" / "DESIGN.md", False),
        (TEMPLATES / "docs" / "STATUS.md", target / "docs" / "STATUS.md", False),
        (TEMPLATES / "docs" / "LESSONS.md", target / "docs" / "LESSONS.md", False),
        (TEMPLATES / "scripts" / "check", target / "scripts" / "check", True),
        (TEMPLATES / "githooks" / "pre-commit", target / ".githooks" / "pre-commit", True),
    ]
    if bio:
        files.append((TEMPLATES / "docs" / "EXPERIMENTS.md", target / "docs" / "EXPERIMENTS.md", False))

    if not dry_run:
        target.mkdir(parents=True, exist_ok=True)

    check_bin = target / "scripts" / "check"
    write_check = force or not (check_bin.exists() or check_bin.is_symlink())
    if ci:
        managed = write_check
        if not managed and check_bin.is_file() and not check_bin.is_symlink() and is_within(check_bin.resolve(), target):
            with check_bin.open("rb") as f:
                managed = b"Shift-Left repository gate" in f.read(256)
        if managed:
            files.append((TEMPLATES / "github" / "ci.yml", target / ".github/workflows/ci.yml", False))
        else:
            print("skip   .github/workflows/ci.yml (custom scripts/check, review CI manually)")
    hook = hook_action(target) if write_check else "skip"
    for _, dst, _ in files:
        if not force and (dst.exists() or dst.is_symlink()):
            continue
        if dst.is_symlink() or not is_within(dst.resolve(), target):
            parser.error(f"Refusing to write through a symlink: {dst}")
    for src, dst, executable in files:
        rel = dst.relative_to(target)
        if rel == Path(".githooks/pre-commit") and hook == "skip" and not force:
            print(f"skip   {rel} (existing check, hooks or parent repo)")
            continue
        exists = dst.exists() or dst.is_symlink()
        if exists and not force:
            print(f"skip   {rel} (exists)")
            continue
        action = "write " if not exists else "update"
        print(f"{action} {rel}")
        if dry_run:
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
    if dry_run:
        print("dry-run complete (no files written)")
        return 0

    if hook == "enable":
        subprocess.run(
            ["git", "-C", str(target), "config", "core.hooksPath", ".githooks"],
            check=True,
        )

    if not write_check:
        print("Kept existing scripts/check. Review it before integrating ShiftWard checks.")
        return 0

    sys.stdout.flush()
    res = subprocess.run([sys.executable, str(check_bin), "--fast"], cwd=str(target), check=False)
    if res.returncode:
        return res.returncode

    print("\nNext steps in the project root")
    print("  1. Define goals and boundaries in AGENTS.md.")
    print("  2. Run ./scripts/check and review any [SKIP] lines.")
    print("     Add missing project commands to CUSTOM_CHECKS in scripts/check.")
    print("  3. Verify setup with ./scripts/check --strict.")
    print('\nWhen you catch a mistake, tell your agent "Fix this and shift left."')
    return 0


def update_gate_target(
    target: Path,
    project_name: str,
    today: str,
    dry_run: bool,
    force: bool,
    parser: argparse.ArgumentParser,
) -> int:
    mapping = make_mapping(project_name, today, False)

    check_bin = target / "scripts" / "check"
    hook_bin = target / ".githooks" / "pre-commit"
    if check_bin.is_symlink() or not is_within(check_bin.resolve(), target):
        parser.error(f"Refusing to write through a symlink: {check_bin}")
    if not check_bin.is_file():
        sys.exit("No existing scripts/check found. Run 'shiftw init' to initialize the project first.")
    update_hook = hook_bin.exists() or hook_bin.is_symlink()
    if update_hook and (hook_bin.is_symlink() or not is_within(hook_bin.resolve(), target)):
        parser.error(f"Refusing to write through a symlink: {hook_bin}")

    hook_template = TEMPLATES / "githooks" / "pre-commit"
    if update_hook and (not hook_bin.is_file() or hook_bin.read_bytes() != hook_template.read_bytes()):
        print("keep   .githooks/pre-commit (custom hook)")
        update_hook = False

    old_text = check_bin.read_text(encoding="utf-8")
    config_block = extract_config_block(old_text)
    if config_block is None and not force:
        sys.exit(
            "Existing scripts/check has no ShiftWard configuration block. "
            "Review manually or pass 'shiftw update-gate --force' to reset it."
        )
    rendered_check = render((TEMPLATES / "scripts" / "check").read_text(encoding="utf-8"), mapping)
    if config_block is not None and not force:
        rendered_check = replace_config_block(rendered_check, config_block)

    print("update scripts/check")
    if update_hook:
        print("ensure .githooks/pre-commit is executable")
    if dry_run:
        print("dry-run complete (no files written)")
        return 0

    check_bin.write_text(rendered_check, encoding="utf-8")
    check_bin.chmod(check_bin.stat().st_mode | stat.S_IXUSR | stat.S_IXGRP | stat.S_IXOTH)
    if update_hook:
        hook_bin.chmod(hook_bin.stat().st_mode | stat.S_IXUSR | stat.S_IXGRP | stat.S_IXOTH)

    res = subprocess.run([sys.executable, str(check_bin), "--fast"], cwd=str(target), check=False)
    return res.returncode


def main(argv: list[str] | None = None) -> int:
    argv = sys.argv[1:] if argv is None else argv
    parser = argparse.ArgumentParser(
        prog="shiftw",
        description="Minimal, Shift-Left agent guidance and verification gate.",
        allow_abbrev=False,
    )
    parser.add_argument("--version", action="store_true", help="Show ShiftWard version")
    subparsers = parser.add_subparsers(
        dest="command",
        title="commands",
        metavar="{init,update-gate,clean,update,uninstall}",
    )

    init_parser = subparsers.add_parser(
        "init",
        help="Initialize ShiftWard files and hooks",
        description="Initialize minimal, Shift-Left agent guidance in a repository.",
        allow_abbrev=False,
    )
    init_parser.add_argument("target", nargs="?", default=".", help="Target directory (default: .)")
    init_parser.add_argument("--bio", action="store_true", help="Enable computational biology invariants and guards")
    init_parser.add_argument("--ci", action="store_true", help="Add .github/workflows/ci.yml running ./scripts/check --strict")
    init_parser.add_argument("--dry-run", action="store_true", help="Preview actions without modifying files")
    init_parser.add_argument("--force", action="store_true", help="Overwrite existing files")

    update_gate_parser = subparsers.add_parser(
        "update-gate",
        help="Upgrade scripts/check while preserving docs and config",
        description="Update scripts/check while preserving docs, config and custom hooks.",
        allow_abbrev=False,
    )
    update_gate_parser.add_argument("target", nargs="?", default=".", help="Target directory (default: .)")
    update_gate_parser.add_argument("--dry-run", action="store_true", help="Preview actions without modifying files")
    update_gate_parser.add_argument("--force", action="store_true", help="Reset scripts/check even if configuration markers are missing")

    clean_parser = subparsers.add_parser(
        "clean",
        help="Remove unmodified ShiftWard-generated files",
        description="Remove unmodified ShiftWard-generated files and unset .githooks.",
        allow_abbrev=False,
    )
    clean_parser.add_argument("target", nargs="?", default=".", help="Target directory (default: .)")
    clean_parser.add_argument("--dry-run", action="store_true", help="Preview actions without modifying files")
    clean_parser.add_argument("--force", action="store_true", help="Prompt per file before removing modified or unmanaged files")

    subparsers.add_parser(
        "update",
        help="Update the ShiftWard installation",
        allow_abbrev=False,
    )
    uninstall_parser = subparsers.add_parser(
        "uninstall",
        help="Remove the ShiftWard installation",
        allow_abbrev=False,
    )
    uninstall_parser.add_argument("--purge", action="store_true", help="No separate user config to remove")

    if not argv:
        parser.print_help()
        return 0

    args = parser.parse_args(argv)
    if args.version:
        if args.command is not None:
            parser.error("--version cannot be combined with a subcommand")
        print(version_string())
        return 0
    if args.command is None:
        parser.print_help()
        return 0

    if args.command in ("update", "uninstall"):
        try:
            manage(args.command)
        except (OSError, RuntimeError, subprocess.CalledProcessError) as error:
            sys.exit(f"ShiftWard {args.command} failed: {error}")
        return 0

    target = Path(args.target).resolve()
    project_name = target.name
    today = dt.date.today().isoformat()

    if args.command == "init":
        return init_target(
            target,
            project_name,
            today,
            args.bio,
            args.ci,
            args.dry_run,
            args.force,
            init_parser,
        )
    if args.command == "clean":
        return clean_target(target, project_name, args.dry_run, args.force, clean_parser)
    return update_gate_target(target, project_name, today, args.dry_run, args.force, update_gate_parser)


if __name__ == "__main__":
    raise SystemExit(main())
