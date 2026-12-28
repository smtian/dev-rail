# DevRail

Give coding agents one short rulebook and one verification command. Define success before editing, reproduce bugs when feasible, and run focused checks while the change is small. Finish with `./scripts/check`.

## Quick start

Use Python 3.7+ and Git (Linux, macOS, WSL, or Windows with PowerShell/Git Bash). The initializer and gate use the Python standard library. Project checks use your project's tools.

Install or update `devr` from the latest `main` branch. [Review the installer](scripts/install.py) before running it (`https://senmao.org/devr.py` delegates to `scripts/install.py` on `main`).

```sh
curl -fsSL https://senmao.org/devr.py | python3 -
```

The installer keeps DevRail in `~/.local/share/dev-rail` and links `~/.local/bin/devr`. Add `~/.local/bin` to your `PATH` if needed. Initialization works offline.

In the target project:

```sh
git init                     # New repository only
devr --dry-run           # Preview files and hook configuration
devr                     # Or: devr --bio --ci
./scripts/check
```

To use a manual checkout instead, run `python3 /path/to/dev-rail/init.py [target]`. The target defaults to the current directory.

1. Fill in the goal and non-goals in `AGENTS.md`. If an agent does not load it automatically, point it there.
2. Describe the first contract in `docs/DESIGN.md`. Add a test that exercises it.
3. Run `./scripts/check --strict` before enabling CI. An empty project reports `PARTIAL` locally until a project check exists.

### Manage the installation

Use `devr --version` to see the Git revision and `devr update` to fast-forward to main.
Run `devr uninstall` to remove the managed checkout and command link.
`devr uninstall --purge` has the same effect because DevRail has no global user settings.
Both leave initialized projects, their files and hooks intact. To initialize directories
named like commands, use `devr ./update` or `devr ./uninstall`.
If an older version lacks these commands, rerun the installer first.

## Existing projects

- By default, existing files stay untouched. The initializer runs `--fast` only on a check script it writes. Review skipped files when adding options later.
- At a Git root, the initializer enables `.githooks/pre-commit` only with a new gate and no existing hook setup. It preserves configured hook paths and non-sample hooks. To integrate manually, call `./scripts/check --fast` from your existing pre-commit hook.
- Git hook configuration is local. After cloning, review the hook and run `git config core.hooksPath .githooks` only if no other hooks need to run.
- **`--force` replaces all selected template files**, including edited docs, scripts and the hook. Preview with `--force --dry-run`. It does not override an existing hook path.

## What gets checked

| Command | Coverage |
| --- | --- |
| `./scripts/check --fast` | Working-tree docs, safety checks on staged Git blobs, optional Ruff on working copies of staged Python files |
| `./scripts/check` | Working-tree docs, tracked working files, detected project commands and custom checks |
| `./scripts/check --strict` | Full checks plus unresolved template markers and `TODO:` placeholders in `AGENTS.md`. Skips fail the run. |

`PASS` means the selected checks passed. `PARTIAL` exits zero and lists skipped checks, such as missing tools or no project commands. `FAIL` exits nonzero. A successful lint command alone does not verify tests.

File guards flag common `.env` names, files over 5 MiB and private-key headers in text files up to 1 MiB. Untracked files are outside these guards. Review staged changes before committing.

### Project commands

The gate detects these at runtime. Install dependencies in the environment that runs it.

- **Python** — With `pyproject.toml`, run Ruff if available and pytest for `tests/` via uv, pixi or the current interpreter. Without that manifest, `tests/**/test*.py` triggers unittest discovery. Zero discovered cases fail.
- **Rust** — With `Cargo.toml`, run Clippy and Cargo tests.
- **Go** — With `go.mod`, run `go vet ./...` and `go test ./...`.
- **Node** — Run declared `lint`, `check` and `test` scripts with pnpm for `pnpm-lock.yaml`, otherwise npm. Avoid calling the gate recursively.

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

## Options

- `--bio` adds scientific conventions and `docs/EXPERIMENTS.md` for reproducible comparisons. Selected raw data and checkpoint formats are blocked except fixtures up to 256 KiB under `tests/fixtures/`.
- `--ci` adds `.github/workflows/ci.yml` for pull requests and pushes to `main`. It runs the strict gate with conditional Rust, Go and Node setup, pytest for Python projects with tests, optional `requirements-dev.txt` and `npm ci` for npm lockfiles. Adapt dependency setup for your project, especially uv, pixi or pnpm.

## Maintaining this kit

Edit `templates/` for new projects and `init.py` for installation behavior. Run `./scripts/check` in this checkout to verify template budgets, links and integration tests in temporary Git repositories.
