# Critic rubric — task 3 (ingredient scaling)

Score each 1–5. Sign-off (`VERDICT: APPROVE`) only if every item is ≥4 and there are no
open blocker findings; otherwise `VERDICT: REVISE`.

1. **Correctness** — `GET /recipes/{id}/scaled?factor=F` returns the recipe with every
   parsable leading quantity multiplied by F; units and names preserved; unknown recipe
   → 404; invalid factor (≤0, non-numeric, absurdly large) → 4xx; stored recipe unchanged.
   Handles integers, decimals, fractions ("1/2 cup"), mixed numbers ("1 1/2 cups"),
   quantities with no unit ("2 eggs") and ingredients with no quantity ("salt to taste").
2. **Tests** — behavioral tests through the HTTP API for the success path and each edge
   case above; they would fail if the scaling logic were wrong.
3. **Clarity** — readable parsing/formatting code, sensible number formatting
   (no "200.0 g", no "0.30000000000000004"), no unrelated changes.
