# Critic — round 1 (read-only Claude Code subagent, claude-sonnet)

## Prompt given to the agent

```text
You are the CRITIC agent. Do not edit any files. Review the latest commit on branch task-c in the git worktree recipe-task-c (use `git -C <that path> show HEAD`, read main.py/test_main.py there). You may run the tests and quick probes with job191-week8/.venv/bin/python (e.g. `cd` to the worktree and run `-m pytest -q`, or a short python -c script that imports main and uses fastapi.testclient.TestClient) — but never write files into the worktree.

The task is task 3 in docs/TASKS.md (ingredient scaling). Judge the work strictly against the rubric in job191-week8/gen-critic/RUBRIC.md. Actively probe edge cases from the rubric and report concrete inputs with actual vs expected output.

Output format:
SCORES: correctness=N/5, tests=N/5, clarity=N/5
VERDICT: APPROVE or REVISE
FINDINGS: numbered list, each with severity (blocker/minor), the concrete failing input → actual vs expected, and the required fix.
```

## Agent output (verbatim)

SCORES: correctness=2/5, tests=2/5, clarity=3/5
VERDICT: REVISE

Tests pass (13 passed). Probes were run through the HTTP API against a probe recipe. Nothing was written to the worktree.

FINDINGS:
1. BLOCKER, mixed numbers are wrong. The rubric requires "1 1/2 cups" to be handled.
   - Input: ingredient "1 1/2 cups flour", factor=2. Actual: "2 1/2 cups flour". Expected: "3 cups flour".
   - Input: same ingredient, factor=3. Actual: "3 1/2 cups flour". Expected: "4 1/2 cups".
   - Input: same ingredient, factor=0.1. Actual: "0.1 1/2 cups flour". Expected: "0.15 cups".
   - Cause: the regex only matches the first token, so the fraction part is left unscaled. This silently returns wrong quantities.
   - Fix: parse an optional mixed-number form, `\d+\s+\d+/\d+`, before the plain fraction or number. Compute whole + num/den, then scale. Add a test.
2. BLOCKER, no upper bound on factor. The rubric requires absurdly large factors to give a 4xx.
   - Input: factor=1e308. Actual: 200 OK, with ingredients like "inf g flour" and 100-plus digit numbers.
   - Input: factor=1e30. Actual: 200 OK with "1000000000000000019884624838656 1/2 cups flour".
   - Expected: 422 for factors above a sane cap (for example `le=1000`). Also guard against a non-finite scaled value.
   - Only inf/nan and values ≤0 are rejected today. Fix: add `le=` to the Query and add a test for it.
3. MINOR but near-blocker, tiny factors give a "0" quantity.
   - Input: factor=1e-9. Actual: "0 g flour", "0 eggs". A factor that is positive but tiny produces a nonsense recipe.
   - Rounding to 2 decimals also makes 0.01-level factors lossy: "0.1 tsp" at factor 0.1 gives "0.01 tsp".
   - Fix: set a minimum factor (`ge=`, for example 0.01), or keep significant digits instead of fixed 2 decimals.
4. MINOR, fraction results are shown as decimals, and some are lossy.
   - "1/3 cup" at factor 2 gives "0.67 cup". "1/2 cup" at factor 3 gives "1.5 cup".
   - Acceptable under the rubric, since only sensible formatting is required, but the unit is not pluralised ("2 egg" from "1 egg", "1.5 cup").
5. MINOR, tests are too thin for the rubric.
   - There is no mixed-number test, which is why finding 1 slipped through.
   - There is no test for a too-large factor.
   - There is no test for "2 eggs" scaled by a non-integer factor, and none for a decimal quantity such as "1.5 tsp" at a fractional factor.
   - Only a single 200-OK path asserts the stored recipe is unchanged, and it checks only index 0.
   - Required fix: add behavioral tests for mixed numbers (assert "1 1/2 cups" at factor 2 gives "3 cups"), for the factor upper bound (4xx), and for the tiny-factor behaviour.
6. MINOR, the regex does not cover some leading-quantity forms.
   - ".5 cup sugar" is left unchanged.
   - "200g flour" (no space) is left unchanged.
   - "1/2cup" is left unchanged.
   - These are arguably out of scope given TASKS.md ("200 g flour"). Documenting that limitation in a comment is sufficient.

POSITIVE:
- Integers, decimals, simple fractions, no-unit quantities ("2 eggs"), and no-quantity ("salt to taste") all work.
- 404 for an unknown recipe works.
- 422 for 0, negative, non-numeric, inf, and a missing factor works.
- Stored recipe is not mutated.
- Number formatting is clean (no "200.0 g", no float noise).
- Code is small and readable, with no unrelated changes.
- The "3/0" divide-by-zero case is guarded.
- Whitespace-prefixed ingredients are preserved.
