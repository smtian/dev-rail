# AGENTS.md — {{PROJECT_NAME}}

## Snapshot

- **Goal**: TODO: describe the observable outcome.
- **Non-goals**: TODO: define the boundaries.

## Shift left

- Fix the bug and improve the process that missed it.
- Choose the earliest reliable check that catches similar mistakes. Prefer a small design change, type, lint rule, or test that fits the project.
- Show the check failing on the bad case and passing after the fix. Never weaken existing checks.
- Remove reminders the check fully covers. Keep the reasons behind decisions and any remaining risks.

## Workflow

1. Inspect existing changes and read `docs/STATUS.md`. Check `docs/LESSONS.md` before non-trivial edits.
2. Define observable acceptance criteria. Make the smallest correct change, preserve unrelated work, and run focused checks as you go.
3. Only claim completion after `./scripts/check` passes. Report failures, skips, and uncertainty. A `PARTIAL` result leaves checks unverified.

## Judgment

- Challenge assumptions with evidence. Separate observations from inferences.
- Avoid speculative abstractions and dependencies. Plan when risk or uncertainty warrants it.
- Proceed independently on reversible, in-scope decisions. Clarify ambiguity that affects correctness or scope.
- Confirm before breaking public contracts, changing mathematical definitions, adding heavy dependencies or deleting user data, fixtures or test coverage.
- Fail with actionable context. Write persistent files atomically where partial writes would corrupt state.
- Use concise English in the repository and commits. Match the user's language in chat.

## Shared context

- `docs/STATUS.md` — Replace only when handoff details change. Omit history recoverable from Git (≤ 50 lines).
- `docs/DESIGN.md` — Keep current contracts, architecture and lasting decisions here. Keep temporary plans separate.
- `docs/LESSONS.md` — Track unresolved pitfalls and the checks that could replace temporary guidance (≤ 80 lines).
{{BIO_DOCS}}{{BIO_INVARIANTS}}
