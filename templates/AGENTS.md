# AGENTS.md — {{PROJECT_NAME}}

## Project

- Goal — TODO: describe the observable outcome.
- Non-goals — TODO: define the boundaries.

## Shift left

- Before coding, identify what must stay true. Prefer a design that rules out invalid states.
- When fixing a bug, ask why existing checks missed it. Choose the earliest reliable check worth maintaining.
- Show the new check failing for the right reason, then passing after the fix. Never weaken existing checks.
- Remove reminders the check fully covers. Keep the rationale and any uncovered exceptions.

## Workflow

- Inspect local changes. Search first and read only what the task needs.
- Make the smallest correct change. Follow local conventions and preserve unrelated work.
- Clarify ambiguity that affects correctness. Confirm breaking changes, heavy dependencies, or data loss.
- Run focused checks as you go. Summarize long output and keep actionable errors.
- Require a PASS from `./scripts/check` before claiming completion. Report failures and skips. PARTIAL leaves work unverified.

## Shared context

- `docs/STATUS.md` — Read when resuming work. Update only when the handoff changes. Omit Git history.
- `docs/DESIGN.md` — Consult for contracts and design decisions. Keep the current rationale.
- `docs/LESSONS.md` — Check for relevant unresolved pitfalls. Retire entries once covered.
{{BIO_DOCS}}{{BIO_INVARIANTS}}
