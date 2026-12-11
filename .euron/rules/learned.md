<!-- Written by Euron Code after each task. It is rewritten automatically: put your own rules in
     another file in .euron/rules/. -->

# Learned in this project

- Tests: `python3 -m pytest tests/api/ -q 2>&1 | tail -4` works here (passed 4x, last 2026-12-10). Use it to verify changes.
- Tests: `python3 -m ruff check src 2>&1 | tail -2; python3 -m ruff check tests 2>&1 | tail -2; python3 -m pytest -q 2>&1 | tail …` works here (passed 3x, last 2026-12-10). Use it to verify changes.
- Lint / type check: `grep -n "mypy\|cov-fail-under\|ruff" .github/workflows/ci.yaml | head -12; echo "---"; python3 -m mypy src 2>&1 | tail …` works here (passed 1x, last 2026-12-10). Use it to verify changes.
- Lint / type check: `grep -n "ruff" .github/workflows/ci.yaml | head -5; echo ---; sed -n '1,30p' ruff.toml 2>/dev/null || grep -A 30 "\[too…` works here (passed 1x, last 2026-12-10). Use it to verify changes.

## Security (from .euron/security/assessment.md)
- This code base has had: hard-coded password or secret (SEC004). Move the value to an environment variable or secret manager; never commit real credentials. Do not add more; fix the existing ones when you touch those files.
