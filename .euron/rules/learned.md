<!-- Written by Euron Code after each task. It is rewritten automatically: put your own rules in
     another file in .euron/rules/. -->

# Learned in this project

- Tests: `echo "PYTEST: $(python3 -m pytest -q 2>&1 | tail -1)"; echo "RUFF: $(python3 -m ruff check src tests 2>&1 | tail -1)"; …` works here (passed 5x, last 2026-12-11). Use it to verify changes.
- Tests: `python3 -m pytest tests/api/ -q 2>&1 | tail -4` works here (passed 4x, last 2026-12-10). Use it to verify changes.
- Lint / type check: `python3 -m ruff check src tests 2>&1 | head -30` works here (passed 2x, last 2026-12-19). Use it to verify changes.
- Lint / type check: `echo "---WEBUI-BUILD---"; cd src/ucies/webui && npx tsc --noEmit 2>&1 | tail -15; cd /Users/bipin/Desktop/projects/ucies` works here (passed 1x, last 2026-12-19). Use it to verify changes.

## Security (Euron Code's quick scan, .euron/security/assessment.md)
- This code base has had: sql built from a string (SEC020). Use parameterised queries (placeholders + parameters), never f-strings, % or + in SQL. Do not add more; fix the existing ones when you touch those files.
