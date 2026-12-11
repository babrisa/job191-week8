# Generator — initial attempt (Claude Code subagent, claude-haiku)

## Prompt given to the agent

```text
You are the GENERATOR agent. Work ONLY inside the git worktree recipe-task-c (branch task-c of a FastAPI recipe app). Python: job191-week8/.venv/bin/python (run tests with `.../python -m pytest -q`).

Implement task 3 from docs/TASKS.md: "Ingredient scaling — GET /recipes/{id}/scaled?factor=2 returns the recipe with quantities scaled (assume ingredients like "200 g flour")." Add tests to test_main.py. Only change main.py and test_main.py. When tests pass, commit on branch task-c (`git add -A && git commit -m "..."`). Do not push or merge.

A critic agent will review your work and you may be asked to revise. Reply with a short summary and the commit hash.
```

## Agent output (verbatim)

Task 3 (ingredient scaling) is done and committed on branch task-c as 5b3f9b0. Not pushed or merged.

Changes (only main.py and test_main.py):
- main.py: new GET /recipes/{recipe_id}/scaled?factor=N endpoint. It returns the recipe (id, title, ingredients, tags) with each ingredient's leading quantity multiplied by factor. Quantities can be integers, decimals or simple fractions ("1/2 cup milk" becomes "1 cup milk"). Ingredients with no leading number are unchanged. Results are formatted to at most 2 decimals with trailing zeros stripped. factor is required and must be finite and > 0 (otherwise 422). Unknown ids return 404 through the existing get_recipe. The stored recipe is not modified.
- test_main.py: 5 new tests covering doubling with mixed quantities, fractional factor, non-quantity ingredients left alone, 404, and invalid/missing factor (422).

Result: `.venv/bin/python -m pytest -q` gives 13 passed (8 existing, 5 new).

Design choices a critic may want to check: factor is required rather than defaulting to 1, and a quantity like "200g" (no space) is not scaled because the number must be followed by whitespace or end of string.
