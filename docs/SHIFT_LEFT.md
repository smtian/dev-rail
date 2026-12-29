# Shift-left guide

**Fix the mistake. Then ask where the project could have caught it earlier.**

A review comment helps the agent in the current conversation. A check committed to the repo can help the next contributor, even in a fresh session. ShiftWard gives those checks a common entry point, `./scripts/check`. You and your agent decide what the project needs to enforce.

## What deserves a check?

Start with the failure you observed. What rule would have prevented it? Can you give an example that should pass and one that should fail?

A recurring mistake or a costly one-off failure is worth a reliable check. For a typo in an isolated comment, fixing the typo is usually enough. If the same typo breaks a public command in several examples, running those examples may be worth the effort.

On a new project, start with the first contract you can test. On an existing one, run the current suite and look for gaps before adding more tools. See the [agent prompts](../README.md#agent-prompts).

## How early can you catch it?

Pick the simplest reliable option that fits the codebase.

| Mechanism | Example | When it helps |
| --- | --- | --- |
| Design or type | Require an access level when registering a route. | The API can make an omission impossible or immediately visible. |
| Lint rule | Flag calls that omit a required argument. | The relevant pattern is unambiguous in the source. |
| Test across the project | Check every registered admin route. | The rule depends on the assembled application. |
| Focused regression test | Verify that a regular user gets a 403 from the export endpoint. | The exact behavior matters, or a broader rule would reject valid cases. |

An earlier check must still test the right thing. A required argument catches missing declarations. A request-level test can also catch a server that ignores those declarations. Keep both when each catches a different failure.

## Try it in a scratch repo

This example uses Python's built-in `unittest` runner. It models an app where each route maps to a required access level. It checks declarations only.

Start in a new, empty directory with ShiftWard installed.

```sh
git init
shiftw init
mkdir tests
```

Create `routes.py` with one missing declaration.

```python
ROUTES = {"/admin/export": None, "/help": "public"}
```

Create `tests/test_routes.py`. The generated check script discovers this test automatically in a project without `pyproject.toml`.

```python
import unittest
from routes import ROUTES


class RouteTests(unittest.TestCase):
    def test_admin_routes_require_admin_access(self):
        for path, access in ROUTES.items():
            if path.startswith("/admin/"):
                self.assertEqual(access, "admin", path)
```

1. **Reproduce the failure.** Run `./scripts/check`. Check that the assertion names `/admin/export`. An import error would tell you nothing about the rule.
2. **Fix the route.** Replace `None` with `"admin"` in `routes.py`. Run the same command again. The test passes and the public route stays public.
3. **Try another route.** Append `ROUTES["/admin/import"] = None` to `routes.py`. Run the command again. The unchanged test now flags `/admin/import`.
4. **Finish setup.** Give the new route admin access, fill in the goals and non-goals in `AGENTS.md`, and run `./scripts/check --strict`.

The pre-commit hook runs `--fast`, which skips project tests. Run the full command before review. If your project already runs a test suite, put the new test there and confirm it actually runs. Register any missing command in [CUSTOM_CHECKS](REFERENCE.md#custom-checks--environment).

## What stays in the docs?

Remove a reminder when a check fully enforces it. Keep the reason behind the decision and any exceptions the check cannot cover. For example, the route test can replace a reminder to declare admin access. The reason exports are restricted still belongs in the design notes.

| Generated file | What to keep | Default limit |
| --- | --- | --- |
| `AGENTS.md` | Goals, boundaries, workflow, and decisions that require judgment | 100 lines |
| `docs/DESIGN.md` | Current contracts, architecture, and reasons for lasting decisions | No limit |
| `docs/STATUS.md` | Handoff details that Git cannot easily show | 50 lines |
| `docs/LESSONS.md` | Unresolved pitfalls, temporary guidance, and the next check to try | 80 lines |

When a lesson becomes testable, reproduce the failure, verify the fix, and remove the covered guidance. Keep any unresolved part specific enough for the next contributor to act on.
