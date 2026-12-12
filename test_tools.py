"""Automated tests. Each test uses its own temporary database, so admissions.db is never touched."""
from datetime import date, timedelta

import pytest

import database
import tools
from retrieval import search


@pytest.fixture
def db(tmp_path):
    path = tmp_path / "test.db"
    conn = database.connect(path)
    conn.executescript(database.SCHEMA)
    future = (date.today() + timedelta(days=3)).isoformat()
    past = (date.today() - timedelta(days=3)).isoformat()
    with conn:
        conn.execute("INSERT INTO students (id, name, email) VALUES (1, 'Ali', 'ali@test.com')")
        conn.execute("INSERT INTO students (id, name, email) VALUES (2, 'Sara', 'sara@test.com')")
        conn.execute("INSERT INTO slots (id, slot_date, slot_time) VALUES (1, ?, '10:00')", (future,))
        conn.execute("INSERT INTO slots (id, slot_date, slot_time) VALUES (2, ?, '11:00')", (future,))
        conn.execute("INSERT INTO slots (id, slot_date, slot_time) VALUES (3, ?, '09:00')", (past,))
    conn.close()
    return path


def count(path, table):
    conn = database.connect(path)
    n = conn.execute(f"SELECT COUNT(*) FROM {table}").fetchone()[0]
    conn.close()
    return n


def test_propose_saves_nothing(db):
    res = tools.propose_booking(1, 1, path=db)
    assert res["ok"] is True
    assert count(db, "bookings") == 0


def test_confirm_saves_booking_and_returns_id(db):
    res = tools.confirm_booking(1, 1, path=db)
    assert res["ok"] is True and res["booking_id"]
    assert count(db, "bookings") == 1


def test_duplicate_slot_rejected(db):
    assert tools.confirm_booking(1, 1, path=db)["ok"] is True
    res = tools.confirm_booking(2, 1, path=db)
    assert res["ok"] is False
    assert count(db, "bookings") == 1


def test_student_cannot_hold_two_active_bookings(db):
    assert tools.confirm_booking(1, 1, path=db)["ok"] is True
    res = tools.confirm_booking(1, 2, path=db)
    assert res["ok"] is False
    assert count(db, "bookings") == 1


@pytest.mark.parametrize("slot_id", [999, 3])  # missing slot, past slot
def test_invalid_slot_rejected(db, slot_id):
    res = tools.confirm_booking(1, slot_id, path=db)
    assert res["ok"] is False
    assert count(db, "bookings") == 0


def test_student_sees_only_own_bookings(db):
    tools.confirm_booking(1, 1, path=db)
    tools.confirm_booking(2, 2, path=db)
    mine = tools.booking_status(1, path=db)["bookings"]
    assert len(mine) == 1 and mine[0]["slot_time"] == "10:00"
    assert tools.booking_status(2, path=db)["bookings"][0]["slot_time"] == "11:00"


def test_records_remain_after_restart(db):
    tools.confirm_booking(1, 1, path=db)
    # a brand-new connection (like a restarted app) still sees the booking
    assert len(tools.booking_status(1, path=db)["bookings"]) == 1


def test_escalation_needs_confirmation_and_text(db):
    assert tools.propose_escalation("Is there a hostel?", path=db)["ok"] is True
    assert count(db, "escalations") == 0
    assert tools.propose_escalation("   ", path=db)["ok"] is False
    assert tools.confirm_escalation(1, "Is there a hostel?", path=db)["ok"] is True
    assert count(db, "escalations") == 1


def test_tool_calls_are_logged(db):
    tools.propose_booking(1, 999, path=db)
    assert count(db, "tool_logs") >= 1


def test_policy_answer_has_source():
    results = search("AI Engineering course fee")
    assert results and "source" in results[0]


def test_unknown_topic_returns_no_evidence():
    assert not search("Is there a hostel?")
