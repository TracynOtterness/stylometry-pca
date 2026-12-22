# stylometry-pca

Python package in `src/stylometry` (uv-managed) and a Vite + TypeScript viewer in `web/`.
Only record what the code can't tell you.

## Commands
- Full check, same as CI: `bash scripts/check.sh`. Run it before you say a task is done.
- Viewer e2e only: `cd web && npm run test:e2e`.

## Rules
- Run `scripts/check.sh`, not individual tools. It starts its own services and fails loudly, which is what the Stop hook and CI rely on. A rule here exists so a green check means the work is done.
- Acceptance tests in `web/tests/e2e` are the spec for the viewer. Change a test only with the owner's approval, because the test is what says the work is right.
- Labels never shape the fit. They only colour plots and scores after the fit (README: method principles). This keeps the method open-set.
- Never commit corpora, `.parquet` outputs, or any `.env` file. Secrets go in environment variables, not files.
