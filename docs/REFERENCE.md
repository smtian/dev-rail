# CLI & Gate Reference

Complete reference for installing `shiftw`, managing upgrades, configuring `./scripts/check`, and using optional domain packs.

## Installation

Requires Python 3.7+ and Git (Linux, macOS, WSL, or Windows with PowerShell/Git Bash). Project checks use your project's own tools.

- **Short URL** (`https://senmao.org/shiftw.py` delegates to [scripts/install.py](../scripts/install.py) on `main`):
  ```sh
  curl -fsSL https://senmao.org/shiftw.py | python3 -
  ```
- **GitHub Raw**:
  ```sh
  curl -fsSL https://raw.githubusercontent.com/smtian/shift-ward/main/scripts/install.py | python3 -
  ```
- **Manual / offline checkout**: Clone the repository and run `python3 /path/to/shift-ward/init.py init [target]` (defaults to `.`).

The installer keeps ShiftWard in `~/.local/share/shift-ward` and links `~/.local/bin/shiftw`. Add `~/.local/bin` to your `PATH` if needed. Once installed, `shiftw` initializes projects completely offline.

### First run

Run `shiftw init --dry-run` at the Git root to preview changes, then `shiftw init`. When it writes `scripts/check`, the initializer runs `--fast` and prints next steps on success. If you already have a check script, ShiftWard leaves it in place by default and does not run it. Review which options it supports before following the commands below.

