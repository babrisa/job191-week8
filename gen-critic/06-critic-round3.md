# Critic — round 3 (fresh read-only Claude Code subagent, claude-sonnet) — sign-off

## Prompt given to the agent

```text
You are the CRITIC agent. Do not edit any files. Review branch task-c in the git worktree recipe-task-c — the whole task-3 change is `git -C <that path> diff e2d6a46 HEAD`, and the latest revision is `git -C <that path> show HEAD`. Previous critic reports: job191-week8/gen-critic/02-critic-round1.md and 04-critic-round2.md. You may run the tests and quick probes with job191-week8/.venv/bin/python (cd to the worktree, `-m pytest -q`, or a short python -c script using fastapi.testclient.TestClient on main.app, preferably through the HTTP API) — but never write files into the worktree.

Judge strictly against job191-week8/gen-critic/RUBRIC.md. Check every round-2 finding, and probe for regressions from this revision (number formatting like "200.0", float noise such as 0.1*3, factor=1 behaviour, factor 2.5 on "1/3 cup", whitespace preservation, the new negative lookahead).

Output format:
SCORES: correctness=N/5, tests=N/5, clarity=N/5
VERDICT: APPROVE or REVISE
ROUND-2 FINDINGS: status of each
NEW FINDINGS: numbered list (severity, input → actual vs expected, fix), or "none".
```

## Agent output (verbatim)

SCORES: correctness=4/5, tests=4/5, clarity=4/5
VERDICT: APPROVE

I ran the suite (22 passed) and probed `_scale_ingredient` directly through a short `-I` script. I did not go through the HTTP API for these probes. Nothing was written to the worktree.

ROUND-2 FINDINGS:
1. Spaced fraction ("1 / 2 cup" → "2 / 2 cup"): resolved. It is now left unchanged. "2/ 3 cup", "1\t/2", "1/2/3 cup" and "1.5/2 cup" are also unchanged. A new test covers the plain spaced-slash case.
2. Rounding at factor 1 ("2.675 g" → "2.67 g"): resolved. Factor 1 returns the original text exactly, and formatting now keeps up to 6 decimals. "2.675 g" at factor 1.0000001 gives "2.675 g".
3. Range "1-2 cloves": resolved. The comment above `_LEADING_QTY` now names ranges as unsupported.
4. Improper fraction inside a mixed number ("1 3/2 cup" at factor 2 → "5 cup"): the output is arithmetically correct, so nothing to fix.
5. Missing zero-denominator test: resolved. `test_scaled_recipe_zero_denominator_left_unchanged` covers "1 1/0 cup milk" and "1/0 cup water".
6. Missing boundary tests for factors 0.01 and 1000: resolved. `test_scaled_recipe_factor_boundaries_accepted` covers both.

Probes of this revision's regression risks:
- Number formatting and float noise: "200 g flour" ×1.5 gives "300 g flour". "0.1 kg x" ×3 gives "0.3 kg x", with no 0.30000000000000004. "3 eggs" ×0.1 gives "0.3 eggs". No "200.0" appears anywhere.
- Fractions: "1/3 cup" ×2.5 gives "0.833333 cup" and ×2 gives "0.666667 cup". These are correct and noise-free, just long.
- Whitespace: "  1 1/2   cups" ×2 gives "  3   cups", so leading and inner whitespace is preserved.
- Boundaries and odd input: "1 egg" ×1000 gives "1000 egg". "1e5 g" is unchanged.
- Factor 1: "1 1/2" returns the original text.
- Negative lookahead: it works for the simple cases above. One backtracking hole remains (finding 1 below).

NEW FINDINGS:
1. Minor: "1 1/2 / 3" at factor 2 → "2 1/2 / 3"; expected unchanged. The mixed-number alternative is rejected by the `(?!\s*/)` lookahead. The regex then backtracks to the bare "1", which passes because " 1/2" does not start with a slash. The result is a partly scaled quantity, the same class of bug the lookahead was added to prevent. It needs a contrived input and has no test. Fix: stop the bare-number alternative from matching when a fraction follows, e.g. add `(?!\s+\d+/\d+)` after `\d+(?:\.\d+)?`.
2. Minor: no test for factor 1 with a spaced slash, for the backtracking case above, or for results where float noise could appear (e.g. 0.1×3 through the API). Behavior is correct today, so this is only a coverage gap.
3. Cosmetic: "1/3 cup" ×2 gives "0.666667 cup", where the previous revision gave "0.67". The 6-decimal choice trades readability for precision. This is acceptable under the rubric, since there is no "200.0" or float noise.

No blockers. Every rubric item is at 4 or above.
