"""Conversation loop: persist messages, enforce safety pre-checks, run the tool-use loop."""
from __future__ import annotations

import json
from datetime import timedelta

from . import config, tools
from .db import dumps, one, rows, tx
from .prompts import system_prompt

MAX_STEPS = 6
MAX_HISTORY = 30  # messages sent to the model per turn
EMERGENCY_REPLY = {
    "en": "This sounds like a safety risk. Please switch off the power at the main board, keep away from the unit, and leave the area if you smell gas or see smoke. I'm alerting our team right now and someone will call you immediately.",
    "ar": "يبدو أن هذا خطر على السلامة. من فضلك افصل الكهرباء من اللوحة الرئيسية وابتعد عن الجهاز، وغادر المكان إذا شممت رائحة غاز أو رأيت دخانًا. أنبّه فريقنا الآن وسيتصل بك أحدهم فورًا.",
}
FALLBACK_REPLY = "Sorry, I'm having trouble right now. A colleague will call you back shortly."


def _is_arabic(t: str) -> bool:
    return any("؀" <= c <= "ۿ" for c in t)


def is_after_hours(company: dict) -> bool:
    h = config.now().hour
    return not (company["open_hour"] <= h < company["close_hour"])


def get_or_create_conversation(conn, company: dict, channel: str, external_id: str, customer_phone: str) -> dict:
    """Reuse the customer's conversation for 12 hours (so 'yes' to the contract offer lands in context)."""
    cutoff = (config.now() - timedelta(hours=12)).isoformat(timespec="seconds")
    c = one(conn, "SELECT * FROM conversations WHERE company_id=? AND channel=? AND external_id=? AND last_at > ? ORDER BY id DESC",
            (company["id"], channel, external_id, cutoff))
    if c:
        return c
    ts = config.now().isoformat(timespec="seconds")
    with tx(conn):
        cur = conn.execute("INSERT INTO conversations(company_id,channel,customer_phone,external_id,started_at,last_at,after_hours) VALUES(?,?,?,?,?,?,?)",
                           (company["id"], channel, customer_phone, external_id, ts, ts, int(is_after_hours(company))))
    return one(conn, "SELECT * FROM conversations WHERE id=?", (cur.lastrowid,))


def _history(conn, conv_id: int) -> list[dict]:
    out = []
    for m in rows(conn, "SELECT role,content FROM messages WHERE conversation_id=? ORDER BY id", (conv_id,)):
        out.append({"role": m["role"], "content": json.loads(m["content"])})
    return out


def _save(conn, conv_id: int, role: str, content):
    ts = config.now().isoformat(timespec="seconds")
    with tx(conn):
        conn.execute("INSERT INTO messages(conversation_id,role,content,ts) VALUES(?,?,?,?)", (conv_id, role, json.dumps(content, ensure_ascii=False), ts))
        conn.execute("UPDATE conversations SET last_at=? WHERE id=?", (ts, conv_id))


def _trim(history: list[dict]) -> list[dict]:
    """Keep the last MAX_HISTORY messages but never start on an orphaned tool_result."""
    h = history[-MAX_HISTORY:]
    while h and (h[0]["role"] != "user" or (isinstance(h[0]["content"], list) and h[0]["content"] and h[0]["content"][0].get("type") == "tool_result")):
        h = h[1:]
    return h


def _blocks(reply) -> list[dict]:
    b = []
    if reply.text:
        b.append({"type": "text", "text": reply.text})
    for c in reply.tool_calls:
        b.append({"type": "tool_use", "id": c.id, "name": c.name, "input": c.input})
    return b


def handle_message(conn, brain, company: dict, channel: str, external_id: str, customer_phone: str, text: str) -> dict:
    """One customer turn in, one reply out. Returns {reply, conversation_id, handed_off, booked_job_id}."""
    conv = get_or_create_conversation(conn, company, channel, external_id, customer_phone)
    cid = conv["id"]
    text = (text or "").strip()[:2000]
    if not text:
        return {"reply": "", "conversation_id": cid, "handed_off": False, "booked_job_id": None}
    _save(conn, cid, "user", text)

    if tools.is_emergency(text):
        tools.handoff_to_human(conn, company["id"], cid, f"Possible emergency reported: {text[:160]}", "emergency")
        reply = EMERGENCY_REPLY["ar" if _is_arabic(text) else "en"]
        _save(conn, cid, "assistant", reply)
        return {"reply": reply, "conversation_id": cid, "handed_off": True, "booked_job_id": None}

    system = system_prompt(conn, company, channel, customer_phone, bool(conv["after_hours"]))
    booked = None
    handed = False
    final_text = ""
    try:
        for _ in range(MAX_STEPS):
            history = _trim(_history(conn, cid))
            r = brain.step(system, history, tools.TOOL_SCHEMAS)
            if r.text or r.tool_calls:
                _save(conn, cid, "assistant", _blocks(r))
            if not r.tool_calls:
                final_text = r.text
                break
            results = []
            for c in r.tool_calls:
                out = tools.run_tool(conn, company["id"], cid, channel, customer_phone, c.name, c.input)
                if c.name == "book_job" and out.get("status") in ("booked", "already_booked"):
                    booked = out["job_id"]
                if c.name == "handoff_to_human" and out.get("status") == "handed_off":
                    handed = True
                results.append({"type": "tool_result", "tool_use_id": c.id, "content": dumps(out)})
            _save(conn, cid, "user", results)
            final_text = r.text  # keep any text spoken alongside the tool call as a fallback
        else:
            final_text = final_text or FALLBACK_REPLY
    except Exception:  # never leave a customer on silence
        import logging
        logging.getLogger("vocado").exception("agent failure")
        tools.handoff_to_human(conn, company["id"], cid, "Agent error; customer needs a callback", "urgent")
        handed = True
        final_text = FALLBACK_REPLY
        _save(conn, cid, "assistant", final_text)

    if booked:
        _confirm_to_customer(conn, company, customer_phone, booked)
    return {"reply": final_text, "conversation_id": cid, "handed_off": handed, "booked_job_id": booked}


def _confirm_to_customer(conn, company, phone, job_id):
    j = one(conn, "SELECT * FROM jobs WHERE id=?", (job_id,))
    if not j or not phone:
        return
    body = (f"{company['name']}: your visit is confirmed.\nJob #{j['id']} - {j['slot_start'][:10]}, {j['slot_start'][11:16]} to {j['slot_end'][11:16]}\n"
            f"{j['area']}, {j['address']}\nStarting price AED {j['quote_aed']:.0f}; the technician confirms the final price on site.\nReply here to reschedule or cancel.")
    tools.enqueue(conn, company["id"], phone, "customer_confirmation", body)
