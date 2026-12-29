# AGENTS.md — ShiftWard

Minimal, Shift-Left template kit and one-command initializer (`init.py`) for guiding AI coding agents.

## Single Verification Gate

Run `./scripts/check` before claiming work is done.

## Hard Invariants

- **Language**: Keep all repo files, Markdown, comments, and commits in concise English; match the user's language in chat.
- **Zero External Dependencies**: `init.py`, `templates/scripts/check`, `scripts/check`, and `tests/` MUST use Python 3 stdlib + `git` only.
- **Harness-Agnostic & Minimal**: Do not embed tool-specific slash commands, internal tool names, or IDE UI assumptions in `templates/`. Every added line must carry concrete value.
- **Template Budgets**: Keep `templates/AGENTS.md` ≤ 60 lines, `templates/docs/STATUS.md` ≤ 50 lines, and `templates/docs/LESSONS.md` ≤ 80 lines.
- **Sync Docs**: Update `README.md` and `docs/` whenever files or CLI flags change.
