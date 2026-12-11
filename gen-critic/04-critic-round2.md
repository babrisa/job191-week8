# Critic — round 2 (fresh read-only Claude Code subagent, claude-sonnet)

## Prompt given to the agent

```text
You are the CRITIC agent. Do not edit any files. Review branch task-c in the git worktree recipe-task-c — the whole task-3 change is `git -C <that path> diff e2d6a46 HEAD`; the previous critic's findings are in job191-week8/gen-critic/02-critic-round1.md. You may run the tests and quick probes with job191-week8/.venv/bin/python (cd to the worktree, `-m pytest -q`, or a short python -c script using fastapi.testclient.TestClient on main.app) — but never write files into the worktree.

Judge strictly against the rubric in job191-week8/gen-critic/RUBRIC.md. Check whether every round-1 finding is resolved, then actively probe for NEW problems introduced by the revision (e.g. regex edge cases like "1 1/2" vs "11/2", "1-2 cloves", numbers inside ingredient names, whitespace preservation, formatting of results like 2.5/3 or 1/3*3, boundary factors 0.01 and 1000).

Output format:
SCORES: correctness=N/5, tests=N/5, clarity=N/5
VERDICT: APPROVE or REVISE
ROUND-1 FINDINGS: status of each (resolved / not resolved)
NEW FINDINGS: numbered list, each with severity (blocker/minor), concrete input → actual vs expected, required fix.
```

## Agent output (verbatim)

SCORES: correctness=4/5, tests=4/5, clarity=4/5
VERDICT: APPROVE

I ran the test suite (18 passed) and probed `_scale_ingredient` directly with a short script. I did not probe through the HTTP API. Nothing was written to the worktree.

ROUND-1 FINDINGS:
1. Mixed numbers: resolved. "1 1/2 cups flour" gives "3 cups flour" at factor 2 and "0.15 cups flour" at factor 0.1. "11/2 cups" at factor 2 gives "11 cups", which is correct because the regex reads "11/2" as a single fraction and scales it. "1  1/2" (double space) and "1<tab>1/2" also work. Whitespace is preserved ("   1 1/2   cups" gives "   3   cups").
2. Upper bound on factor: resolved. `Query(ge=0.01, le=1000, allow_inf_nan=False)` rejects 1001, 1e308, inf and nan with 422. The scaled result is also guarded by `math.isfinite`.
3. Tiny factors: resolved. Factors below 0.01 return 422. At 0.01, "1 egg" gives "0.01 egg". A value that would round to "0" falls back to six decimals, for example "1/3 cup" at 0.01 gives "0.003333 cup".
4. Fractions shown as decimals: acceptable under the rubric ("1/3 cup" at factor 2 gives "0.67 cup"). Pluralisation is not handled, which is out of scope.
5. Test gaps: resolved. There are now tests for mixed numbers, the factor bounds, a tiny quantity, a decimal quantity at a fractional factor, a huge-quantity overflow, and the stored recipe staying unchanged across several ingredients.
6. Regex scope: resolved. The comment above `_LEADING_QTY` states that "200g" and ".5" are not scaled, which was what I asked for.

NEW FINDINGS (none is a blocker):
1. Minor: a spaced fraction is partly scaled. "1 / 2 cup" at factor 2 gives "2 / 2 cup". The "1" is read as a bare number and the "/ 2" is left alone, so the result is wrong. The input is unusual, and no test or TASKS.md example uses it. Optional fix: add a negative lookahead `(?!\s*/)` after the number, so such lines are left unchanged.
2. Minor: two-decimal rounding changes the quantity even at factor 1. "2.675 g" at factor 1 gives "2.67 g". Optional fix: keep more significant digits, or document the limitation.
3. Minor: "1-2 cloves garlic" is left unchanged because a range is not a leading quantity. It is not wrong, but a one-line comment would make it clear this is deliberate.
4. Minor: "1 3/2 cup" (an improper fraction inside a mixed number) at factor 2 gives "5 cup", which is arithmetically correct.
5. Minor: the test for a zero denominator is missing. "1 1/0 cup" is returned unchanged by the code, but no test covers it.
6. Minor: `test_scaled_recipe_bad_factor_422` checks 1001 and 0.001 but not the exact boundaries, so 0.01 and 1000 are checked only indirectly. The tiny-quantity test does hit 0.01.

Every rubric item is at 4 or above and there are no open blockers, so I approve.
