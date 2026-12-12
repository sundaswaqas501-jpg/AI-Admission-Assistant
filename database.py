"""Database setup: tables and sample data."""
import sqlite3
from datetime import date, timedelta
from pathlib import Path

DB_PATH = Path(__file__).parent / "admissions.db"

SCHEMA = """
CREATE TABLE IF NOT EXISTS students (
    id INTEGER PRIMARY KEY,
    name TEXT NOT NULL,
    email TEXT NOT NULL UNIQUE
);
CREATE TABLE IF NOT EXISTS slots (
    id INTEGER PRIMARY KEY,
    slot_date TEXT NOT NULL,
    slot_time TEXT NOT NULL,
    UNIQUE (slot_date, slot_time)
);
CREATE TABLE IF NOT EXISTS bookings (
    id INTEGER PRIMARY KEY,
    student_id INTEGER NOT NULL REFERENCES students(id),
    slot_id INTEGER NOT NULL REFERENCES slots(id),
    status TEXT NOT NULL DEFAULT 'active'
);
-- One booking per slot, and one active booking per student
CREATE UNIQUE INDEX IF NOT EXISTS one_per_slot
    ON bookings(slot_id) WHERE status = 'active';
CREATE UNIQUE INDEX IF NOT EXISTS one_per_student
    ON bookings(student_id) WHERE status = 'active';
CREATE TABLE IF NOT EXISTS escalations (
    id INTEGER PRIMARY KEY,
    student_id INTEGER NOT NULL REFERENCES students(id),
    question TEXT NOT NULL,
    created_at TEXT DEFAULT CURRENT_TIMESTAMP
);
CREATE TABLE IF NOT EXISTS tool_logs (
    id INTEGER PRIMARY KEY,
    tool_name TEXT NOT NULL,
    outcome TEXT NOT NULL,
    error TEXT,
    created_at TEXT DEFAULT CURRENT_TIMESTAMP
);
"""


def connect(path=DB_PATH):
    conn = sqlite3.connect(path)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


def init_db(path=DB_PATH):
    conn = connect(path)
    conn.executescript(SCHEMA)
    # Sample slots for the next 5 days
    for day in range(1, 6):
        slot_date = (date.today() + timedelta(days=day)).isoformat()
        for slot_time in ("11:00", "15:00"):
            conn.execute(
                "INSERT OR IGNORE INTO slots (slot_date, slot_time) VALUES (?, ?)",
                (slot_date, slot_time),
            )
    conn.commit()
    conn.close()


if __name__ == "__main__":
    init_db()
    print("Database ready:", DB_PATH)
