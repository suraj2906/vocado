"""Lead-qualifier vertical: a caller's needs are collected by the agent and sent to the agent-owner's WhatsApp.

First use: a Mumbai real estate agent's test line (onboarding/mumbai-realestate-test.json).
"""
from __future__ import annotations

import json
import re

from . import config
from .db import one, tx
from .phone import normalize_uae

INTENTS = ["buy", "rent", "sell", "let_out", "other"]
TIMELINES = ["immediate", "within_1_month", "1_3_months", "3_plus_months", "exploring"]
DETAIL_FIELDS = ["property_type", "configuration", "locations", "budget", "timeline", "financing", "callback_time", "language", "notes"]


def score(d: dict) -> str:
    """hot: moving within a month with a budget; warm: some readiness; cold: exploring or vague."""
    t = d.get("timeline")
    has_budget = bool((d.get("budget") or "").strip())
    ready_money = bool(re.search(r"approved|sanction|cash|ready|own funds", (d.get("financing") or ""), re.I))
    if d.get("intent") in ("sell", "let_out") and t in ("immediate", "within_1_month"):
        return "hot"
    if t in ("immediate", "within_1_month") and has_budget:
        return "hot"
    if t == "1_3_months" or (has_budget and ready_money):
        return "warm"
    return "cold"


def _settings(co: dict) -> dict:
    try:
        return json.loads(co.get("settings") or "{}")
    except ValueError:
        return {}


def format_alert(co: dict, lead: dict, updated: bool = False) -> str:
    d = json.loads(lead["details"] or "{}")
    when = config.local_now(co).strftime("%d %b, %-I:%M %p")
    head = "Updated enquiry" if updated else ("Incomplete call" if not lead["complete"] else "New enquiry")
    digits = re.sub(r"\D", "", lead["phone"] or "")
    want = " ".join(x for x in (lead["intent"].replace("_", " ").title() if lead["intent"] else "", d.get("configuration", ""), d.get("property_type", "")) if x)
    lines = [f"{head} ({(lead['score'] or 'cold').upper()}) via your AI phone line",
             f"Name: {lead['name'] or 'not given'}",
             f"Phone: {lead['phone'] or 'hidden'}" + (f"  wa.me/{digits}" if digits else "")]
    for label, val in (("Wants", want), ("Where", d.get("locations")), ("Budget", d.get("budget")),
                       ("Timeline", (d.get("timeline") or "").replace("_", " ")), ("Finance", d.get("financing")),
                       ("Call back", d.get("callback_time")), ("Language", d.get("language")), ("Notes", d.get("notes"))):
        if val:
            lines.append(f"{label}: {val}")
    lines.append(f"Time: {when}")
    return "\n".join(lines)


def save_lead(conn, company_id: int, conversation_id: int | None, caller_phone: str, args: dict, complete: bool = True) -> dict:
    from . import tools
    co = tools.get_company(conn, company_id)
    intent = args.get("intent") if args.get("intent") in INTENTS else "other"
    phone = normalize_uae(args.get("phone") or caller_phone or "")
    name = (args.get("name") or "").strip()[:80]
    if complete and not (name or phone):
        return {"error": "Ask for the caller's name (and a phone number if caller ID is hidden) before saving."}
    d = {k: str(args[k]).strip()[:300] for k in DETAIL_FIELDS if args.get(k)}
    d["intent"] = intent
    if d.get("timeline") and d["timeline"] not in TIMELINES:
        d["notes"] = (d.get("notes", "") + f" Timeline said: {d['timeline']}").strip()
        d.pop("timeline")
    sc = score(d)
    ts = config.now().isoformat(timespec="seconds")
    existing = one(conn, "SELECT * FROM leads WHERE conversation_id=?", (conversation_id,)) if conversation_id else None
    with tx(conn):
        if existing:
            conn.execute("UPDATE leads SET name=?, phone=?, intent=?, details=?, score=?, complete=?, updated_at=? WHERE id=?",
                         (name or existing["name"], phone or existing["phone"], intent, json.dumps(d, ensure_ascii=False), sc, int(complete), ts, existing["id"]))
            lead_id = existing["id"]
        else:
            cur = conn.execute("INSERT INTO leads(company_id,conversation_id,name,phone,intent,details,score,complete,created_at,updated_at) VALUES(?,?,?,?,?,?,?,?,?,?)",
                               (company_id, conversation_id, name, phone, intent, json.dumps(d, ensure_ascii=False), sc, int(complete), ts, ts))
            lead_id = cur.lastrowid
        if conversation_id and complete:
            conn.execute("UPDATE conversations SET outcome='lead' WHERE id=?", (conversation_id,))
    lead = one(conn, "SELECT * FROM leads WHERE id=?", (lead_id,))
    target = co.get("owner_phone") or co.get("human_phone")
    if target:
        tools.enqueue(conn, company_id, target, "lead_alert", format_alert(co, lead, updated=bool(existing)))
    owner = _settings(co).get("owner_name", "The agent")
    return {"lead_id": lead_id, "status": "saved", "score": sc,
            "next": f"Tell the caller {owner} has their details and will contact them on WhatsApp or by phone soon. Then end the call."}


def finalize_call(conn, company: dict, conversation: dict | None, caller_phone: str) -> str | None:
    """Called when a phone call ends. Never lose a caller: if the agent did not finish, alert a human anyway."""
    from . import tools
    if company.get("vertical") == "lead_qualifier":
        if conversation and one(conn, "SELECT 1 x FROM leads WHERE conversation_id=? AND complete=1", (conversation["id"],)):
            return None
        said = tools.conversation_summary(conn, conversation["id"]) if conversation else ""
        save_lead(conn, company["id"], conversation["id"] if conversation else None, caller_phone,
                  {"notes": ("Caller said: " + said) if said else "Hung up before speaking.", "intent": "other"}, complete=False)
        return "partial_lead"
    # AC booking desk
    if conversation and conversation["outcome"] in ("booked", "handoff", "lead"):
        return None
    if conversation and one(conn, "SELECT 1 x FROM messages WHERE conversation_id=? AND role='user'", (conversation["id"],)):
        tools.handoff_to_human(conn, company["id"], conversation["id"], "Caller hung up before booking; please call back", "normal")
        return "callback"
    if company.get("human_phone"):
        tools.enqueue(conn, company["id"], company["human_phone"], "missed_call", f"Missed call from {caller_phone or 'hidden number'}: hung up during the greeting.")
    return "missed_call"
