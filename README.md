# ShiftWard

[![CI](https://github.com/smtian/shift-ward/actions/workflows/ci.yml/badge.svg)](https://github.com/smtian/shift-ward/actions/workflows/ci.yml)
[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE)

> **A line in `AGENTS.md` is a request. A failing `./scripts/check` is a check.**

**Shift Left** means catching defects as early as possible—turning rules into automated types, linters, and tests that fail locally before code review instead of relying on prose reminders.

ShiftWard gives any new or existing repository one short rulebook (`AGENTS.md`), one verification gate (`./scripts/check`), and a pre-commit guard so coding agents enforce invariants automatically—zero external dependencies, Python 3.7+ stdlib + Git only.

## Quick start

Install `shiftw` from `main` ([review installer](scripts/install.py); `https://senmao.org/shiftw.py` delegates to `scripts/install.py`):

```sh
curl -fsSL https://senmao.org/shiftw.py | python3 -
```

Or install directly from GitHub Raw:

```sh
curl -fsSL https://raw.githubusercontent.com/smtian/shift-ward/main/scripts/install.py | python3 -
```

Initialize any project (works offline once installed):

```sh
git init                 # New repository only
shiftw init --dry-run    # Preview files and hook setup
shiftw init              # Or: shiftw init --ci  /  shiftw init --bio --ci
./scripts/check
```

## Agent prompts

After running `shiftw init`, paste the prompt that matches your repository. Each prompt anchors the agent to ShiftWard's core rule: **a prose rule is a request; a failing `./scripts/check` is a check.**

### New project

> *"Follow ShiftWard strictly: a prose rule is a request, while a failing `./scripts/check` is a check. Read `AGENTS.md`, `docs/`, and `scripts/check`, replace the `TODO:` placeholders with our concrete goal, non-goals, and initial contracts (within doc line budgets), and wire our real toolchain into `# --- Project Configuration ---` in `scripts/check` until `./scripts/check --strict` passes. For all development, push invariants as far left as possible (type/lint → structural test → regression test), prove new checks fail before the fix (red → green), delete prose once automated, and never claim done until `./scripts/check` passes."*

### Existing project

> *"Adopt ShiftWard to govern ongoing work here without weakening existing tests or breaking local conventions. Inspect the codebase, tests, CI, and any existing agent/contributor docs, then fill in `AGENTS.md`, `docs/DESIGN.md` (the system as it exists today), and `docs/STATUS.md` concisely within budgets—extract enforceable rules from existing bloated docs into automated checks instead of copying prose. Wire our real verification suite into `# --- Project Configuration ---` in `scripts/check`, and enforce Shift-Left on every future change: smallest correct edit, earliest automated check with red → green proof, delete prose once automated, and `./scripts/check` green before claiming done."*

### After a review mistake

> *"Fix this and shift left. What earliest check (type, lint, or structural test) would have caught this entire class of bug before review? Add it to `./scripts/check`, prove it fails without the fix (red → green), and delete any prose rule it replaces."*

## See Shift-Left in 10 seconds

You ask an agent to add an endpoint. It forgets the permission check.

- **Without Shift Left**: You catch it in review, the agent patches it, and you add a reminder line to `AGENTS.md`. Next week, it forgets again on another endpoint.
- **With ShiftWard**: You tell the agent to *fix the bug and shift left*. It adds a static check or invariant test to `./scripts/check`, **proves it fails without the fix**, and deletes the prose rule. Next time any endpoint omits `auth=`, the gate stops the agent before you ever open a diff:

```text
$ ./scripts/check
[LINT FAIL] src/api.py:45: @route on 'export_users' is missing required auth=...
[FAIL] scripts/check (full)
```

## Why ShiftWard?

- **Shift Left, don't pile up prose**: Enforces strict doc line budgets and trains agents to replace recurring mistakes with types, linters, and tests—then delete the prose rule.
- **One gate for every stack**: Auto-detects Python (`ruff`, opt-in `mypy`/`pyright`/`basedpyright`/`ty`, `pytest`/`unittest`), Rust, Go, and Node (`pnpm`/`yarn`/`bun`/`npm` `lint`/`typecheck`/`check`/`test`), plus `CUSTOM_CHECKS`.
- **Zero dependencies, harness-agnostic**: Pure Python 3.7+ stdlib and Git. Uses `AGENTS.md` as the single source of truth—symlink `CLAUDE.md` if your tool expects it.
- **Safe by default**: Pre-commit blocks `.env` secrets, private keys, oversized binaries, and broken local doc links before they enter Git history.

## Documentation

| Guide | What's inside |
| --- | --- |
| [Shift-Left Guide](docs/SHIFT_LEFT.md) | Philosophy, check hierarchy, worked red → green examples, and keeping `AGENTS.md` / `docs/LESSONS.md` lean |
| [CLI & Gate Reference](docs/REFERENCE.md) | Offline install, `shiftw update` / `uninstall`, `shiftw clean` undo, safe `shiftw update-gate` upgrades, `--fast` / `--strict` modes, stacks, `CUSTOM_CHECKS`, `AUTO_CHECKS`, `CHECK_ENV`, `IGNORE_SAFETY_PATHS`, `--ci` / `--bio`, and `CLAUDE.md` bridging |

## Contributing & license

See [CONTRIBUTING.md](CONTRIBUTING.md) and [CHANGELOG.md](CHANGELOG.md). Run `./scripts/check` before opening a pull request. Released under the [MIT License](LICENSE).
