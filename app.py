"""Streamlit UI. Confirm / Cancel buttons are the only way anything gets saved."""
import streamlit as st

import tools
from agent import ask
from database import connect, init_db

st.set_page_config(page_title="AI Admissions Assistant", page_icon="🎓", layout="wide")
init_db()


# ---------- helpers ----------
def rows(sql, params=()):
    conn = connect()
    try:
        return [dict(r) for r in conn.execute(sql, params)]
    finally:
        conn.close()


def reset_chat():
    st.session_state.chat = []      # [{'role', 'content', 'sources'}]
    st.session_state.pending = None


def add_student(name, email):
    conn = connect()
    try:
        with conn:
            conn.execute("INSERT INTO students (name, email) VALUES (?, ?)", (name, email))
        return None
    except Exception:
        return "Could not add student (email may already exist)."
    finally:
        conn.close()


if "chat" not in st.session_state:
    reset_chat()

# ---------- sidebar ----------
st.sidebar.title("🎓 Admissions Assistant")
role = st.sidebar.radio("View", ["Student", "Admin"])

students = rows("SELECT id, name FROM students ORDER BY id")
student_id = None
if role == "Student":
    if students:
        names = {f"{s['name']} (ID {s['id']})": s["id"] for s in students}
        choice = st.sidebar.selectbox("Logged in as", list(names))
        student_id = names[choice]
        # a different student means a fresh session: no shared chat or pending action
        if st.session_state.get("student_id") != student_id:
            st.session_state.student_id = student_id
            reset_chat()
    with st.sidebar.expander("Add a student"):
        with st.form("add_student", clear_on_submit=True):
            n = st.text_input("Name")
            e = st.text_input("Email")
            if st.form_submit_button("Add") and n.strip() and e.strip():
                err = add_student(n.strip(), e.strip())
                if err:
                    st.error(err)
                else:
                    st.rerun()
    if st.sidebar.button("Clear chat"):
        reset_chat()
        st.rerun()

# ---------- student view ----------
if role == "Student":
    st.title("AI Admissions Assistant")
    if student_id is None:
        st.info("Add a student in the sidebar to start.")
        st.stop()

    for m in st.session_state.chat:
        with st.chat_message(m["role"]):
            st.write(m["content"])
            if m.get("sources"):
                st.caption("Sources: " + " | ".join(m["sources"]))

    prompt = st.chat_input("Ask about courses, fees, admission, or book a consultation")
    if prompt:
        st.session_state.chat.append({"role": "user", "content": prompt})
        history = [{"role": m["role"], "content": m["content"]} for m in st.session_state.chat]
        with st.spinner("Thinking..."):
            result = ask(history, student_id)
        st.session_state.chat.append({
            "role": "assistant", "content": result["reply"],
            "sources": list(dict.fromkeys(result["sources"]))})
        st.session_state.pending = result["pending"]
        st.rerun()

    # ----- approval card -----
    p = st.session_state.pending
    if p:
        with st.container(border=True):
            if p["action"] == "propose_booking":
                st.subheader("Confirm your consultation")
                st.write(f"📅 **{p['slot_date']}** at **{p['slot_time']}**")
            else:
                st.subheader("Send this question to the admissions team?")
                st.write(p["question"])
            c1, c2 = st.columns(2)
            if c1.button("✅ Confirm", type="primary", use_container_width=True):
                # values come from the stored proposal, never from the LLM
                if p["action"] == "propose_booking":
                    res = tools.confirm_booking(student_id, p["slot_id"])
                    msg = (f"Booking confirmed. Your booking ID is {res['booking_id']}."
                           if res["ok"] else f"Booking not saved: {res['error']}")
                else:
                    res = tools.confirm_escalation(student_id, p["question"])
                    msg = (f"Sent to staff. Reference ID: {res['escalation_id']}."
                           if res["ok"] else f"Not saved: {res['error']}")
                st.session_state.chat.append({"role": "assistant", "content": msg})
                st.session_state.pending = None
                st.rerun()
            if c2.button("❌ Cancel", use_container_width=True):
                st.session_state.chat.append(
                    {"role": "assistant", "content": "Cancelled. Nothing was saved."})
                st.session_state.pending = None
                st.rerun()

# ---------- admin view ----------
else:
    st.title("Admin Dashboard")
    bookings = rows("""SELECT b.id AS booking_id, st.name AS student, s.slot_date,
                              s.slot_time, b.status
                       FROM bookings b
                       JOIN students st ON st.id = b.student_id
                       JOIN slots s ON s.id = b.slot_id ORDER BY b.id DESC""")
    escalations = rows("SELECT * FROM escalations ORDER BY id DESC")
    logs = rows("SELECT * FROM tool_logs ORDER BY id DESC LIMIT 200")

    m1, m2, m3, m4 = st.columns(4)
    m1.metric("Bookings", len(bookings))
    m2.metric("Escalations", len(escalations))
    m3.metric("Tool calls", len(logs))
    m4.metric("Rejected / failed",
              sum(1 for l in logs if l.get("outcome") in ("rejected", "failed")))

    t1, t2, t3 = st.tabs(["Bookings", "Escalations", "Tool logs"])
    with t1:
        st.dataframe(bookings, use_container_width=True)
    with t2:
        st.dataframe(escalations, use_container_width=True)
    with t3:
        st.dataframe(logs, use_container_width=True)
