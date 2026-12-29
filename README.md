# ShiftWard

[![CI](https://github.com/smtian/shift-ward/actions/workflows/ci.yml/badge.svg)](https://github.com/smtian/shift-ward/actions/workflows/ci.yml)
[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE)

> **A line in `AGENTS.md` is a request. A failing `./scripts/check` is a check.**

Stop repeating yourself to coding agents. ShiftWard drops one short rulebook (`AGENTS.md`), one verification gate (`./scripts/check`), and a pre-commit guard into any repository—zero external dependencies, Python 3.7+ stdlib + Git only.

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
shiftw --dry-run         # Preview files and hook setup
shiftw                   # Or: shiftw --ci  /  shiftw --bio --ci
./scripts/check
```

```text
$ shiftw --dry-run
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
[PASS] mypy
[PASS] pytest
[PASS] scripts/check (full)
```

## The Shift-Left review prompt

Whenever you catch an agent mistake in review, close the loop with one prompt:

> *"Fix this and shift left. What earliest check (type, lint, or test) would have caught this class of bug before review? Add it, prove it fails without the fix, and delete any prose rule it replaces."*

## Documentation

| Guide | What's inside |
| --- | --- |
| [Shift-Left Guide](docs/SHIFT_LEFT.md) | Philosophy, check hierarchy, worked red → green examples, and keeping `AGENTS.md` / `docs/LESSONS.md` lean |
| [CLI & Gate Reference](docs/REFERENCE.md) | Offline install, `shiftw update` / `uninstall`, `--clean` undo, safe `--update-gate` upgrades, `--fast` / `--strict` modes, stacks, `CUSTOM_CHECKS`, `AUTO_CHECKS`, `CHECK_ENV`, `IGNORE_SAFETY_PATHS`, `--ci` / `--bio`, and `CLAUDE.md` bridging |

## Contributing & license

See [CONTRIBUTING.md](CONTRIBUTING.md) and [CHANGELOG.md](CHANGELOG.md). Run `./scripts/check` before opening a pull request. Released under the [MIT License](LICENSE).
