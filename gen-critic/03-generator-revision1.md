# Generator — revision 1 (same generator agent, resumed with critic feedback)

## Message sent to the generator (critic feedback relayed)

```text
The coordinator sent a message while you were working:
Critic round 1 says REVISE for your task-c commit. Please revise, keeping to the same rules as before (only main.py and test_main.py in recipe-task-c; use the same Python; commit on task-c when tests pass; no push/merge). The critic's feedback, verbatim:

SCORES: correctness=2/5, tests=2/5, clarity=3/5
VERDICT: REVISE
1. BLOCKER — Mixed numbers are wrong. "1 1/2 cups flour" factor=2 → actual "2 1/2 cups flour", expected "3 cups flour"; factor=3 → "3 1/2 cups" (expected "4 1/2 cups" or 4.5); factor=0.1 → "0.1 1/2 cups flour" (expected 0.15 cups). Regex only matches the first token. Fix: parse optional mixed number (\d+\s+\d+/\d+) before plain fraction/number, compute whole+num/den, scale. Add a test.
2. BLOCKER — No upper bound on factor. factor=1e308 → 200 with "inf g flour"; factor=1e30 → 200 with huge numbers. Expected 422 above a sane cap (e.g. le=1000) and guard against non-finite scaled values. Add a test.
3. MINOR (near-blocker) — Tiny factors produce "0" quantities: factor=1e-9 → "0 g flour", "0 eggs". Fix: enforce a minimum factor (e.g. ge=0.01) or keep significant digits instead of fixed 2 decimals.
4. MINOR — Fraction results shown as decimals ("1/3 cup" x2 → "0.67 cup"); acceptable.
5. MINOR — Tests too thin: add mixed number ("1 1/2 cups" x2 → "3 cups"), factor upper bound (4xx), tiny factor behaviour, decimal quantity at fractional factor, and assert the stored recipe is unchanged for all ingredients.
6. MINOR — ".5 cup", "200g flour" (no space), "1/2cup" are left unchanged; documenting the limitation in a comment is sufficient.

Reply with a short summary of what you changed and the new commit hash.

Address this before completing your current task.
```

## Generator output (verbatim)

Revision for critic round 1 is committed on task-c as cb8e2f3, on top of 5b3f9b0. Not pushed or merged. The worktree is clean and only main.py and test_main.py changed. `.venv/bin/python -m pytest -q` gives 18 passed.

Addressed each point:
1. Mixed numbers: "1 1/2 cups flour" is parsed as whole + fraction before scaling. x2 gives "3 cups flour", x0.1 gives "0.15 cups flour". Tested.
2. Upper bound: factor is now constrained to 0.01..1000 (`ge`/`le`, 422 otherwise). Non-finite scaled values (e.g. a 400-digit quantity that overflows float) leave the ingredient unchanged. Tested with factors 1001 and 1e308, and the huge-quantity case.
3. Tiny quantities: the minimum factor is 0.01, and results too small for 2 decimals use up to 6 decimals instead of "0". "1 egg" x0.01 gives "0.01 egg" and "200 g flour" x0.01 gives "2 g flour". Factors below 0.01 (including 1e-9) return 422. Tested.
4. Fraction results are still shown as decimals (accepted by the critic).
5. Added tests for mixed numbers, tiny factor, decimal quantity at a fractional factor, huge quantity, and that the stored recipe's full ingredient list is unchanged after scaling.
6. Unsupported forms (".5", "200g", "1/2cup") are still left unchanged, and the limitation is documented in a comment above _LEADING_QTY.

Note: the first attempt at this commit failed because of shell quoting; nothing was committed in that attempt, and the commit was redone from a message file.
