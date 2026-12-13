# Eventora regression testing update

Merge this update into the existing **updated** Eventora project root. It adds tests, not application changes. The original 42 Python and five JavaScript tests remain in place. New tests add 26 Python cases and five JavaScript cases. These are post-implementation regression tests, not evidence of the original TDD cycle.

## Run on Windows (PowerShell)
From the Eventora project root with the existing virtual environment active:

```powershell
cd backend
python -m pytest -v --cov=eventora --cov-report=term-missing --cov-report=html --junitxml=../docs/regression-backend.xml
cd ..\frontend
npm test
cd ..
```

The backend report includes test names, failures and coverage. Open `backend/htmlcov/index.html` to inspect uncovered statements. Neither suite needs the app server or uses the runtime database. Existing users and bookings are safe.

## Optional actual browser tests

```powershell
python -m pip install playwright
python -m playwright install chromium
cd frontend
npm run build
cd ..
python scripts/regression_browser.py
```

This script launches its own temporary database and local server on a free port and closes both after testing. It does not use your existing admin account or normal port 8000. It checks admin CRUD and seat adjustments, registration, login, search, booking, cancellation, mobile horizontal overflow, and browser errors. Actual execution against the installed React/Tailwind frontend is **not verified in the preparation environment**; run it on your computer. It is not a comprehensive accessibility, performance, or penetration test.

## Requirements mapping

| Assessment requirement | Test files |
|---|---|
| Registration, login, JWT, protected endpoints | test_auth.py, test_requirements_regression.py |
| Admin event CRUD, unique codes, required event data | test_events.py, test_requirements_regression.py |
| Upcoming event list, all search filters | test_events.py, test_requirements_regression.py |
| Strict ticket quantity, past events, exact time, total price, booking record | test_bookings.py, test_integrity.py, test_requirements_regression.py |
| Owner-only cancellation, double cancellation, restored inventory | test_bookings.py, test_requirements_regression.py |
| Add/remove seats, roles, inventory preservation | test_events.py, test_remove_seats.py, test_requirements_regression.py |
| Concurrent booking, cancellation and admin actions; rollback | test_bookings.py, test_integrity.py, test_remove_seats.py, test_requirements_regression.py |
| Persistent database and admin setup | test_integrity.py, test_cli.py |
| UI validation, search encoding, date and currency display | helpers.test.mjs, requirements.test.mjs |
| Actual UI forms and workflows | scripts/regression_browser.py (optional; not yet run) |
| Documentation, Git chronology, AI disclosure and complete chats | Manual review; not established by automated tests |

## Verified results during preparation

68 backend tests passed (97% statement coverage); 10 frontend helper tests passed. See `docs/regression-backend-results.txt` and `docs/regression-frontend-results.txt`. Tested on Linux Python 3.13.5 and Node 22.16.0. Run locally on your Windows Python 3.11 and Node 24 setup to generate your own evidence.

## Submission

If incorporating these new tests into your submission, commit them in the existing Git repository, not a new repository with lost history. Do not claim that these additional regression tests were written before the original implementation. Add the required AI co-author trailer and preserve this complete chat per the assignment. Do not commit passwords, runtime database, virtual environment or node_modules. Review generated reports before including them.
