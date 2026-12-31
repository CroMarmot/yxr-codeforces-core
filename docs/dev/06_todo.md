# TODO

## Exception hierarchy (ruff TRY002)

The code currently raises `Exception(...)` directly in several places (`codeforces_core/httphelper.py`, `codeforces_core/url.py`, and e2e tests), so ruff rule TRY002 is temporarily ignored globally.

Follow-up plan:

- Add `codeforces_core/errors.py` with a `CodeforcesError(Exception)` base class
- Split exceptions by semantics (session not initialized, invalid arguments, page parsing failure, etc.)
- Replace existing `raise Exception(...)` calls, update callers and tests, then re-enable the TRY002 check
