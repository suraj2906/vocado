"""Business actions the agent can take. Pure functions over the DB, so they are testable without an LLM."""
from __future__ import annotations

from datetime import datetime, timedelta

from . import config
from .db import dumps, one, rows, tx
from .phone import normalize_uae

WINDOW_HOURS = 2
LEAD_TIME_HOURS = 2
MAX_SLOTS = 6

EMERGENCY_WORDS = [
    "gas", "burning smell", "smell of burning", "burning", "smoke", "spark", "sparks", "fire", "electric shock",
    "shock", "flood", "flooding", "water pouring", "short circuit", "melting",
    "غاز", "حريق", "دخان", "شرارة", "رائحة احتراق", "ماس كهربائي", "تسريب مياه", "غرق",
    "धुआं", "आग", "गैस", "چنگاری", "دھواں", "آگ",
]


def is_emergency(text: str) -> bool:
    t = (text or "").lower()
    return any(w in t for w in EMERGENCY_WORDS)


def get_company(conn, company_id: int) -> dict:
    return one(conn, "SELECT * FROM companies WHERE id=?", (company_id,))


def list_services(conn, company_id: int) -> list[dict]:
    return rows(conn, "SELECT code,name_en,name_ar,price_aed,price_type,duration_min FROM services WHERE company_id=?", (company_id,))


def get_price(conn, company_id: int, service_code: str) -> dict:
    s = one(conn, "SELECT * FROM services WHERE company_id=? AND code=?", (company_id, service_code))
    if not s:
        return {"error": f"unknown service_code {service_code!r}", "valid_codes": [x["code"] for x in list_services(conn, company_id)]}
    note = {
        "from": "Starting price. Final price is confirmed by the technician after inspection.",
        "fixed": "Fixed price.",
        "inspection": "Inspection fee only. Repair quoted after diagnosis.",
    }.get(s["price_type"], "")
    return {"service": s["name_en"], "price_aed": s["price_aed"], "price_type": s["price_type"], "note": note}


def _techs_for_area(conn, company_id: int, area: str | None) -> list[dict]:
    techs = rows(conn, "SELECT * FROM technicians WHERE company_id=? AND active=1", (company_id,))
    if not area:
        return techs
    a = area.lower()
    out = []
    for t in techs:
        areas = [x.strip().lower() for x in (t["areas"] or "").split(",") if x.strip()]
        if not areas or any(a in x or x in a for x in areas):
            out.append(t)
    return out


def _booked_count(conn, company_id: int, slot_start: str, tech_ids: list[int]) -> int:
    if not tech_ids:
        return 0
    q = ",".join("?" * len(tech_ids))
    return one(conn, f"SELECT COUNT(*) c FROM jobs WHERE company_id=? AND slot_start=? AND status!='cancelled' AND technician_id IN ({q})",
               (company_id, slot_start, *tech_ids))["c"]


def get_available_slots(conn, company_id: int, date: str | None = None, area: str | None = None, days: int = 3) -> dict:
    """date = YYYY-MM-DD in Dubai time. Without a date, look at the next `days` days."""
    co = get_company(conn, company_id)
    techs = _techs_for_area(conn, company_id, area)
    if not techs:
        return {"slots": [], "note": "No technician covers that area. Hand off to a human."}
    ids = [t["id"] for t in techs]
    earliest = config.now() + timedelta(hours=LEAD_TIME_HOURS)
    if date:
        try:
            start_day = datetime.fromisoformat(date).replace(tzinfo=config.DUBAI)
        except ValueError:
            return {"error": "date must be YYYY-MM-DD"}
        day_list = [start_day]
    else:
        base = config.now().replace(hour=0, minute=0, second=0, microsecond=0)
        day_list = [base + timedelta(days=i) for i in range(days)]
    slots = []
    for day in day_list:
        h = co["open_hour"]
        while h + WINDOW_HOURS <= co["close_hour"]:
            s = day.replace(hour=h, minute=0, second=0, microsecond=0)
            if s >= earliest:
                iso = s.isoformat(timespec="minutes")
                free = len(ids) - _booked_count(conn, company_id, iso, ids)
                if free > 0:
                    slots.append({"slot_start": iso, "label": s.strftime("%a %d %b, %-I%p") + "-" + (s + timedelta(hours=WINDOW_HOURS)).strftime("%-I%p")})
            h += WINDOW_HOURS
    return {"slots": slots[:MAX_SLOTS], "timezone": "Asia/Dubai"}


