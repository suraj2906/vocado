"""Features added after the Avoca/Fastyr teardown (docs/research/teardown-2026-12-12.md)."""
import json
import sqlite3
from datetime import timedelta

import pytest
from fastapi.testclient import TestClient

from app import agent, compliance, config, tools
from app.brains import BrainReply, ToolCall
from app.channels import whatsapp
from app.db import connect
from app.main import create_app
from app.onboarding import create_company, validate


def set_rules(conn, co, rules):
    conn.execute("UPDATE companies SET rules=? WHERE id=?", (json.dumps(rules), co["id"]))
    conn.commit()
    return dict(conn.execute("SELECT * FROM companies WHERE id=?", (co["id"],)).fetchone())


def tomorrow():
    return config.now() + timedelta(days=1)


# ---- owner rules -----------------------------------------------------------------------------------

def test_closed_date_offers_no_slots(conn, co):
    d = tomorrow().strftime("%Y-%m-%d")
    set_rules(conn, co, {"closed_dates": [d]})
    assert tools.get_available_slots(conn, co["id"], date=d)["slots"] == []


def test_weekday_hours_override(conn, co):
    t = tomorrow()
    set_rules(conn, co, {"hours": {str(t.weekday()): [14, 18]}})
    starts = [s["slot_start"][11:13] for s in tools.get_available_slots(conn, co["id"], date=t.strftime("%Y-%m-%d"))["slots"]]
    assert starts == ["14", "16"]


def test_weekday_closed_via_null(conn, co):
    t = tomorrow()
    set_rules(conn, co, {"hours": {str(t.weekday()): None}})
    assert tools.get_available_slots(conn, co["id"], date=t.strftime("%Y-%m-%d"))["slots"] == []


def test_holiday_fee_on_slot_and_job_and_confirmation(conn, co):
    t = tomorrow()
    d = t.strftime("%Y-%m-%d")
    set_rules(conn, co, {"holiday_fees": {d: 100}})
    slot = tools.get_available_slots(conn, co["id"], date=d, area="Marina")["slots"][0]
    assert slot["fee_aed"] == 100 and slot["fee_label"] == "holiday fee"
    brain_calls = [BrainReply("", [ToolCall("t", "book_job", {"customer_name": "A", "customer_phone": "", "area": "Marina", "address": "Tower 1",
                                                              "service_code": "repair", "issue": "warm air", "slot_start": slot["slot_start"]})]),
                   BrainReply("ok")]

    class B:
        def step(self, *a):
            return brain_calls.pop(0)
    r = agent.handle_message(conn, B(), co, "whatsapp", "+971501", "+971501234567", "book")
    job = conn.execute("SELECT * FROM jobs WHERE id=?", (r["booked_job_id"],)).fetchone()
    assert job["fee_aed"] == 100
    conf = conn.execute("SELECT body FROM outbox WHERE kind='customer_confirmation'").fetchone()["body"]
    assert "AED 100 visit fee" in conf


def test_weekday_fee(conn, co):
    t = tomorrow()
    set_rules(conn, co, {"weekday_fees": {str(t.weekday()): 50}})
    assert tools.get_available_slots(conn, co["id"], date=t.strftime("%Y-%m-%d"))["slots"][0]["fee_aed"] == 50


def test_after_hours_follows_rules(conn, co, monkeypatch):
    n = config.now()
    co = set_rules(conn, co, {"hours": {str(n.weekday()): None}})
    assert agent.is_after_hours(co)


# ---- hand-off rules --------------------------------------------------------------------------------

def test_non_emergency_handoff_is_a_callback_not_a_transfer(conn, co):
    brain = [BrainReply("", [ToolCall("h", "handoff_to_human", {"reason": "complaint about last visit", "urgency": "normal"})]), BrainReply("A colleague will call you back.")]

    class B:
        def step(self, *a):
            return brain.pop(0)
    r = agent.handle_message(conn, B(), co, "voice", "call-7", "+971501234567", "Your technician broke my ceiling")
    assert r["handed_off"] and r["transfer_to"] is None
    alerts = conn.execute("SELECT to_phone, body FROM outbox WHERE kind='handoff_alert'").fetchall()
    assert [a["to_phone"] for a in alerts] == ["+971500000001"]  # office only, not the on-call tech
    assert "broke my ceiling" in alerts[0]["body"] and "+971501234567" in alerts[0]["body"]


