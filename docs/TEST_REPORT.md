# Eventora verification report

Execution date: 10 December 2026 (container UTC). These are observed test results, not predicted outcomes.

## Automated tests

| Suite | Result | Coverage |
|---|---|---|
| Backend (pytest + pytest-cov) | 30 passed, 0 failed | 96% statement coverage across `eventora` |
| Frontend (Node test runner) | 5 passed, 0 failed | Coverage not measured |

Raw logs: [backend](backend-tests.txt), [frontend](frontend-tests.txt).

Backend tests cover registration, case-insensitive email uniqueness, credentials, auth, privilege escalation, event CRUD and event-code uniqueness, combined filters, permissions, validation, seat additions, exact event start, price snapshots, strict ticket count, sold-out and past events, booking ownership, double and concurrent cancellation, concurrent booking, transactional rollback, database persistence and stock-safe event edits. CLI tests cover administrator creation, password confirmation and repeated demo seeding.

## Observed TDD cycles

| Phase | Red observation | Green observation |
|---|---|---|
| Authentication | Missing app module prevented collection | 5 passed |
| Event management | 5 failed / 5 passed, missing routes | 10 passed |
| Booking/cancellation | 14 failed / 10 passed, missing booking routes | 24 passed |
| Inventory integrity | 1 failed / 27 passed, omitted seats in edit rejected | 28 passed |
| Boundary refactor | Existing tests used as regression checks | 28 passed |
| Frontend helpers | Module not found | 5 passed |
| CLI follow-up tests | Added against implementation | 30 backend passed |

The first failing test set for auth and frontend helpers failed during loading because the implementation did not exist yet. CLI tests were added after the CLI implementation, not claimed as TDD. The complete Git history contains the original test commits and implementation commits.

## Browser verification

Observed with Chromium and the preinstalled React 16.0.0 UMD runtime, locally compiled Tailwind 4.1.10 and a running FastAPI server using a disposable SQLite file. The environment blocked direct Chromium navigation to the local server and npm downloads. The browser harness injected the actual built CSS/JS into a test document, supplied a test sessionStorage implementation, and bridged `fetch` requests to the real local server. This verifies rendered components and real backend responses, but is not a full normal-browser end-to-end test of the declared React 18 build. No browser exceptions were observed in the exercised flows.

| Scenario | Observed result |
|---|---|
| Sign in and events list | Pass |
| Name filter | Pass |
| Book two tickets | Pass |
| View own booking | Pass |
| Cancel booking | Pass |
| Admin create event | Pass |
| Admin edit event | Pass |
| Admin add seats | Pass |
| Admin delete event | Pass |
| Mobile 390px viewport | No horizontal overflow observed |

Screenshots are real captures from that harness. The actual React 18 package installation and direct browser run have **not** been verified in this environment. Frontend registration, all filter combinations through the UI, keyboard-only modal behavior and real browser storage after refresh remain to be manually checked. The backend and helper tests do not depend on those package downloads.

## Scope and known limitations

No load benchmark, penetration test, hosted deployment, payment integration, email notifications or multi-instance production deployment was performed. SQLite concurrency was tested for competing requests, not high-volume throughput. The project is intended as a local kata implementation, not an audited production ticketing system. The test report should be updated with the applicant's local test results before submission.

## Seat-removal upgrade (11 December 2026)

- Red: all 12 newly added API tests failed before the remove-seats route existed.
- Green: all 12 passed after the backend implementation.
- Full regression: 42 backend tests passed, 96% statement coverage; 5 existing frontend helper tests passed.
- New tests cover removal of unbooked inventory, zero remaining seats, preserved confirmed bookings, restoration after cancellation, invalid input, authorization, missing/deleted events, excessive removal, simultaneous booking versus removal of the final seat, and competing removals.
- Frontend JavaScript syntax check passed. The updated React admin UI was not run in a browser in this upgrade environment; the prior screenshots show the old UI. Rebuild locally, manually verify Add seats and Remove seats, and refresh the admin screenshot before submission.
- Raw logs: [red](remove-seats-red.txt), [green](remove-seats-green.txt), [full backend regression](backend-tests.txt), [frontend helper tests](frontend-tests.txt).
