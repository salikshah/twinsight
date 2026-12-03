# Conventions

## Guards (added after a mistake repeated)
- Before calling UI work done, render it in the browser at 390px and 1280px and check overflow, clipped text, overlap and contrast.

## Verification gates
- Real gates, run on the final tree: `python3 -m pytest -q` (70 tests) and `python3 -m compileall -q twinsight tests`.
- Judge-facing HTML (`reports/SUBMISSION.html`, `audit/review_sheet.html`) is rendered at 390px and 1280px before it is called done.
- `pyproject.toml` configures no linter and ruff is not installed in this image, so there is no lint gate. Do not treat a missing tool as a failed check; use an `ast` scan for dead imports if that check is needed.
- Report a test, build or fix as passing only after running it in the same task; quote the command and its result, and write "Not verified:" otherwise.
