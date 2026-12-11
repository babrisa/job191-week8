# Week 8 Writeup — Agent Orchestration: The Recipe Box Sprint

**Name:** Barış Yıldız
**Orchestrator:** my Claude Code session (Claude Opus). It launched every agent below as a
separate **Claude Code subagent**. Each subagent had its own fresh context window and ran
as a background task, which is Claude Code's equivalent of Antigravity's Agent Manager.
**Result on `main`:** tasks 1, 2, and 3 are merged. `pytest -q` → **22 passed**.

| Folder | Contents |
|---|---|
| [`concurrency/`](concurrency/) | Prompts and final reports of the two parallel agents |
| [`gen-critic/`](gen-critic/) | The rubric and all 6 generator/critic turns, verbatim |

---

## Part I — Concurrent agents (tasks 1 and 2)

**Tasks:** Agent A = task 1, *Shopping list* (`GET /shopping-list?ids=…`). Agent B = task 2,
*Tag filter* (`GET /recipes?tag=…`).

**Worktree setup.** Each agent got its own worktree and branch. Both shared one read-only
virtualenv in the main checkout.
```bash
git worktree add ../recipe-task-a -b task-a
git worktree add ../recipe-task-b -b task-b
```
Both agents were launched in the **same message** as background tasks. Each prompt told the
agent to work *only* in its own worktree, to change only `main.py`/`test_main.py`, to commit
on its branch, and never to push, merge, or rebase. That kept merging in my hands.

**Evidence that they ran concurrently.** Timestamps come from the two subagent transcripts
(UTC):

| Agent | Started | Finished | Commit |
|---|---|---|---|
| A — shopping list | 19:39:37.943 | 19:39:50.818 | `b2acfa3` (4 new tests) |
| B — tag filter | 19:39:37.947 | 19:39:48.107 | `7a82fb6` (1 new test) |

The two runs overlap almost completely. Agent B started 4 ms after Agent A.

**Collisions and risks.**
- **No collision during the work.** Each worktree has its own files and its own `recipes.db`
  (the DB path is relative to `main.py`), so the agents' test runs couldn't interfere.
  Running both in one checkout would have shared both the source files and the SQLite file.
- **Collision at merge time.** `task-b` merged cleanly. Merging `task-a` then produced a
  **conflict in `test_main.py`**, because both agents had appended tests at the same
  end-of-file position. I resolved it by keeping both blocks, re-ran the suite (8 passed), and
  committed the merge (`e2d6a46`). `main.py` auto-merged, because one agent edited
  `list_recipes` and the other appended a new route.
- **Semantic risk the VCS can't see.** Both features touch `GET /recipes`-adjacent behavior. If
  Agent A had added a route like `/recipes/shopping-list`, it would have had to be declared
  before `/recipes/{recipe_id}`. Git would merge that without complaint, and only the tests
  would catch it. "Independent tasks" means independent *files and behavior*, not just
  different tickets.
- **Mitigation I'd use next time.** Have each agent put its tests in its own file
  (`tests/test_shopping_list.py`), which removes the append-conflict hotspot. Merge one
  branch, then rebase the other onto it and re-run CI before merging, rather than resolving
  blind.

## Part II — Generator–critic loop (task 3, ingredient scaling)

**Setup.**
- **Generator:** one Claude Code subagent (claude-haiku), resumed for each revision so it
  kept its own context. I chose a smaller model on purpose, because a generator that gets
  everything right first time makes a weak loop.
- **Critic:** a fresh read-only subagent each round (claude-sonnet). It was allowed to run the
  tests and probe the API but never to write files.
- **Rubric:** [`gen-critic/RUBRIC.md`](gen-critic/RUBRIC.md) covers correctness, tests, and
  clarity, each scored 1–5. Sign-off requires every score ≥4 and no open blocker. I relayed
  each critic report to the generator verbatim.

| Round | Generator commit | Critic verdict | Scores (C/T/Cl) | Key findings |
|---|---|---|---|---|
| 0 → critic 1 | `5b3f9b0` | **REVISE** | 2/2/3 | **Blocker:** `"1 1/2 cups flour"` ×2 → `"2 1/2 cups"` (expected `"3 cups"`). **Blocker:** `factor=1e308` → 200 with `"inf g flour"`. `factor=1e-9` → `"0 eggs"`. Thin tests. |
| rev 1 → critic 2 | `cb8e2f3` | APPROVE, with findings | 4/4/4 | `"1 / 2 cup"` ×2 → `"2 / 2 cup"` (wrong). Two-decimal rounding changes `"2.675 g"` even at factor 1. Missing boundary and zero-denominator tests. |
| rev 2 → critic 3 | `1193fd8` | **APPROVE** (sign-off) | 4/4/4 | All round-2 findings resolved. Only a contrived input remains: `"1 1/2 / 3"`. |

**Why there was a second revision after an approval.** Critic 2 approved under the rubric.
However, its finding #1 was a silently wrong quantity, which the rubric's correctness
criterion is meant to exclude. As supervisor I sent the round-2 findings back for one more
revision. This was my call, not the critic's, and the files above show exactly that.

**What changed across the rounds.**
- The parser went from "first number token" to a regex for mixed numbers, fractions, and
  decimals, with a negative lookahead so spaced slashes are left alone.
- `factor` is now bounded (`Query(ge=0.01, le=1000, allow_inf_nan=False)`), and results are
  checked with `math.isfinite`.
- Formatting stopped losing precision: factor 1 returns the text unchanged, and there's no
  `200.0` or float noise.
- Tests grew from 5 to 14 behavioral HTTP tests.

**Remaining known risk.** Critic 3's minor finding, `"1 1/2 / 3"` at factor 2 →
`"2 1/2 / 3"`, comes from regex backtracking on a contrived input. Unicode fractions (`½`)
and units are not pluralized. These are documented and left as follow-ups.

## Autonomy levels and supervision

| Agent | Autonomy | How I supervised |
|---|---|---|
| A, B (parallel) | Edit + run tests + `git commit` inside **their own worktree only**. No push, merge, or rebase. | Read each diff, merged myself, resolved the conflict, and re-ran the full suite on `main`. |
| Generator | Same as A/B, in `recipe-task-c` | Every revision was gated by a critic verdict, and I re-ran the tests myself after each one (22 passed). |
| Critic | **Read-only**: may run tests and probes, never writes | Rubric-bound output format. I checked that its findings were concrete inputs with actual vs expected values, not opinions. |

No agent had network, push, or GitHub access. Integration into `main` was always a human
(orchestrator) step.

## What I learned
Running agents concurrently is easy. Integrating their work is the hard part: the parallel
runs took ~13 seconds, and the only real problem showed up afterwards as a merge conflict in a
shared test file. Worktrees remove *runtime* interference but not *integration* risk, so the
task split should be designed around files and behavior, not just tickets. The
generator–critic loop was only as good as the rubric and the critic's habit of probing with
concrete inputs. That habit is what caught the mixed-number bug the generator's own green
tests hid. The loop also needs a human-defined stopping rule: the critic approved once with
a real wrong-output case still open, and deciding whether that's "good enough" stayed a
supervision decision.
