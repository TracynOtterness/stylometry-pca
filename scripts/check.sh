#!/bin/bash
# scripts/check.sh: the one check. CI, the Stop hook and you all run this.
# Works from a fresh clone on Ubuntu. Exits non-zero on any failure.
set -euo pipefail
cd "$(dirname "$0")/.."

echo "== python: package imports"
uv sync --frozen
uv run python -c "import stylometry"

echo "== web: install, type-check, build"
cd web
npm ci --no-audit --no-fund
npx tsc --noEmit
npx vite build

echo "== web: acceptance tests (starts its own dev server)"
# In the cloud the browser is preinstalled and CHROMIUM_PATH points at it; locally, download one.
if [ -z "${CHROMIUM_PATH:-}" ]; then npx playwright install --with-deps chromium; fi
npx playwright test --trace off --reporter=line

echo "check.sh: all checks passed"
