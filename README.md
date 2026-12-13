# Eventora — Event Ticket Booking System

Eventora is a full-stack implementation of the Incubyte Software Craftsperson Apprenticeship TDD kata. It lets members browse, filter, book and cancel tickets, and administrators manage events and available seats. The sample events are fictional. The system confirms reservations; it does not process payments.

![Upcoming events](docs/events.png)

## Quick start (Windows PowerShell)

Install Python 3.11 or newer, Node.js 20 or newer and Git. Run these commands from the repository root. Use a new virtual environment and do not commit credentials or the runtime database.

```powershell
cd frontend
npm install
npm run build
cd ..
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r backend/requirements.txt
cd backend
$env:EVENTORA_SECRET = (python -c "import secrets; print(secrets.token_urlsafe(48))")
python -m eventora.cli create-admin admin@example.com
python -m eventora.cli seed-demo
python -m uvicorn eventora.app:from_env --factory --host 127.0.0.1 --port 8000
```

The admin command prompts for a password and does not print or store plaintext credentials. Use a real unique password. If PowerShell blocks activation, use the virtual environment's Python executable directly (`..\.venv\Scripts\python.exe` from `backend`) instead. The default database is `backend/data/eventora.sqlite3`; it persists between restarts. For a different location set `EVENTORA_DB` to a file path. Keep the same secret across restarts if existing sessions should remain valid; generate it once and store it securely outside Git.

## Quick start (macOS / Linux)

```bash
cd frontend
npm install
npm run build
cd ..
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r backend/requirements.txt
cd backend
export EVENTORA_SECRET="$(python -c 'import secrets; print(secrets.token_urlsafe(48))')"
python -m eventora.cli create-admin admin@example.com
python -m eventora.cli seed-demo
python -m uvicorn eventora.app:from_env --factory --host 127.0.0.1 --port 8000
```

Visit **http://127.0.0.1:8000/** for the application, or **http://127.0.0.1:8000/docs** for interactive OpenAPI documentation. Register as a customer in the UI, or sign in with the administrator you created. Seed data is optional; without it an administrator can create the first event. The seed command is idempotent for event codes; it does not change existing inventory. Rebuild the frontend with `npm run build` after editing it. The app and API share an origin, so no development CORS configuration is needed.

## Requirements covered

| Area | Implementation |
|---|---|
| Authentication | Customer registration, Argon2 password hashing, JWT login, server-side role checks, private admin provisioning |
| Events | Create, view upcoming, update, soft-delete, add and remove seats; case-insensitive unique codes |
| Search | Name and venue substring, category, inclusive UTC date/time range, price range; filters combine with AND |
| Booking | Positive strict integer ticket count, enough available seats, future event, atomic stock decrement and booking insert, immutable total price |
| Cancellation | Owner-only, confirmed bookings only, before event starts, atomic restoration, double cancellation protection |
| Frontend | Responsive React SPA with Tailwind utilities and custom CSS; register/login, events, filtering, ticket quantity, bookings, admin forms |
| Testing | Pytest API and persistence tests, concurrent booking/cancellation, rollback, Playwright browser regression, Node frontend helper tests |

## Architecture and engineering decisions

```text
React + Tailwind SPA (frontend/src)
              | JSON REST / Bearer JWT
FastAPI HTTP routes (backend/eventora/app.py)
              |
     AuthService / EventService / BookingService
              |
     Database context manager -> SQLite file
```

- **FastAPI**: request schema validation and OpenAPI documentation without a large framework. Endpoint functions translate HTTP input into service calls.
- **SQLite**: a persistent relational database, with foreign keys, unique constraints, indexes and WAL mode; easy for a reviewer to run without an additional database service. `BEGIN IMMEDIATE` takes a write lock before reading inventory and cancellation state. Related writes are committed together or rolled back. SQLite serializes writers; for multi-instance/high-throughput deployment consider PostgreSQL and row-level locking or conditional atomic updates.
- **React and Tailwind CSS**: React components separate the user interface into forms, cards, lists and pages; generated Tailwind utilities support responsive layouts. The small build script copies standard npm React UMD dependencies and compiles Tailwind utilities locally. No third-party assessment code was copied. React and Tailwind are external open-source dependencies installed via npm; their source is not submitted as the applicant's work.
- **Exact money**: API accepts two-decimal monetary amounts (INR in the UI); storage uses integer minor units. A booking records the total calculated at booking time. Later price edits do not affect it.
- **UTC**: timestamps must include a timezone offset. The database normalizes them to UTC, and the UI converts between local time and UTC. Booking and cancellation close at the exact event start time, not just after it.
- **Deletion**: an event is soft-deleted so existing bookings and their foreign keys remain intact. It disappears from listings and cannot receive new bookings. Owners can still cancel before its scheduled start; deleted events retain their event code. This is an explicit assumption because the kata does not define deletion with outstanding bookings.
- **Capacity**: administrators set initial available seats; add-seats and remove-seats endpoints adjust available inventory. Removing seats never cancels confirmed bookings; reductions exceeding the current available count are rejected under the same SQLite write lock as bookings. No schema migration is required. Editing details in the UI intentionally omits available seats to avoid overwriting a recent booking. The API accepts an explicit available-seat override when needed, which is an administrative adjustment, not a total-capacity field.
- **Authorization**: public registration cannot grant admin permissions. JWTs have a two-hour lifetime, a fixed algorithm and validated issuer; the server loads the current user's role from the database. Tokens use sessionStorage for this local SPA. A production service should add TLS, stricter security headers, rate limiting, token revocation/refresh and appropriate XSS defenses.

