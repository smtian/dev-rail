# Changelog

All notable changes to ShiftWard are documented in this file.

## [0.3.0] - 2026-12-30

### Changed
- Shorter agent and project templates encourage focused reading, targeted checks and concise handoffs.
- Generated CI installs `requirements-dev.txt` even when no Python tests are present.

### Fixed
- Flag nested unittest files that discovery could silently skip. Add `__init__.py` to their package directories.
- Report missing explicitly configured Ruff as a skip and fail strict mode.
- Preserve custom pre-commit hooks during gate upgrades and skip CI generation for unrecognized check scripts.

### Upgrade
Run `shiftw update`, then preview `shiftw update-gate --dry-run` in each project before running `shiftw update-gate`. Existing docs and CI stay unchanged.

## [0.2.4] - 2026-12-29

### Changed
- `shiftw init` now shows how to connect project checks and verify setup after a successful fast check. If it keeps an existing `scripts/check`, it tells you to review that script first.
- Shorter agent instructions focus on catching repeat mistakes early and removing reminders once a check covers them.

### Added
- A runnable Python example shows how one review finding can catch a similar mistake on a different endpoint.
- First-run guidance explains `[PARTIAL]`, skipped checks, and when to use `--strict`.

## [0.2.3] - 2026-12-29

### Changed
- Switch CLI to pure subcommands (`shiftw init`, `shiftw update-gate`, `shiftw clean`, `shiftw update`, `shiftw uninstall`), removing implicit current-directory initialization and legacy top-level `--clean` / `--update-gate` flags. Running bare `shiftw` now prints usage help and exits `0` without modifying files.

### Added
- Dedicated **Shift-Left Rules (Non-Negotiable)** section in `templates/AGENTS.md` enforcing the Shift-Left ladder, red → green proof, prose deletion once automated, and `./scripts/check` as the sole completion gate.
- Concise English **Agent prompts** in `README.md` covering new project initialization, existing project adoption, and post-review Shift-Left loops.

## [0.2.2] - 2026-12-29

### Changed
- Renamed the project from DevRail (`dev-rail` / `devr`) to **ShiftWard** (`shift-ward` / `shiftw`), updating managed paths to `~/.local/share/shift-ward` and `~/.local/bin/shiftw`.
- Without `pyproject.toml`, fallback `unittest` discovery in `templates/scripts/check` now triggers only when a `tests/**/test*.py` file explicitly imports `unittest`, preventing false positives in multi-stack repositories.

### Added
- Upgrade-safe `AUTO_CHECKS` and `CHECK_ENV` options inside `# --- Project Configuration ---` in `templates/scripts/check` (preserved by `shiftw --update-gate` and effective in both full and `--fast` modes).

## [0.2.1] - 2026-12-29

### Fixed
- `devr --clean --force` now classifies every candidate file (`matches DevRail template`, `modified DevRail file`, or `WARNING: not DevRail-managed`) and prompts for explicit per-file `[y/N]` confirmation (default `N`) so pre-existing user files like `.github/workflows/ci.yml` are never deleted silently.

## [0.1.1] - 2026-12-29

### Added
- `devr --clean` (with `--dry-run` and `--force`) to safely remove unmodified DevRail-generated files, prune empty directories, and unset `.githooks` after an accidental init.

## [0.1.0] - 2026-12-29

### Added
- One-command Shift-Left initializer (`devr` / `init.py`) and zero-dependency verification gate (`./scripts/check`) using Python 3.7+ stdlib and Git only.
- Shift-Left feedback loop guidance in `templates/AGENTS.md`, `templates/docs/LESSONS.md`, `README.md`, `docs/SHIFT_LEFT.md`, and `docs/REFERENCE.md`.
- `devr --update-gate` to upgrade `scripts/check` (and an existing `.githooks/pre-commit`) in initialized projects while preserving `AGENTS.md`, `docs/`, and the `# --- Project Configuration ---` block.
- `IGNORE_SAFETY_PATHS` configuration in `templates/scripts/check` for explicit path/glob exemptions from Git safety guards.
- Auto-detection for Node `typecheck` scripts (`lint → typecheck → check → test`) across `pnpm`, `yarn`, `bun`, and `npm`.
- Opt-in auto-detection of configured Python type checkers (`mypy`, `basedpyright`, `pyright`, `ty`) and project-local `.venv` tools (`ruff`, `pytest`).
- Semantic version string (`VERSION = "0.1.0"`) with graceful fallback when `devr --version` runs outside a Git checkout.
- Cross-platform GitHub Actions CI (`ubuntu-latest`, `macos-latest`, `windows-latest`), MIT `LICENSE`, `CONTRIBUTING.md`, and end-to-end installer tests.

### Fixed
- Report malformed `package.json` files cleanly as a gate failure instead of raising an unhandled traceback.
- Resolve Windows `.cmd` wrappers cleanly when running project checks without a shell.
