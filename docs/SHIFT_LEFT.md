# Shift-Left Guide

> **Fix the error, then fix the process that let the error slip through.**

Shift-Left starts on **day one**, not only after a bad review:
- **New projects**: Establish contracts, types, linters, and `./scripts/check --strict` up front so invariants are enforced by code from the first commit.
- **Existing projects**: Govern ongoing changes without weakening existing tests; extract enforceable rules out of bloated docs into automated checks instead of copying prose into `AGENTS.md`.
- **After a review mistake**: Patch the bug, then **shift left**—move detection as early as possible so the agent hits a failing build on that *entire class* of bug before you ever review it.

See the ready-to-paste [Agent prompts](../README.md#agent-prompts) in `README.md` for all three workflows.

## Check hierarchy

Move as far up this ladder as practical:

| Priority | Mechanism | Why it beats the layer below |
| --- | --- | --- |
| 1 | **Design / Contract** | Catches state-machine or concurrency flaws before code exists (e.g. explicit contracts in `docs/DESIGN.md`, TLA+ for tricky concurrency). |
| 2 | **Type or lint rule** | Fails immediately on edit/lint, before tests even run (`mypy`, `pyright`, `ty`, `tsc --noEmit`, `ruff`, `clippy`, custom AST rules). |
| 3 | **Structural / invariant test** | Catches an entire *class* of bug across the repo (e.g. "every route must declare `auth`"), not just one instance. |
| 4 | **Point regression test** | Prevents the exact same bug from returning. |
| 5 | **Prose rule** (`AGENTS.md` / `docs/LESSONS.md`) | **A request, not a check.** Reserve strictly for project context, subjective decisions, or temporary items awaiting automation. |

> **A check is only a check when you have seen it fail.** Always verify a new lint rule or test fails *without* the fix (red → green) so you know it is not passing vacuously.

---

## Worked example 1: Endpoint missing permission check (Red → Green)

Suppose an agent adds `@route("/admin/export")` in `src/api.py` without `auth="admin"`, and you catch it in review.

Instead of adding *"Always check permissions on routes"* to `AGENTS.md`, ask:

> *"Fix this and shift left. What earliest check (type, lint, or test) would have caught this class of bug before review? Add it, prove it fails without the fix, and delete any prose rule it replaces."*

1. **Add a static check or structural invariant test**:
   ```python
   # tests/test_api_invariants.py
   def test_admin_routes_require_admin_auth(self) -> None:
       for path, endpoint in api.ROUTES.items():
           self.assertIn(endpoint.auth, {"public", "user", "admin"})
           if path.startswith("/admin/"):
               self.assertEqual(endpoint.auth, "admin")
   ```
   Or wire a small AST lint script into `CUSTOM_CHECKS` in `scripts/check` so it fails even before tests run:
   ```python
   CUSTOM_CHECKS = [[sys.executable, "scripts/check_routes.py"]]
   ```
2. **Prove it fails without the fix (Red)**:
   ```text
   $ ./scripts/check
   [LINT FAIL] src/api.py:45: @route on 'export_users' is missing required auth=...
   [FAIL] scripts/check (full)
   ```
3. **Apply the fix and confirm it passes (Green)**:
   ```text
   $ ./scripts/check --strict
   [PASS] unittest
   [PASS] scripts/check_routes.py
   [PASS] scripts/check (strict)
   ```

---

## Worked example 2: Prune prose once automated

Long instruction files degrade agent compliance. Once a check enforces an invariant, **delete the prose rule** from both `AGENTS.md` and `docs/LESSONS.md`:

```diff
 # docs/LESSONS.md
-### Missing auth on new routes (2026-12-20)
-- **Symptom**: New `/admin/*` endpoint shipped without auth.
-- **Cause**: `@route()` defaulted `auth=None`.
-- **Interim rule**: Always pass `auth=` explicitly (target: AST lint + invariant test).
```

```diff
 # AGENTS.md
-- Always specify `auth=` on every new route and require `auth="admin"` for `/admin/*`.
```

---

## Shared context files & budgets

ShiftWard enforces line limits on generated docs in `./scripts/check` so context stays sharp:

| File | Purpose | Limit | When to update / prune |
| --- | --- | --- | --- |
| `AGENTS.md` | Goals, non-goals, workflow, judgment | ≤ 100 lines | Update when scope or non-automatable judgment changes. Delete any rule once enforced by a check. |
| `docs/DESIGN.md` | System **as it exists today** (contracts, module map, ADRs) | — | Replace obsolete sections rather than appending history. |
| `docs/STATUS.md` | Handoff snapshot that Git cannot easily show | ≤ 50 lines | Replace only when handoff state changes. |
| `docs/LESSONS.md` | Interim staging queue for pitfalls that cannot be automated yet | ≤ 80 lines | Record `Symptom → Cause → Interim rule / Target check`. Delete immediately once automated. |

See [CLI & Gate Reference](REFERENCE.md) for configuring `./scripts/check`, safety guards, and auto-detected stacks.