def test_voice_returns_no_transfer_for_callback(tmp_path):
    app = create_app(str(tmp_path / "v.db"), brain=type("B", (), {"step": lambda self, *a: BrainReply("", [ToolCall("h", "handoff_to_human", {"reason": "refund"})]) if not hasattr(self, "done") and not setattr(self, "done", 1) else BrainReply("We'll call you back.")})())
    r = TestClient(app).post("/api/voice/demo-cool-air/turn", json={"call_id": "c", "caller_phone": "0501234567", "text": "I want a refund"}).json()
    assert r["transfer_to"] is None and r["reply"] == "We'll call you back."


# ---- disclosure and prompt -------------------------------------------------------------------------

def test_greeting_discloses_ai_and_recording(tmp_path):
    c = TestClient(create_app(str(tmp_path / "g.db")))
    g = c.get("/api/voice/demo-cool-air/greeting").json()
    assert "AI booking assistant" in g["en"] and "recorded" in g["en"] and "مسجّلة" in g["ar"]


def test_prompt_asks_permission_before_amc_and_no_fake_transfers(conn, co):
    seen = []

    class B:
        def step(self, system, *a):
            seen.append(system)
            return BrainReply("hi")
    agent.handle_message(conn, B(), co, "voice", "c1", "+9715", "hello")
    agent.handle_message(conn, B(), co, "whatsapp", "w1", "+9715", "hello")
    voice, wa = seen
    assert "ASK PERMISSION" in voice and "never say you are transferring" in voice
    assert "already heard the greeting" in voice and "AI booking assistant" in wa


# ---- WhatsApp location pin -------------------------------------------------------------------------

def test_whatsapp_location_pin_parsed():
    payload = {"entry": [{"changes": [{"value": {"metadata": {"phone_number_id": "PN"}, "messages": [
        {"from": "971501234567", "id": "w", "type": "location", "location": {"latitude": 25.08, "longitude": 55.14, "name": "Marina Gate 1", "address": "Dubai Marina"}}]}}]}]}
    m = whatsapp.parse_inbound(payload)[0]
    assert "Marina Gate 1" in m["text"] and "25.08" in m["text"] and m["from"] == "+971501234567"


# ---- marketing compliance guard --------------------------------------------------------------------

def at(h, days=0):
    return (config.now() + timedelta(days=days)).replace(hour=h, minute=0, second=0, microsecond=0)


def test_marketing_requires_consent(conn, co):
    ok, why = compliance.check_marketing(conn, co["id"], "0501234567", "amc_followup", at(10))
    assert not ok and "consent" in why


def test_amc_lead_records_consent_and_allows_followup_in_hours(conn, co):
    tools.create_amc_lead(conn, co["id"], "Omar", "0501234567", "villa")
    assert compliance.check_marketing(conn, co["id"], "+971501234567", "amc_followup", at(10)) == (True, "ok")
    assert not compliance.check_marketing(conn, co["id"], "0501234567", "amc_followup", at(19))[0]
    assert not compliance.check_marketing(conn, co["id"], "0501234567", "amc_followup", at(8))[0]


def test_frequency_caps(conn, co):
    compliance.record_consent(conn, co["id"], "0501234567", "amc_followup", True, "test")
    compliance.log_marketing(conn, co["id"], "0501234567", "voice", "unanswered", at(10))
    assert "today" in compliance.check_marketing(conn, co["id"], "0501234567", "amc_followup", at(15))[1]
    compliance.log_marketing(conn, co["id"], "0501234567", "voice", "unanswered", at(10, days=1))
    assert "week" in compliance.check_marketing(conn, co["id"], "0501234567", "amc_followup", at(10, days=2))[1]


def test_rejection_and_dncr_block_forever(conn, co):
    compliance.record_consent(conn, co["id"], "0501111111", "amc_followup", True, "t")
    compliance.log_marketing(conn, co["id"], "0501111111", "voice", "rejected", at(10))
    assert "opted out" in compliance.check_marketing(conn, co["id"], "0501111111", "amc_followup", at(10, days=10))[1]
    compliance.record_consent(conn, co["id"], "0502222222", "amc_followup", True, "t")
    compliance.add_to_dncr(conn, ["+971 50 222 2222"])
    assert "Do Not Call" in compliance.check_marketing(conn, co["id"], "0502222222", "amc_followup", at(10))[1]


