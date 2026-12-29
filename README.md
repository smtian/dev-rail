# ShiftWard

**Catch it in review once. Let your repo catch it next time.**

ShiftWard gives your coding agent a short `AGENTS.md` and one command to run before review, `./scripts/check`. The agent turns recurring mistakes into checks that stay in the repo, ready for the next change, session, or agent.

[![CI](https://github.com/smtian/shift-ward/actions/workflows/ci.yml/badge.svg)](https://github.com/smtian/shift-ward/actions/workflows/ci.yml)
[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE)

## One review, two endpoints

You catch a missing permission declaration on `/admin/export`. The agent fixes it. What happens when it adds `/admin/import` next week?

Ask the agent to **shift left**. Move the check from human review to the earliest point where the agent can catch the mistake.

> Add a check that every registered `/admin/` route declares admin access. Show it failing on the current code, fix the route, then run `./scripts/check` again.

Here’s the test method from a [small Python example](docs/SHIFT_LEFT.md#try-it-in-a-scratch-repo) where each route maps to an access level.

```python
def test_admin_routes_require_admin_access(self):
    for path, access in ROUTES.items():
        if path.startswith("/admin/"):
            self.assertEqual(access, "admin", path)
```

Next week, the agent runs `./scripts/check` and sees the new omission before you open the diff.

```text
$ ./scripts/check
...
AssertionError: None != 'admin' : /admin/import
...
[FAIL] unittest failed
[FAIL] scripts/check (full)
```

**Your agent writes the project-specific rule. ShiftWard runs it alongside your existing checks.** Once the check covers the rule, remove the duplicate reminder from `AGENTS.md`. Keep the context that helps people and agents make decisions.

## Quick start

ShiftWard needs Python 3.7+ and Git. Project checks use your own tools.

```sh
curl -fsSL https://senmao.org/shiftw.py | python3 -
```

[Review the installer](scripts/install.py) · [Other installation options](docs/REFERENCE.md#installation)

From the root of a Git repository, run the following commands.

```sh
shiftw init --dry-run
shiftw init
```

Existing files are preserved by default. If the preview skips an existing `scripts/check`, review that script before running it. [First-run guidance](docs/REFERENCE.md#first-run) covers existing setups and Windows.

Run `./scripts/check`. **Seeing `[PARTIAL]` on a fresh repo?** Read the `[SKIP]` lines. If no project checks were detected, add your first test or configure `CUSTOM_CHECKS` in `scripts/check`. Fill in the goals in `AGENTS.md`, then run `./scripts/check --strict` to verify setup.

## Agent prompts

**Set up a project**

> Inspect the relevant docs, tests, and CI. Fill in the project goals and boundaries in `AGENTS.md`. Check which commands `./scripts/check` already runs, add anything missing without weakening existing checks, and report the result of `./scripts/check --strict`.

**When you catch a mistake**

> Fix this and shift left. What's the earliest reliable check that would catch the same mistake elsewhere? Show it failing before the fix and passing afterward. Remove any reminder it fully replaces.

## What runs when

| When | Command | What it checks |
| --- | --- | --- |
| At commit, when the hook is enabled | `./scripts/check --fast` | Docs, staged file safety, and optional Ruff on working copies of staged Python files |
| Before review | `./scripts/check` | Docs, tracked file safety, detected project commands, and custom checks. With skips and no failures, `PARTIAL` exits 0. |
| In the optional GitHub Actions workflow | `./scripts/check --strict` | Full checks. Skips and unfilled `AGENTS.md` placeholders fail the run. |

Use `shiftw init --ci` to include the workflow. ShiftWard skips it for an unfamiliar `scripts/check`. ShiftWard detects common Python, Go, Rust, and Node.js checks. You can add commands for any stack.

## Upgrading

Run `shiftw update` to update the CLI. In each initialized repo, preview `shiftw update-gate --dry-run`, then run `shiftw update-gate` to get the new checks. Your docs, custom hook, and CI stay in place. See the [upgrade notes](docs/REFERENCE.md#existing-projects--upgrading-the-gate) for Ruff and nested Python tests.

## Learn more

- [Shift-left guide](docs/SHIFT_LEFT.md) — Choose between a type, a lint rule, and a test. Keep agent instructions short.
- [CLI and configuration](docs/REFERENCE.md) — Customize checks, integrate hooks, use `--bio`, upgrade, or undo setup.
- [Contributing](CONTRIBUTING.md) · [Changelog](CHANGELOG.md) · [MIT license](LICENSE)