### Data model

`users(id, email, password_hash, role)` -> `bookings(id, user_id, event_id, tickets, total_cents, booked_at, status)` <- `events(id, event_code, name, venue, category, starts_at, price_cents, seats_available, deleted)`.

The primary keys identify records. Foreign keys preserve user/event associations; unique constraints prevent duplicate email and event code; checks disallow negative seat counts and invalid status values. The database is initialized automatically on first start.

## API reference

All event and booking endpoints require `Authorization: Bearer <access_token>`. Admin-only operations additionally check the authenticated user's role.

| Method | Path | Access |
|---|---|---|
| POST | `/api/auth/register` | Public |
| POST | `/api/auth/login` | Public |
| POST | `/api/events` | Admin |
| GET | `/api/events` | Authenticated |
| GET | `/api/events/search` | Authenticated |
| PUT | `/api/events/{id}` | Admin |
| DELETE | `/api/events/{id}` | Admin |
| POST | `/api/events/{id}/book` | Authenticated |
| POST | `/api/events/{id}/add-seats` | Admin |
| POST | `/api/events/{id}/remove-seats` | Admin |
| GET | `/api/bookings/me` | Authenticated |
| POST | `/api/bookings/{id}/cancel` | Booking owner |

Example registration/login: `{ "email": "member@example.com", "password": "a-unique-password" }`. Login returns `access_token`, `token_type`, and a user object. Example event: `{ "event_code": "LIVE-01", "name": "Live Music", "venue": "City Hall", "category": "concert", "starts_at": "2030-06-01T18:00:00+05:30", "ticket_price": "499.00", "seats_available": 50 }`. Booking uses `{ "tickets": 2 }`; add/remove seats use `{ "seats": 50 }` (positive whole number; removal is limited to currently available seats). Search parameters: `name`, `venue`, `category`, `from_date`, `to_date`, `min_price`, `max_price`. Errors use 401 (unauthenticated), 403 (forbidden), 404 (not found), 409 (business conflict), or 422 (invalid input), with clear details. The interactive OpenAPI docs show every request schema.

## Test-driven development and test results

Run backend tests from `backend`:

```bash
python -m pytest -q --cov=eventora --cov-report=term-missing
```

From `frontend`:

```bash
npm test
```

Latest recorded Windows execution (13 December 2026): **68 backend tests passed, 97% statement coverage; 10 frontend helper tests passed; all four Playwright browser regression scenario groups passed.** The browser groups contain multiple assertions and are counted separately. See [final test report](docs/TEST_REPORT.md) and [testing instructions](TESTING.md). The original test-first development commits and the later regression tests serve different purposes; the later regression tests were added after implementation.

To generate an HTML coverage report, run from `backend`:

```bash
python -m pytest -v --cov=eventora --cov-report=term-missing --cov-report=html
```

Open `backend/htmlcov/index.html` from the repository root. To run the browser regression, first build the frontend, return to the root with the virtual environment active, then run:

```bash
python -m pip install playwright
python -m playwright install chromium
python scripts/regression_browser.py
```

The regression script starts an isolated local server with a temporary database. It does not require the normal Eventora server to be running. An incomplete Chromium download and a category locator timeout were resolved before the successful Windows browser run. The backend run emitted one dependency deprecation warning. The coverage metric is statement coverage, not proof that every possible defect has been eliminated.

## Screenshots

Screenshots below were captured by the applicant on the locally running Windows application, using demo data. The booking-history screenshot is from the administrator's own bookings.

| Screen | Screenshot |
|---|---|
| Sign in | [Login](docs/login.png) |
| Browse | [Upcoming events](docs/events.png) |
| Choose tickets | [Booking dialog](docs/booking.png) |
| View booking history | [My bookings](docs/my-bookings.png) |
| Create events | [Admin](docs/admin.png) |
| Manage available inventory | [Add and remove seats](docs/remove-seats.png) |

## My AI Usage
ChatGPT generated most of the initial application code, automated tests and documentation. I used it to understand the requirements, explore implementation approaches, troubleshoot errors and improve the application.

My contribution included running the project locally, manually testing customer and administrator workflows, identifying the need for a Remove Seats feature and testing the last-ticket booking scenario.

I also executed the backend, frontend and browser regression tests on my Windows computer. AI helped accelerate development, but practical testing was necessary to identify issues and verify the implementation. I still need to strengthen my understanding of the underlying code so that I can independently maintain and extend the application.
## Submission instructions

Clone the provided Git bundle to retain the original history, rather than initializing the source ZIP as a new repository:

```bash
git clone Eventora_Updated.bundle eventora
cd eventora
git log --oneline
```

After cloning, apply the latest regression-test files, corrected browser script and final documentation. Add the actual prompts history and your truthful reflection, review the staged files, and commit all intended changes. For any AI-assisted commit, use the co-author trailer. Submit a public GitHub repository or create a fresh bundle from the updated repository:

```bash
git add README.md TESTING.md backend/tests frontend/src scripts docs prompts
git commit -m "docs: add assessment chat history and applicant verification" -m "Co-authored-by: ChatGPT <AI@users.noreply.github.com>"
git bundle create Ch_Harikesh_Reddy.bundle --all
git bundle verify Ch_Harikesh_Reddy.bundle
```

Upload the updated bundle or submit the public repository link as instructed by Incubyte. Do not include passwords, JWT secrets, real user data or virtual environments. Deployment is optional and has not been performed. The earlier bundle is an implementation handoff; it is not the final assessment submission until the latest changes and required histories are committed.