def book_job(conn, company_id: int, customer_name: str, customer_phone: str, area: str, address: str,
             service_code: str, issue: str, slot_start: str, source: str = "agent", conversation_id: int | None = None) -> dict:
    svc = one(conn, "SELECT * FROM services WHERE company_id=? AND code=?", (company_id, service_code))
    if not svc:
        return {"error": f"unknown service_code {service_code!r}"}
    if not (customer_name or "").strip() or not (address or "").strip() or not (area or "").strip():
        return {"error": "customer_name, area and address are required before booking"}
    phone = normalize_uae(customer_phone)
    if len(phone) < 9:
        return {"error": "a valid customer phone number is required"}
    try:
        start = datetime.fromisoformat(slot_start)
    except ValueError:
        return {"error": "slot_start must be an ISO datetime from get_available_slots"}
    iso = start.astimezone(config.DUBAI).isoformat(timespec="minutes")
    existing = one(conn, "SELECT * FROM jobs WHERE company_id=? AND customer_phone=? AND slot_start=? AND status!='cancelled'", (company_id, phone, iso))
    if existing:
        return {"job_id": existing["id"], "status": "already_booked", "slot_start": iso}
    avail = get_available_slots(conn, company_id, date=iso[:10], area=area)
    if iso not in [s["slot_start"] for s in avail.get("slots", [])]:
        return {"error": "That slot is no longer available. Call get_available_slots again and offer new options."}
    techs = _techs_for_area(conn, company_id, area)
    free = []
    for t in techs:
        load = _booked_count(conn, company_id, iso, [t["id"]])
        if load == 0:
            day_load = one(conn, "SELECT COUNT(*) c FROM jobs WHERE technician_id=? AND substr(slot_start,1,10)=? AND status!='cancelled'", (t["id"], iso[:10]))["c"]
            free.append((day_load, t))
    if not free:
        return {"error": "That slot is no longer available. Call get_available_slots again and offer new options."}
    tech = sorted(free, key=lambda x: x[0])[0][1]
    end = (start + timedelta(hours=WINDOW_HOURS)).astimezone(config.DUBAI).isoformat(timespec="minutes")
    with tx(conn):
        cur = conn.execute(
            "INSERT INTO jobs(company_id,customer_name,customer_phone,area,address,service_code,issue,slot_start,slot_end,technician_id,source,quote_aed,conversation_id,created_at)"
            " VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
            (company_id, customer_name.strip(), phone, area.strip(), address.strip(), service_code, issue, iso, end, tech["id"], source,
             svc["price_aed"], conversation_id, config.now().isoformat(timespec="seconds")))
        job_id = cur.lastrowid
        if conversation_id:
            conn.execute("UPDATE conversations SET outcome='booked' WHERE id=?", (conversation_id,))
    card = (f"New job #{job_id}\n{svc['name_en']}\n{iso[:10]} {iso[11:16]}-{end[11:16]}\n{customer_name} {phone}\n{area}, {address}\nIssue: {issue}")
    enqueue(conn, company_id, tech["phone"], "technician_job_card", card)
    return {"job_id": job_id, "status": "booked", "slot_start": iso, "technician": tech["name"].split()[0],
            "price_aed": svc["price_aed"], "price_type": svc["price_type"]}


def find_customer_jobs(conn, company_id: int, phone: str) -> dict:
    p = normalize_uae(phone)
    j = rows(conn, "SELECT id,service_code,slot_start,status,area FROM jobs WHERE company_id=? AND customer_phone=? AND status IN ('booked','dispatched') ORDER BY slot_start", (company_id, p))
    return {"jobs": j}


def cancel_job(conn, company_id: int, job_id: int, phone: str) -> dict:
    j = one(conn, "SELECT * FROM jobs WHERE id=? AND company_id=?", (job_id, company_id))
    if not j or j["customer_phone"] != normalize_uae(phone):
        return {"error": "No such job for this phone number."}
    with tx(conn):
        conn.execute("UPDATE jobs SET status='cancelled' WHERE id=?", (job_id,))
    return {"job_id": job_id, "status": "cancelled"}


def create_amc_lead(conn, company_id: int, name: str, phone: str, property_type: str, notes: str = "", conversation_id: int | None = None) -> dict:
    with tx(conn):
        cur = conn.execute("INSERT INTO amc_leads(company_id,name,phone,property_type,notes,conversation_id,created_at) VALUES(?,?,?,?,?,?,?)",
                           (company_id, name, normalize_uae(phone), property_type, notes, conversation_id, config.now().isoformat(timespec="seconds")))
    return {"lead_id": cur.lastrowid, "status": "recorded", "next": "Sales will call within one working day."}


def handoff_to_human(conn, company_id: int, conversation_id: int | None, reason: str, urgency: str = "normal") -> dict:
    urgency = urgency if urgency in ("normal", "urgent", "emergency") else "normal"
    with tx(conn):
        conn.execute("INSERT INTO handoffs(company_id,conversation_id,reason,urgency,created_at) VALUES(?,?,?,?,?)",
                     (company_id, conversation_id, reason, urgency, config.now().isoformat(timespec="seconds")))
        if conversation_id:
            conn.execute("UPDATE conversations SET outcome='handoff' WHERE id=?", (conversation_id,))
    co = get_company(conn, company_id)
    if co["human_phone"]:
        enqueue(conn, company_id, co["human_phone"], "handoff_alert", f"[{urgency.upper()}] Vocado hand-off: {reason}")
    return {"status": "handed_off", "human_phone": co["human_phone"], "urgency": urgency}


