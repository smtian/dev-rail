# AGENTS.md — {{PROJECT_NAME}}

## Snapshot

- **Goal**: TODO: describe the observable outcome.
- **Non-goals**: TODO: define the boundaries.

## Shift-Left Rules (Non-Negotiable)

- **A prose rule is a request; a failing `./scripts/check` is a check.** Never rely on documentation alone for an invariant that code can enforce.
- **Push detection as far left as possible**: design/type → lint/AST rule → structural invariant test → point regression test. Use prose in `AGENTS.md` / `docs/LESSONS.md` only as a temporary last resort.
- **Prove every new check (red → green)**: observe the failure before applying the fix, then confirm it passes. Never weaken tests or checks to go green.
- **Delete prose once automated**: whenever a check enforces a rule, remove the corresponding prose from `AGENTS.md` and `docs/LESSONS.md`.
- **Single completion gate**: never claim work is done until `./scripts/check` passes; report observed results, skips, and remaining uncertainty.

## Workflow

1. Inspect existing changes and read `docs/STATUS.md`. Check `docs/LESSONS.md` before non-trivial edits.
2. Define observable acceptance criteria. For bugs or new checks, observe the failure first when feasible.
3. Make the smallest correct change. Reuse local conventions and preserve unrelated work.
4. Run focused checks as you go. Fix root causes, then shift left so that entire class of bug is caught automatically before review.
5. Run `./scripts/check` before claiming completion.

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
- `docs/LESSONS.md` — Record only pitfalls that cannot be automated yet (symptom → cause → interim rule / target check). Delete once automated (≤ 80 lines).
{{BIO_DOCS}}{{BIO_INVARIANTS}}
