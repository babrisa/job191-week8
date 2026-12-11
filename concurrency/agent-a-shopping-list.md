# Concurrent agent — agent-a-shopping-list (Claude Code subagent, claude-sonnet)

## Prompt given to the agent

```text
You are "Agent A". Work ONLY inside the git worktree recipe-task-a (branch task-a of a FastAPI recipe app). Another agent is working concurrently in a different worktree on a different task; never touch any other directory. Python: job191-week8/.venv/bin/python (use `.../python -m pytest -q`).

Implement task 1 from docs/TASKS.md: "Shopping list — GET /shopping-list?ids=1,2,3 merges the ingredients of the given recipes into a de-duplicated list." Decide and test sensible behavior for unknown ids and malformed ids. Add tests to test_main.py. Keep changes minimal and only in main.py and test_main.py. When all tests pass, commit your work on branch task-a with git (`git add -A && git commit -m "..."`) from inside that worktree. Do not push, merge, or rebase. Reply with a short summary and the commit hash.
```

## Agent output (verbatim)

Task 1 is done: `GET /shopping-list?ids=1,2,3` is implemented in `main.py` and committed on branch task-a as b2acfa3. All 7 tests pass (3 existing, 4 new in `test_main.py`). Only `main.py` and `test_main.py` changed.

Behavior I chose:
- **Merging:** ingredients are de-duplicated case-insensitively and whitespace-trimmed, in first-seen order. The first spelling wins ("Milk" beats a later "milk"). Duplicate ids in the query are collapsed.
- **Malformed ids** (`abc`, `1,,2`, an empty string): 400.
- **Unknown id:** 404 for the whole request, with the missing ids listed in the detail. It does not skip them and return a partial list.
- **Missing `ids` param:** 422, from FastAPI's own validation.
- **Response shape:** `{"ids": [...], "ingredients": [...]}`.

The new tests cover merge and de-dup, an unknown id, malformed ids, and a missing param.