def enqueue(conn, company_id: int, to_phone: str, kind: str, body: str) -> int:
    with tx(conn):
        cur = conn.execute("INSERT INTO outbox(company_id,to_phone,kind,body,created_at) VALUES(?,?,?,?,?)",
                           (company_id, to_phone, kind, body, config.now().isoformat(timespec="seconds")))
    return cur.lastrowid


# ---- Tool schemas for the LLM (Anthropic format) -------------------------------------------------

TOOL_SCHEMAS = [
    {"name": "get_available_slots", "description": "List open 2-hour visit windows. Call before offering any time. Dates are Asia/Dubai.",
     "input_schema": {"type": "object", "properties": {"date": {"type": "string", "description": "YYYY-MM-DD, optional"}, "area": {"type": "string", "description": "Dubai area, e.g. Marina, JVC, Deira"}}}},
    {"name": "get_price", "description": "Price for one service code from the company price list. Never quote a price from memory.",
     "input_schema": {"type": "object", "properties": {"service_code": {"type": "string"}}, "required": ["service_code"]}},
    {"name": "book_job", "description": "Book the visit. Only call after the customer confirmed name, area, full address, issue and a slot you offered.",
     "input_schema": {"type": "object", "properties": {
         "customer_name": {"type": "string"}, "customer_phone": {"type": "string"}, "area": {"type": "string"}, "address": {"type": "string", "description": "Building, apartment/villa number, street"},
         "service_code": {"type": "string"}, "issue": {"type": "string", "description": "One-line description in English"}, "slot_start": {"type": "string", "description": "slot_start value exactly as returned by get_available_slots"}},
      "required": ["customer_name", "customer_phone", "area", "address", "service_code", "issue", "slot_start"]}},
    {"name": "find_my_jobs", "description": "Upcoming jobs for the phone number the customer is contacting from.",
     "input_schema": {"type": "object", "properties": {"phone": {"type": "string"}}, "required": ["phone"]}},
    {"name": "cancel_job", "description": "Cancel a job after the customer clearly asks.",
     "input_schema": {"type": "object", "properties": {"job_id": {"type": "integer"}, "phone": {"type": "string"}}, "required": ["job_id", "phone"]}},
    {"name": "create_amc_lead", "description": "Record interest in an annual maintenance contract. Offer once, after the booking, never during an urgent call.",
     "input_schema": {"type": "object", "properties": {"name": {"type": "string"}, "phone": {"type": "string"}, "property_type": {"type": "string", "description": "apartment, villa, office, shop"}, "notes": {"type": "string"}}, "required": ["name", "phone", "property_type"]}},
    {"name": "handoff_to_human", "description": "Pass to staff: emergencies, complaints, price disputes, commercial quotes, anything outside the price list, or when the customer asks for a person.",
     "input_schema": {"type": "object", "properties": {"reason": {"type": "string"}, "urgency": {"type": "string", "enum": ["normal", "urgent", "emergency"]}}, "required": ["reason"]}},
]


def run_tool(conn, company_id: int, conversation_id: int | None, channel: str, caller_phone: str, name: str, args: dict) -> dict:
    """Dispatch an LLM tool call. Always returns a JSON-serialisable dict, never raises into the model loop."""
    try:
        if name == "get_available_slots":
            return get_available_slots(conn, company_id, args.get("date"), args.get("area"))
        if name == "get_price":
            return get_price(conn, company_id, args["service_code"])
        if name == "book_job":
            a = dict(args)
            if not (a.get("customer_phone") or "").strip():
                a["customer_phone"] = caller_phone  # models often leave it blank when the caller is the customer
            return book_job(conn, company_id, conversation_id=conversation_id, source=channel, **a)
        if name == "find_my_jobs":
            return find_customer_jobs(conn, company_id, args.get("phone") or caller_phone)
        if name == "cancel_job":
            return cancel_job(conn, company_id, int(args["job_id"]), args.get("phone") or caller_phone)
        if name == "create_amc_lead":
            return create_amc_lead(conn, company_id, args["name"], args.get("phone") or caller_phone, args["property_type"], args.get("notes", ""), conversation_id)
        if name == "handoff_to_human":
            return handoff_to_human(conn, company_id, conversation_id, args["reason"], args.get("urgency", "normal"))
        return {"error": f"unknown tool {name}"}
    except TypeError as e:
        return {"error": f"bad arguments: {e}"}
    except KeyError as e:
        return {"error": f"missing argument {e}"}
