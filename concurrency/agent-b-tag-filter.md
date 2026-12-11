# Concurrent agent — agent-b-tag-filter (Claude Code subagent, claude-sonnet)

## Prompt given to the agent

```text
You are "Agent B". Work ONLY inside the git worktree recipe-task-b (branch task-b of a FastAPI recipe app). Another agent is working concurrently in a different worktree on a different task; never touch any other directory. Python: job191-week8/.venv/bin/python (use `.../python -m pytest -q`).

Implement task 2 from docs/TASKS.md: "Tag filter — GET /recipes?tag=breakfast returns only recipes with that tag." Without the tag parameter, GET /recipes must behave exactly as before. Add tests to test_main.py. Keep changes minimal and only in main.py and test_main.py. When all tests pass, commit your work on branch task-b with git (`git add -A && git commit -m "..."`) from inside that worktree. Do not push, merge, or rebase. Reply with a short summary and the commit hash.
```

## Agent output (verbatim)

Task 2 (tag filter) is done and committed on branch task-b. Commit hash: 7a82fb6. All 4 tests pass.

- main.py: `GET /recipes` now takes an optional `tag` query parameter. When it is given, only recipes whose tags list contains that exact tag are returned. Without it the endpoint behaves as before.
- test_main.py: added `test_tag_filter`. It checks that a matching tag returns only the matching recipes, an unknown tag returns `[]`, and the unfiltered list still includes everything.
- The commit includes only those two files. Nothing was pushed, merged or rebased.
