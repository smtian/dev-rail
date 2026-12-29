# AGENTS.md — {{PROJECT_NAME}}

## Snapshot

- **Goal**: TODO: describe the observable outcome.
- **Non-goals**: TODO: define the boundaries.

## Workflow

1. Inspect existing changes and read `docs/STATUS.md`. Check `docs/LESSONS.md` before non-trivial edits.
2. Define observable acceptance criteria. For bugs or new checks, observe the failure first when feasible.
3. Make the smallest correct change. Reuse local conventions and preserve unrelated work.
4. Run focused checks as you go. Fix root causes, then shift left: add the earliest check (type, lint, or test) that catches the class of bug and verify it fails without the fix when feasible.
5. Run `./scripts/check` before claiming completion. Report observed results, skips and remaining uncertainty.

## Judgment

- Challenge assumptions with evidence. Separate observations from inferences.
- Avoid speculative abstractions and dependencies. Plan when risk or uncertainty warrants it.
- Proceed independently on reversible, in-scope decisions. Clarify ambiguity that affects correctness or scope.
- Confirm before breaking public contracts, changing mathematical definitions, adding heavy dependencies or deleting user data, fixtures or test coverage.
- Fail with actionable context. Write persistent files atomically where partial writes would corrupt state.
- Never weaken tests to pass. A written rule is a request, not a check: prefer types, linters, and tests over prose, and delete rules once automated.
- Use concise English in the repository and commits. Match the user's language in chat.

## Shared context

- `docs/STATUS.md` — Replace only when handoff details change. Omit history recoverable from Git (≤ 50 lines).
- `docs/DESIGN.md` — Keep current contracts, architecture and lasting decisions here. Keep temporary plans separate.
- `docs/LESSONS.md` — Record only pitfalls that cannot be automated yet (symptom → cause → interim rule / target check). Delete once automated (≤ 80 lines).
{{BIO_DOCS}}{{BIO_INVARIANTS}}
