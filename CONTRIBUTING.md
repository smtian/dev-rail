# Contributing to ShiftWard

Thank you for your interest in contributing. ShiftWard stays small on purpose so teams can audit and adopt it in minutes.

## Before you start

Read [AGENTS.md](AGENTS.md) for the repository's hard invariants:

- **Zero external dependencies**: `init.py`, `scripts/check`, `scripts/install.py`, `templates/scripts/check`, and `tests/` must use Python 3 standard library + `git` only.
- **Harness-agnostic & minimal**: Keep tool-specific commands, vendor filenames, and IDE assumptions out of `templates/`.
- **Template budgets**: Keep `templates/AGENTS.md` ≤ 60 lines, `templates/docs/STATUS.md` ≤ 50 lines, and `templates/docs/LESSONS.md` ≤ 80 lines.
- **Sync docs**: Update [README.md](README.md) whenever files, options, or runtime checks change.
- **Language**: Use concise English for all repo files, comments, and commits.

## Development workflow

1. Edit files under `templates/`, `init.py`, `scripts/`, or `tests/`.
2. Add or update unit tests covering the behavior change.
3. Run the single verification gate before opening a pull request:

```sh
./scripts/check
```

On Windows, run `python scripts/check`.

## Pull requests

- Keep each PR focused on one change.
- Include a short description of the problem, the change, and how you verified it.
- Do not weaken existing tests or template budgets to make checks pass.
