# Changelog

All notable changes to DevRail are documented in this file.

## [0.1.0] - 2026-12-28

### Added
- `devr --update-gate` to upgrade `scripts/check` (and an existing `.githooks/pre-commit`) in initialized projects while preserving `AGENTS.md`, `docs/`, and the `# --- Project Configuration ---` block.
- `IGNORE_SAFETY_PATHS` configuration in `templates/scripts/check` for explicit path/glob exemptions from Git safety guards.
- Auto-detection for `yarn` (`yarn.lock`), `bun` (`bun.lock` / `bun.lockb`), and project-local `.venv` Python tools (`ruff`, `pytest`).
- Semantic version string (`VERSION = "0.1.0"`) with graceful fallback when `devr --version` runs outside a Git checkout.
- Cross-platform GitHub Actions CI (`ubuntu-latest`, `macos-latest`, `windows-latest`), MIT `LICENSE`, `CONTRIBUTING.md`, and end-to-end tests for `scripts/install.py`.

### Fixed
- Report malformed `package.json` files cleanly as a gate failure instead of raising an unhandled traceback.