1. Replace the goal and non-goal placeholders in `AGENTS.md`.
2. Run `./scripts/check` (on Windows, `python scripts/check`). An empty project typically reports `[PARTIAL]` because it has no project checks yet. Read each `[SKIP]` line. Compare the commands that ran with your existing test and CI commands.
3. Add a first meaningful test, install missing project tools, or register missing commands in [CUSTOM_CHECKS](#custom-checks--environment). Run `./scripts/check --strict` to verify setup before enabling strict CI.

The pre-commit hook runs only `--fast`. Run the full command before review to exercise project tests and custom checks.

### Manage the installation

- `shiftw --version` — Print semantic version (and Git revision when run from a Git checkout).
- `shiftw update` — Fast-forward `~/.local/share/shift-ward` to `main`. It **never** modifies already initialized projects; future `shiftw init` runs use the updated templates automatically.
- `shiftw uninstall` (or `shiftw uninstall --purge`) — Remove the managed checkout and command link while leaving initialized projects intact.
- Running bare `shiftw` prints usage help and exits `0` without modifying any files; all actions require an explicit subcommand (`init`, `update-gate`, `clean`, `update`, or `uninstall`).

---

## Existing projects & upgrading the gate

- **Non-destructive by default**: Running `shiftw init` in an existing project leaves existing files untouched and runs `--fast` only on a check script it writes.
- **Undo / clean an accidental init (`clean`)**: Run `shiftw clean [target]` (preview with `shiftw clean --dry-run`) to remove unmodified ShiftWard-generated files, prune empty directories created by ShiftWard, and unset `core.hooksPath` if it points to `.githooks`. Modified ShiftWard files are kept and unrelated files (such as a pre-existing `.github/workflows/ci.yml`) are skipped. Pass `shiftw clean --force` to review and confirm each candidate file individually (`[y/N]`, default `N`) with its template-match status before deleting.
- **Safe gate upgrade (`update-gate`)**: Run `shiftw update-gate [target]` (preview with `shiftw update-gate --dry-run`) to upgrade `scripts/check` while preserving `AGENTS.md`, `docs/`, and the `# --- Project Configuration ---` block in `scripts/check`. Custom hooks and CI files are left untouched. To adopt the shorter instructions, compare your docs with the [templates](../templates/) manually. If the configuration markers were removed, it refuses to overwrite unless you also pass `--force`.
- **Full overwrite (`--force`)**: `shiftw init --force` replaces all selected template files, including edited docs, scripts, and the hook. Preview with `shiftw init --force --dry-run`. It does not override an existing `core.hooksPath`.
- **Git hooks**: At a Git root, `shiftw init` sets `git config core.hooksPath .githooks` only when writing a new gate and no existing hook setup is present. It preserves configured hook paths and non-sample hooks. To integrate manually, call `./scripts/check --fast` from your existing pre-commit hook. Because Git hook config is local, review `.githooks/pre-commit` after cloning before running `git config core.hooksPath .githooks`.

---

## Verification gate (`./scripts/check`)

### Modes & exit semantics

| Command | Coverage |
| --- | --- |
| `./scripts/check --fast` | Working-tree docs, safety checks on staged Git blobs, optional Ruff on working copies of staged Python files |
| `./scripts/check` | Working-tree docs, tracked working files, detected project commands, and `CUSTOM_CHECKS` |
| `./scripts/check --strict` | Full checks plus unresolved `{{...}}` markers and `TODO:` placeholders in `AGENTS.md`. Any skipped check fails the run. |

- `PASS` (exit `0`): All selected checks passed.
- `PARTIAL` (exit `0`): No failures, but one or more checks were skipped (e.g. missing local tool or no project commands configured).
- `FAIL` (nonzero exit): One or more checks failed, or `--strict` encountered a skip. A passing linter alone does not verify tests.

### Git safety guards & `IGNORE_SAFETY_PATHS`

Guards scan tracked files (full/`--strict`) or staged Git blobs (`--fast`) and block:
- Common `.env` files (allowing `.env.example` and `.env.template`).
- Files over `MAX_FILE_MB` (default `5` MiB).
- Private-key headers (`-----BEGIN ... PRIVATE KEY-----`) in text files up to 1 MiB.
- Broken local Markdown links and doc line-budget violations in `AGENTS.md` and `docs/`.

Untracked files are outside these guards. To exempt intentional test fixtures or assets, add POSIX relative paths or globs to `IGNORE_SAFETY_PATHS` inside `# --- Project Configuration ---` in `scripts/check`:

```python
IGNORE_SAFETY_PATHS = ["tests/fixtures/*.pem"]
```

### Auto-detected project commands

The gate detects stack checks at runtime (install dependencies in the environment running it):

- **Python**:
  - **Lint**: With `ruff.toml`, `.ruff.toml`, or a `[tool.ruff]` section (including subsections), Ruff is expected. Missing Ruff produces a skip and fails strict mode. Install it locally and in CI, for example via `requirements-dev.txt`. Without explicit configuration, Ruff remains optional for projects with `pyproject.toml`.
  - **Typecheck (opt-in)**: When explicitly configured via `mypy.ini`, `.mypy.ini`, `pyrightconfig.json`, `ty.toml`, or `[tool.mypy]` / `[tool.basedpyright]` / `[tool.pyright]` / `[tool.ty]` in `pyproject.toml`, runs before tests via `uv run`, `pixi run`, `.venv`, or `PATH` (emits `[SKIP] <tool> unavailable` if missing, failing in `--strict`).
  - **Tests**: With `pyproject.toml` and `tests/`, runs `pytest` via `uv`, `pixi`, `.venv`, or the current interpreter. Without `pyproject.toml`, `unittest` discovery runs only when a `tests/**/test*.py` file explicitly imports `unittest` (zero discovered cases fail). For portable discovery, every subdirectory between `tests/` and a detected unittest file needs `__init__.py`. For other layouts, set `AUTO_CHECKS = False` and register the project commands in `CUSTOM_CHECKS`.
- **Rust**: With `Cargo.toml`, runs `cargo clippy --all-targets -- -D warnings` and `cargo test` (`--locked` when `Cargo.lock` exists).
- **Go**: With `go.mod`, runs `go vet ./...` and `go test ./...`.
- **Node**: With `package.json`, runs declared `lint`, `typecheck`, `check`, and `test` scripts with `pnpm` (`pnpm-lock.yaml`), `yarn` (`yarn.lock`), `bun` (`bun.lock` / `bun.lockb`), or `npm`. Malformed `package.json` fails cleanly. Avoid calling `./scripts/check` recursively from `package.json`.

### Custom checks & environment

Configure project-specific checks inside `# --- Project Configuration ---` in `scripts/check` so changes survive `shiftw update-gate`:

- `CUSTOM_CHECKS` — Extra commands run from the repo root without a shell.
- `AUTO_CHECKS = False` — Disable built-in stack auto-detection (including `--fast` Ruff) while keeping doc/safety guards and `CUSTOM_CHECKS`.
- `CHECK_ENV` — Environment variables merged on top of `os.environ` for both tool lookup (`PATH`) and command execution in full and `--fast` modes.

```python
AUTO_CHECKS = True
CHECK_ENV = {"CGO_ENABLED": "0"}
CUSTOM_CHECKS = [
    [sys.executable, "-m", "py_compile", "tests/pty/test_pty_matrix.py"],
    [sys.executable, "scripts/check_routes.py"],
]
```

---

## Options & domain packs

- `--ci`: Adds `.github/workflows/ci.yml` for pull requests and pushes to `main` when writing a new gate or recognizing a ShiftWard gate. With a custom script, integrate the appropriate command manually. Runs `./scripts/check --strict` with conditional Rust, Go, and Node setup, `pytest` for Python projects with tests, optional `requirements-dev.txt` even without Python tests, and `npm ci` for npm lockfiles. Adapt dependency setup for `uv`, `pixi`, `yarn`, `bun`, or `pnpm`.
- `--bio`: Enables the computational biology pack—adds scientific invariants to `AGENTS.md`, creates `docs/EXPERIMENTS.md`, and blocks raw bio/checkpoint extensions (`.fastq`, `.bam`, `.vcf.gz`, `.h5ad`, `.pt`, `.safetensors`, etc.) outside small (`<= 256 KiB`) `tests/fixtures/`.

---

## Using with other coding agents

ShiftWard uses `AGENTS.md` as the single source of truth and keeps vendor-specific files out of `templates/`. If a tool looks for another filename (such as `CLAUDE.md`), create a symlink or a one-line pointer file in your repository:

```sh
ln -s AGENTS.md CLAUDE.md
```

See [Shift-Left Guide](SHIFT_LEFT.md) for the core workflow and worked examples.
