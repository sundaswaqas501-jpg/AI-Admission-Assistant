"""LLM agent: the model chooses a tool, Python runs it."""
import json
import os

from dotenv import load_dotenv
from groq import Groq

import tools
from database import init_db
from retrieval import search

load_dotenv()
MODEL = os.getenv("GROQ_MODEL", "openai/gpt-oss-120b")

SYSTEM = """You are an admissions assistant for a training institute.
- For course, fee, policy or FAQ questions, call search_knowledge with an English query.
- Answer only from tool results. If there is no evidence, say you do not know and offer escalation.
- To book, call check_slots, then propose_booking with the slot the user chose.
- You cannot save or send anything. The user must press the Confirm button.
  After propose_booking or propose_escalation, say it is only prepared and ask the user to press Confirm.
  Never say it is booked, saved or sent.
- Reply briefly in the same language as the user's latest message (English, Urdu, or Roman Urdu).
  Never reply in Chinese or any other language unless the user wrote in it."""


def _tool(name, description, params=None):
    params = params or {}
    return {"type": "function", "function": {
        "name": name, "description": description,
        "parameters": {"type": "object", "properties": params,
                       "required": list(params)}}}


TOOL_SPECS = [
    _tool("search_knowledge", "Search approved documents.", {"query": {"type": "string"}}),
    _tool("check_slots", "List free consultation slots."),
    _tool("propose_booking", "Prepare a booking for approval.", {"slot_id": {"type": "integer"}}),
    _tool("booking_status", "Show the current student's bookings."),
    _tool("propose_escalation", "Prepare a question for staff, for approval.",
          {"question": {"type": "string"}}),
]


def run_tool(name, args, student_id):
    try:
        if name == "search_knowledge":
            results = search(args["query"])
            tools.log(name, "success" if results else "no_evidence")
            return {"ok": True, "results": results}
        if name == "check_slots":
            return tools.check_slots()
        if name == "propose_booking":
            return tools.propose_booking(student_id, int(args["slot_id"]))
        if name == "booking_status":
            return tools.booking_status(student_id)
        if name == "propose_escalation":
            return tools.propose_escalation(args["question"])
        tools.log(name, "rejected", "unknown tool")
        return {"ok": False, "error": "Unknown tool."}
    except Exception as e:
        tools.log(name, "failed", type(e).__name__)
        return {"ok": False, "error": "The tool failed. Nothing was saved."}


def ask(history, student_id, client=None):
    """history: list of {'role', 'content'}. Returns reply, pending action and sources."""
    pending, sources = None, []
    messages = [{"role": "system", "content": SYSTEM}] + history
    try:
        client = client or Groq(timeout=30)
        for _ in range(5):
            msg = client.chat.completions.create(
                model=MODEL, messages=messages, tools=TOOL_SPECS,
                temperature=0).choices[0].message
            if not msg.tool_calls:
                reply = msg.content
                # Guard: while an action awaits approval, the reply must never claim it is done.
                if pending and pending["action"] == "propose_booking":
                    reply = (f"I have prepared a consultation on {pending['slot_date']} at "
                             f"{pending['slot_time']}. It is NOT booked yet. "
                             "Please press Confirm below to book it, or Cancel.")
                elif pending and pending["action"] == "propose_escalation":
                    reply = ("I have prepared your question for the admissions team. "
                             "It has NOT been sent yet. "
                             "Please press Confirm below to send it, or Cancel.")
                return {"reply": reply, "pending": pending, "sources": sources}
            messages.append({"role": "assistant", "content": msg.content or "",
                             "tool_calls": [c.model_dump() for c in msg.tool_calls]})
            for call in msg.tool_calls:
                name = call.function.name
                try:
                    args = json.loads(call.function.arguments or "{}")
                except json.JSONDecodeError:
                    args = {}
                result = run_tool(name, args, student_id)
                if name == "search_knowledge" and result["ok"]:
                    sources += [f"{r['source']} > {r['section']}" for r in result["results"]]
                if name in ("propose_booking", "propose_escalation") and result["ok"]:
                    pending = {"action": name, **result["pending"]}
                messages.append({"role": "tool", "tool_call_id": call.id,
                                 "content": json.dumps(result)})
        reply = "I could not complete this request. Please try again."
    except Exception as e:
        tools.log("llm", "failed", type(e).__name__)
        reply = "The AI service is unavailable right now. Nothing was saved."
        pending = None
    return {"reply": reply, "pending": pending, "sources": sources}


if __name__ == "__main__":
    init_db()
    result = ask([{"role": "user", "content": "What is the fee for AI Engineering?"}], student_id=1)
    print(result["reply"])
    print("Sources:", result["sources"])