def test_stop_message_opts_out_and_skips_model(conn, co):
    compliance.record_consent(conn, co["id"], "+971501234567", "amc_followup", True, "t")

    class Never:
        def step(self, *a):
            raise AssertionError("model should not be called")
    r = agent.handle_message(conn, Never(), co, "whatsapp", "+971501234567", "+971501234567", "STOP")
    assert "won't receive marketing" in r["reply"]
    assert not compliance.has_consent(conn, co["id"], "+971501234567", "amc_followup")
    assert "توقف" in compliance.OPT_OUT_WORDS and compliance.is_opt_out("توقف")
    assert not compliance.is_opt_out("please don't stop the visit")


# ---- onboarding, CSV, migration --------------------------------------------------------------------

def test_onboarding_example_config(conn):
    cfg = json.load(open("onboarding/example-company.json", encoding="utf-8"))
    co = create_company(conn, cfg)
    assert co["api_key"].startswith("vk_") and co["oncall_phone"] == "+971500000003"
    assert conn.execute("SELECT COUNT(*) FROM services WHERE company_id=?", (co["id"],)).fetchone()[0] == 5
    assert conn.execute("SELECT areas FROM technicians WHERE company_id=? ORDER BY id", (co["id"],)).fetchone()[0] == "Marina,JLT,JBR"
    with pytest.raises(ValueError):
        create_company(conn, cfg)  # duplicate slug


def test_onboarding_validation():
    errs = validate({"slug": "Bad Slug!", "services": [{"code": "x", "price_type": "weird"}], "technicians": [{}], "rules": {"hours": {"1": [20, 8]}}})
    text = " ".join(errs)
    for frag in ("missing 'name'", "slug must", "price_type", "needs name and phone", "rules.hours[1]"):
        assert frag in text


def test_jobs_csv_export_escapes_formulas(tmp_path):
    app = create_app(str(tmp_path / "c.db"))
    c = TestClient(app)
    conn = app.state.conn
    key = conn.execute("SELECT api_key FROM companies").fetchone()[0]
    slot = tools.get_available_slots(conn, 1, area="Marina")["slots"][0]["slot_start"]
    tools.book_job(conn, 1, "=HYPERLINK(\"x\")", "0501234567", "Marina", "Tower", "repair", "leak", slot)
    r = c.get("/api/jobs.csv", headers={"X-API-Key": key})
    assert r.status_code == 200 and r.headers["content-type"].startswith("text/csv")
    assert "'=HYPERLINK" in r.text and "slot_start" in r.text.splitlines()[0]
    assert c.get("/api/jobs.csv").status_code == 401


def test_old_database_is_migrated(tmp_path):
    p = str(tmp_path / "old.db")
    old = sqlite3.connect(p)
    # the first release's schema for these two tables (commit de4808e)
    old.execute("CREATE TABLE companies(id INTEGER PRIMARY KEY, slug TEXT UNIQUE, name TEXT, api_key TEXT UNIQUE, languages TEXT, open_hour INTEGER DEFAULT 8,"
                " close_hour INTEGER DEFAULT 20, human_phone TEXT, owner_phone TEXT, wa_phone_number_id TEXT, avg_job_value_aed REAL DEFAULT 250, amc_pitch TEXT DEFAULT '')")
    old.execute("CREATE TABLE jobs(id INTEGER PRIMARY KEY, company_id INTEGER, customer_name TEXT, customer_phone TEXT, area TEXT, address TEXT, service_code TEXT,"
                " issue TEXT, slot_start TEXT, slot_end TEXT, technician_id INTEGER, status TEXT DEFAULT 'booked', source TEXT, quote_aed REAL, conversation_id INTEGER, created_at TEXT)")
    old.execute("INSERT INTO companies(slug,name,api_key) VALUES('old','Old Co','k')")
    old.commit()
    old.close()
    conn = connect(p)
    assert {"oncall_phone", "rules"} <= {r[1] for r in conn.execute("PRAGMA table_info(companies)")}
    assert "fee_aed" in {r[1] for r in conn.execute("PRAGMA table_info(jobs)")}
    assert conn.execute("SELECT rules FROM companies WHERE slug='old'").fetchone()[0] == "{}"  # existing rows get the default
