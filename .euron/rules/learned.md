<!-- Written by Euron Code after each task. It is rewritten automatically: put your own rules in
     another file in .euron/rules/. -->

# Learned in this project

- Tests: `echo "PYTEST: $(python3 -m pytest -q 2>&1 | tail -1)"; echo "RUFF: $(python3 -m ruff check src tests 2>&1 | tail -1)"; …` works here (passed 5x, last 2026-12-11). Use it to verify changes.
- Tests: `python3 -m pytest tests/api/ -q 2>&1 | tail -4` works here (passed 4x, last 2026-12-10). Use it to verify changes.
- Lint / type check: `find . -type d -name "__pycache__" -exec rm -rf {} + 2>/dev/null; echo "pycache: done"; rm -f .coverage .mypy_cache -rf…` works here (passed 1x, last 2026-12-11). Use it to verify changes.
- Lint / type check: `git add -A && git commit -m "P4-15: REQ→test traceability check added, T9 expanded for LAW-035 - scripts/check_traceabi…` works here (passed 1x, last 2026-12-11). Use it to verify changes.

## Security (from .euron/security/assessment.md)
- This code base has had: hard-coded password or secret (SEC004). Move the value to an environment variable or secret manager; never commit real credentials. Do not add more; fix the existing ones when you touch those files.
