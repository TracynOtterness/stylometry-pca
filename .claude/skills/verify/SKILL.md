---
name: verify
description: Really run the stylometry viewer and check it works. Use after changing web/ or before saying a viewer task is done.
---

# Verify the viewer

1. Run `bash scripts/check.sh` from the repo root. It must print `check.sh: all checks passed`.
2. To look at the viewer yourself, run `cd web && npx vite --port 5173`, open http://localhost:5173, and check: the points draw, drag rotates, wheel zooms, double-click resets, clicking a point shows its label, the PC breakdown lists loadings with signs, and the colour field recolours the points.
3. Save a screenshot with `cd web && npx playwright test -g "visual check"` and look at `web/test-results/viewer.png` yourself. Say so in your summary.
4. If a step fails, say what failed and the output. Do not change the acceptance tests to make it pass.
