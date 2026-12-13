# Eventora – Final Test Report

**Assessment:** Incubyte Software Craftsperson Apprenticeship – Event Ticket Booking System  
**Verification:** 13 December 2026, local Windows environment  
**Status:** All executed automated checks passed after the browser test locator correction.

## 1. Execution environment

- Windows (win32), Python 3.11.3
- pytest 9.0.2, pytest-cov 7.0.0
- Node.js 24.16.0, npm 12.0.1 (reported during local setup)
- Playwright 1.66.0 with Chromium
- Persistent SQLite database; automated tests use isolated test data

## 2. Results

| Suite | Passed | Failed | Result |
| --- | ---: | ---: | --- |
| Backend automated tests | 68 | 0 | PASS |
| Frontend helper tests | 10 | 0 | PASS |
| Browser regression scenario groups | 4 | 0 | PASS |

Backend runtime: 65.13 seconds. Frontend runtime: approximately 0.86 seconds. Browser runtime was not reported. The browser groups contain multiple workflow checks and are reported separately rather than counted as individual unit tests.

## 3. Backend statement coverage

| Module | Statements | Missed | Coverage |
| --- | ---: | ---: | ---: |
| `app.py` | 79 | 7 | 91% |
| `auth.py` | 43 | 1 | 98% |
| `bookings.py` | 43 | 0 | 100% |
| `cli.py` | 35 | 2 | 94% |
| `db.py` | 27 | 0 | 100% |
| `errors.py` | 4 | 0 | 100% |
| `events.py` | 80 | 1 | 99% |
| `schemas.py` | 31 | 0 | 100% |
| **Total** | **342** | **11** | **97%** |

This is statement coverage, not branch coverage or a guarantee of defect-free software. The empty `__init__.py` is omitted from the table; it has zero statements.

## 4. Requirements and risk coverage

| Area | Verified scenarios | Result |
| --- | --- | --- |
| Authentication | Registration, login, duplicate email, invalid credentials, password hashing, JWT expiry/signature/issuer, protected endpoints, privilege escalation | PASS |
| Events | Admin CRUD, required fields, unique IDs and event codes, duplicate updates, upcoming events, individual and combined filters | PASS |
| Capacity | Add seats, remove only available seats, reject invalid quantities and excessive removals, protect confirmed bookings | PASS |
| Booking | Valid quantities, sold-out and past events, invalid and excessive quantities, exact price calculation, historical price and booking ownership | PASS |
| Cancellation | Owner-only access, before-start boundary, cancelled status, restore inventory once, concurrent cancellation | PASS |
| Concurrency | Competing bookings for the last seat, competing removal and booking, parallel removals, concurrent duplicate event creation | PASS |
| Persistence | Database survives app recreation, failed booking insert rolls back inventory, event deletion retains booking history | PASS |
| Frontend helpers | Booking and cancellation eligibility, quantity validation, search encoding, date conversion and INR formatting | PASS |
| Browser workflows | Admin and customer flows, filters, booking, cancellation, refresh, mobile overflow, deletion and uncaught errors | PASS |

## 5. Browser regression output

```text
PASS: admin creation, editing, capacity changes and over-removal rejection
PASS: customer registration, filters, quantity validation, booking, sold out, cancellation and refresh
PASS: mobile viewport overflow check
PASS: deletion and no uncaught browser errors
```

An earlier browser run could not start because Chromium installation was incomplete. Once the browser was installed, a Category dropdown locator timed out. The locator was corrected in the automation script, and the subsequent run produced all four PASS messages above. These earlier failures are not omitted or represented as successful runs.

## 6. Reproduce the tests

From the project root in PowerShell, with the Python virtual environment activated and the dependencies installed:

```powershell
cd backend
python -m pytest -v --cov=eventora --cov-report=term-missing --cov-report=html
cd ..\frontend
npm test
npm run build
cd ..
python -m pip install playwright
python -m playwright install chromium
python scripts/regression_browser.py
```

The HTML backend coverage report is generated at `backend/htmlcov/index.html`.

## 7. Notes and limitations

- The backend run reported one third-party Starlette/AnyIO deprecation warning; no tests failed.
- The expanded requirements regression tests were added after the relevant functionality was implemented. They are regression tests, not evidence of the original red phase of TDD. The original development commits preserve the earlier test-first cycles.
- This is a local kata, not a production load benchmark or a security audit. High-volume throughput, multiple production instances, payment processing, broad cross-browser/device coverage and accessibility conformance were not verified by this run.
- The results above are based on the applicant's shared Windows terminal output and final browser automation output, not an independent rerun of the applicant's machine.

## 8. Conclusion

All 68 backend tests, 10 frontend helper tests and four browser regression groups completed successfully in the final reported runs. The results provide evidence for the core functional requirements, transactional inventory integrity and key error conditions. Further testing is appropriate before a production release.
