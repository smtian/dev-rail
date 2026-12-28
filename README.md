# DevRail

[![CI](https://github.com/smtian/dev-rail/actions/workflows/ci.yml/badge.svg)](https://github.com/smtian/dev-rail/actions/workflows/ci.yml)
[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE)

Give coding agents one short rulebook and one verification command. Define success before editing, reproduce bugs when feasible, and run focused checks while the change is small. Finish with `./scripts/check`.

## Why DevRail?

- **One rulebook, one gate**: Drops a concise `AGENTS.md`, lightweight `docs/` templates, a pre-commit hook, and a single `./scripts/check` gate into any repository.
- **Zero external dependencies**: The initializer and gate use only Python 3.7+ stdlib and Git—nothing to build, install, or lock into an IDE.
- **Enforced brevity**: Line budgets keep `AGENTS.md`, `docs/STATUS.md`, and `docs/LESSONS.md` short so context stays sharp instead of rotting into walls of text.
- **Shift-Left safety**: Blocks `.env` secrets, private keys, oversized binaries, and broken local doc links before they enter Git history.

```text
$ devr --dry-run
write  AGENTS.md
write  docs/DESIGN.md
write  docs/STATUS.md
write  docs/LESSONS.md
write  scripts/check
write  .githooks/pre-commit
hook   git config core.hooksPath .githooks
dry-run complete (no files written)

$ ./scripts/check
[PASS] ruff
[PASS] pytest
[PASS] scripts/check (full)
```

## Quick start

Use Python 3.7+ and Git (Linux, macOS, WSL, or Windows with PowerShell/Git Bash). Project checks use your project's own tools.

Install or update `devr` from the latest `main` branch. [Review the installer](scripts/install.py) before running it (`https://senmao.org/devr.py` delegates to `scripts/install.py` on `main`):

```sh
curl -fsSL https://senmao.org/devr.py | python3 -
```

Or install directly from GitHub Raw:

```sh
curl -fsSL https://raw.githubusercontent.com/smtian/dev-rail/main/scripts/install.py | python3 -
```

The installer keeps DevRail in `~/.local/share/dev-rail` and links `~/.local/bin/devr`. Add `~/.local/bin` to your `PATH` if needed. Initialization works offline. To use a manual checkout instead, clone this repo and run `python3 /path/to/dev-rail/init.py [target]` (defaults to `.`).

In the target project:

```sh
git init                 # New repository only
devr --dry-run           # Preview files and hook configuration
devr                     # Or: devr --ci  /  devr --bio --ci
./scripts/check
```

1. Fill in the goal and non-goals in `AGENTS.md`. If an agent does not load it automatically, point it there.
2. Describe the first contract in `docs/DESIGN.md`. Add a test that exercises it.
3. Run `./scripts/check --strict` before enabling CI. An empty project reports `PARTIAL` locally until a project check exists.

### Using with other coding agents

DevRail uses `AGENTS.md` as the single source of truth and keeps vendor-specific files out of `templates/`. If a tool looks for another filename (such as `CLAUDE.md`), create a symlink (`ln -s AGENTS.md CLAUDE.md`) or a one-line pointer file in your repository.

### Manage the installation

- `devr --version` prints the semantic version (and Git revision when run from a Git checkout).
- `devr update` fast-forwards `~/.local/share/dev-rail` to `main`. It **never** modifies already initialized projects; new `devr` runs use the updated templates automatically.
- `devr uninstall` (or `devr uninstall --purge`) removes the managed checkout and command link while leaving initialized projects intact.
- To initialize directories literally named `update` or `uninstall`, pass `devr ./update` or `devr ./uninstall`.

## Existing projects & upgrading the gate

- By default, existing files stay untouched. The initializer runs `--fast` only on a check script it writes. Review skipped files when adding options later.
- **Upgrade an initialized project's gate safely**: Run `devr --update-gate` (preview with `devr --update-gate --dry-run`). It updates `scripts/check` and an existing `.githooks/pre-commit` while preserving `AGENTS.md`, `docs/`, and the `# --- Project Configuration ---` block in `scripts/check`. If the configuration markers were removed, it refuses to overwrite unless you also pass `--force`.
- At a Git root, the initializer enables `.githooks/pre-commit` only with a new gate and no existing hook setup. It preserves configured hook paths and non-sample hooks. To integrate manually, call `./scripts/check --fast` from your existing pre-commit hook.
- Git hook configuration is local. After cloning, review the hook and run `git config core.hooksPath .githooks` only if no other hooks need to run.
- **`--force` (without `--update-gate`) replaces all selected template files**, including edited docs, scripts and the hook. Preview with `--force --dry-run`. It does not override an existing hook path.

## What gets checked

| Command | Coverage |
| --- | --- |
| `./scripts/check --fast` | Working-tree docs, safety checks on staged Git blobs, optional Ruff on working copies of staged Python files |
| `./scripts/check` | Working-tree docs, tracked working files, detected project commands and custom checks |
| `./scripts/check --strict` | Full checks plus unresolved template markers and `TODO:` placeholders in `AGENTS.md`. Skips fail the run. |

`PASS` means the selected checks passed. `PARTIAL` exits zero and lists skipped checks, such as missing tools or no project commands. `FAIL` exits nonzero. A successful lint command alone does not verify tests.

File guards flag common `.env` names, files over 5 MiB and private-key headers in text files up to 1 MiB. Untracked files are outside these guards. To exempt specific test fixtures or intentional assets, add POSIX relative paths or globs to `IGNORE_SAFETY_PATHS` in `scripts/check`:

```python
IGNORE_SAFETY_PATHS = ["tests/fixtures/*.pem"]
```

### Project commands

The gate detects these at runtime. Install dependencies in the environment that runs it.

- **Python** — With `pyproject.toml`, run Ruff (from `.venv` or `PATH`) and pytest for `tests/` via `uv`, `pixi`, `.venv`, or the current interpreter. Without `pyproject.toml`, `tests/**/test*.py` triggers unittest discovery. Zero discovered cases fail.
- **Rust** — With `Cargo.toml`, run Clippy and Cargo tests.
- **Go** — With `go.mod`, run `go vet ./...` and `go test ./...`.
- **Node** — Run declared `lint`, `check` and `test` scripts with `pnpm` (`pnpm-lock.yaml`), `yarn` (`yarn.lock`), `bun` (`bun.lock` / `bun.lockb`), or `npm`. Malformed `package.json` fails cleanly. Avoid calling the gate recursively.

For extra commands, edit `CUSTOM_CHECKS` in the generated `scripts/check`. Each entry runs from the project root without a shell. Adjust `project_checks()` to replace an unsuitable default.

```python
CUSTOM_CHECKS = [[sys.executable, "tests/smoke.py"]]
```

## Shared context

| File | When to update |
| --- | --- |
| `AGENTS.md` | Goals, boundaries or judgment rules change. Generated limit of 100 lines. |
| `docs/DESIGN.md` | Current architecture, contracts or lasting decisions change. |
| `docs/STATUS.md` | A handoff needs context Git cannot provide. Replace the snapshot, up to 50 lines. |
| `docs/LESSONS.md` | A recurring pitfall needs a rule. Remove it once automated, up to 80 lines. |

The gate checks these line limits and local Markdown links in `AGENTS.md` and `docs/`.

## Options & domain packs

- `--ci` adds `.github/workflows/ci.yml` for pull requests and pushes to `main`. It runs the strict gate with conditional Rust, Go and Node setup, pytest for Python projects with tests, optional `requirements-dev.txt` and `npm ci` for npm lockfiles. Adapt dependency setup for your project, especially `uv`, `pixi`, `yarn`, `bun`, or `pnpm`.
- `--bio` enables the optional computational biology pack: scientific invariants in `AGENTS.md`, `docs/EXPERIMENTS.md` for reproducible comparisons, and guards blocking raw bio/checkpoint formats outside small (`<= 256 KiB`) `tests/fixtures/`.
- `--update-gate` updates `scripts/check` (and an existing `.githooks/pre-commit`) without modifying `AGENTS.md`, `docs/`, or your `# --- Project Configuration ---` block.

## Contributing & license

See [CONTRIBUTING.md](CONTRIBUTING.md) and [CHANGELOG.md](CHANGELOG.md). Run `./scripts/check` before opening a pull request.

Released under the [MIT License](LICENSE).
