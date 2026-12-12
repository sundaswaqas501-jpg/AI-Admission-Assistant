"""Business tools. student_id comes from the app's session, never from the LLM."""
import sqlite3
from datetime import date

from database import DB_PATH, connect, init_db


def log(tool, outcome, error=None, path=DB_PATH):
    conn = connect(path)
    with conn:
        conn.execute("INSERT INTO tool_logs (tool_name, outcome, error) VALUES (?, ?, ?)",
                     (tool, outcome, error))
    conn.close()


def _query(sql, params=(), path=DB_PATH):
    conn = connect(path)
    rows = [dict(r) for r in conn.execute(sql, params)]
    conn.close()
    return rows


def check_slots(path=DB_PATH):
    """Read tool: free future slots."""
    rows = _query(
        """SELECT id AS slot_id, slot_date, slot_time FROM slots
           WHERE slot_date > ? AND id NOT IN
             (SELECT slot_id FROM bookings WHERE status = 'active')
           ORDER BY slot_date, slot_time""",
        (date.today().isoformat(),), path)
    log("check_slots", "success", path=path)
    return {"ok": True, "slots": rows}


def booking_status(student_id, path=DB_PATH):
    """Status tool: only this student's bookings."""
    rows = _query(
        """SELECT b.id AS booking_id, s.slot_date, s.slot_time, b.status
           FROM bookings b JOIN slots s ON s.id = b.slot_id
           WHERE b.student_id = ?""",
        (student_id,), path)
    log("booking_status", "success", path=path)
    return {"ok": True, "bookings": rows}


def _booking_problem(student_id, slot_id, path):
    if slot_id not in [s["slot_id"] for s in check_slots(path)["slots"]]:
        return "This slot is not available."
    if _query("SELECT 1 FROM bookings WHERE student_id = ? AND status = 'active'",
              (student_id,), path):
        return "You already have an active booking."
    return None


def propose_booking(student_id, slot_id, path=DB_PATH):
    """Proposal tool: validates, but saves no booking."""
    problem = _booking_problem(student_id, slot_id, path)
    if problem:
        log("propose_booking", "rejected", problem, path)
        return {"ok": False, "error": problem}
    slot = _query("SELECT slot_date, slot_time FROM slots WHERE id = ?", (slot_id,), path)[0]
    log("propose_booking", "success", path=path)
    return {"ok": True, "pending": {"slot_id": slot_id, **slot}}


def confirm_booking(student_id, slot_id, path=DB_PATH):
    """Called only by the Confirm button, never by the LLM."""
    problem = _booking_problem(student_id, slot_id, path)
    if problem:
        log("confirm_booking", "rejected", problem, path)
        return {"ok": False, "error": problem}
    conn = connect(path)
    try:
        with conn:
            cur = conn.execute("INSERT INTO bookings (student_id, slot_id) VALUES (?, ?)",
                               (student_id, slot_id))
    except sqlite3.Error as e:
        log("confirm_booking", "failed", type(e).__name__, path)
        return {"ok": False, "error": "Booking could not be saved."}
    finally:
        conn.close()
    log("confirm_booking", "success", path=path)
    return {"ok": True, "booking_id": cur.lastrowid}


def propose_escalation(question, path=DB_PATH):
    """Escalation tool: prepares a request for a human, saves nothing yet."""
    if not question or not question.strip():
        return {"ok": False, "error": "Question is empty."}
    log("propose_escalation", "success", path=path)
    return {"ok": True, "pending": {"question": question.strip()}}


def confirm_escalation(student_id, question, path=DB_PATH):
    """Called only by the Confirm button."""
    conn = connect(path)
    try:
        with conn:
            cur = conn.execute("INSERT INTO escalations (student_id, question) VALUES (?, ?)",
                               (student_id, question))
    except sqlite3.Error as e:
        log("confirm_escalation", "failed", type(e).__name__, path)
        return {"ok": False, "error": "Escalation could not be saved."}
    finally:
        conn.close()
    log("confirm_escalation", "success", path=path)
    return {"ok": True, "escalation_id": cur.lastrowid}


if __name__ == "__main__":
    init_db()
    print(check_slots())
