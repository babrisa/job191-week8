# Generator — revision 2 (same generator agent, resumed with critic round-2 findings)

## Message sent to the generator (critic feedback relayed)

```text
The coordinator sent a message while you were working:
Critic round 2 APPROVED your revision (correctness 4/5, tests 4/5, clarity 4/5) but listed new findings. As supervisor I want one more revision because finding 1 produces a wrong quantity. Same rules as before (only main.py and test_main.py in recipe-task-c; same Python; commit on task-c when tests pass; no push/merge). Critic round 2 findings, verbatim:

1. Minor — Spaced fraction partially scaled: "1 / 2 cup" factor 2 → "2 / 2 cup". The "1" is treated as a bare number and "/ 2" is left untouched, giving a wrong result. Fix (optional): add a negative lookahead `(?!\s*/)` after the number so such lines are left unchanged.
2. Minor — 2-decimal rounding changes quantity even at factor 1: "2.675 g" → "2.67 g". Fix: keep more significant digits or document the limitation.
3. Minor — "1-2 cloves garlic" is left unchanged (range not a leading quantity) — fine, but a one-line comment would make it explicit.
4. Minor — "1 3/2 cup" x2 → "5 cup", arithmetically correct.
5. Minor — no test for zero denominator ("1 1/0 cup" is returned unchanged but untested).
6. Minor — bad-factor test checks 1001 and 0.001 but not the exact boundaries 0.01 and 1000.

Please fix 1, 2 (choose: don't change values at factor 1 / preserve precision), 3 (comment), 5 and 6 (tests). Reply with a short summary and the new commit hash.

Address this before completing your current task.
```

## Generator output (verbatim)

Round-3 revision is committed on task-c as 1193fd8, on top of cb8e2f3. Not pushed or merged. Worktree is clean, only main.py and test_main.py changed, and `.venv/bin/python -m pytest -q` gives 22 passed.

Changes:
1. Spaced slash: a negative lookahead `(?!\s*/)` after the quantity means "1 / 2 cup sugar" is left unchanged instead of becoming "2 / 2 cup". Tested.
2. Precision: factor 1 returns the ingredient unchanged, so "2.675 g" and "1/3 cup" keep their exact text. Other factors format with up to 6 decimals instead of 2, so precision is kept. The 2-decimal rounding is gone.
3. Comment above _LEADING_QTY now lists unsupported forms, including ranges like "1-2 cloves garlic".
4. "1 3/2 cup" x2 → "5 cup" is arithmetically correct and left as is.
5. Tests added for zero denominator ("1 1/0 cup milk" and "1/0 cup water" stay unchanged).
6. Tests added for the exact boundaries: factor 0.01 gives "0.01 egg" and factor 1000 gives "1000 egg".

Note: the earlier tests for 1e-9, 0.001, 1001 and 1e308 still return 422. The tiny-quantity behaviour changed slightly: values now show up to 6 decimals, so an input smaller than 0.0000005 after scaling can still display as "0".
