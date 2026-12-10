"""SQLite persistence and explicit transaction boundaries."""
import sqlite3
from contextlib import contextmanager
from pathlib import Path

SCHEMA = '''
CREATE TABLE IF NOT EXISTS users (
    id INTEGER PRIMARY KEY, email TEXT NOT NULL UNIQUE COLLATE NOCASE,
    password_hash TEXT NOT NULL, role TEXT NOT NULL CHECK(role IN ('customer','admin'))
);
CREATE TABLE IF NOT EXISTS events (
    id INTEGER PRIMARY KEY, event_code TEXT NOT NULL UNIQUE COLLATE NOCASE,
    name TEXT NOT NULL, venue TEXT NOT NULL, category TEXT NOT NULL,
    starts_at TEXT NOT NULL, price_cents INTEGER NOT NULL CHECK(price_cents >= 0),
    seats_available INTEGER NOT NULL CHECK(seats_available >= 0),
    deleted INTEGER NOT NULL DEFAULT 0 CHECK(deleted IN (0,1))
);
CREATE TABLE IF NOT EXISTS bookings (
    id INTEGER PRIMARY KEY, user_id INTEGER NOT NULL REFERENCES users(id),
    event_id INTEGER NOT NULL REFERENCES events(id), tickets INTEGER NOT NULL CHECK(tickets > 0),
    total_cents INTEGER NOT NULL CHECK(total_cents >= 0), booked_at TEXT NOT NULL,
    status TEXT NOT NULL CHECK(status IN ('confirmed','cancelled'))
);
CREATE INDEX IF NOT EXISTS events_start ON events(starts_at);
CREATE INDEX IF NOT EXISTS bookings_user ON bookings(user_id);
CREATE INDEX IF NOT EXISTS bookings_event ON bookings(event_id);
'''

class Database:
    def __init__(self, path):
        self.path = Path(path)
        self.path.parent.mkdir(parents=True, exist_ok=True)
        with self.connect() as conn:
            conn.execute('PRAGMA journal_mode=WAL')
            conn.executescript(SCHEMA)

    @contextmanager
    def connect(self, write=False):
        conn = sqlite3.connect(self.path, timeout=10, isolation_level=None)
        conn.row_factory = sqlite3.Row
        conn.execute('PRAGMA foreign_keys=ON')
        try:
            if write:
                # Acquire the write lock before reading inventory or booking state.
                conn.execute('BEGIN IMMEDIATE')
            yield conn
            if write:
                conn.commit()
        except BaseException:
            if write:
                conn.rollback()
            raise
        finally:
            conn.close()
