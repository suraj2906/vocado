"""Twilio voice bridge and the lead-qualifier vertical (Mumbai real estate test line)."""
import json
from urllib.parse import urlencode

import pytest
from fastapi.testclient import TestClient

from app import agent, delivery, leads
from app.brains import BrainReply, ToolCall
from app.channels import twilio
from app.main import create_app
from app.onboarding import create_company, validate

LEAD_CFG = {"vertical": "lead_qualifier", "slug": "mumbai-test", "name": "Asha Realty & Co", "owner_phone": "+919800000001",
            "settings": {"owner_name": "Asha", "city": "Mumbai", "utc_offset_minutes": 330, "messaging_provider": "twilio_whatsapp",
                         "voice": {"tts_voice": "Polly.Aditi", "stt_language": "en-IN"}}}


@pytest.fixture
def tw(tmp_path, monkeypatch):
    monkeypatch.delenv("TWILIO_AUTH_TOKEN", raising=False)
    app = create_app(str(tmp_path / "tw.db"))
    co = create_company(app.state.conn, LEAD_CFG)
    c = TestClient(app)
    c.conn, c.co, c.key = app.state.conn, co, co["api_key"]
    return c


def post(c, path, **params):
    return c.post(path, content=urlencode(params), headers={"Content-Type": "application/x-www-form-urlencoded"})


# ---- signature -------------------------------------------------------------------------------------

def test_signature_roundtrip_and_tamper(monkeypatch):
    monkeypatch.setenv("TWILIO_AUTH_TOKEN", "tok")
    url, params = "https://x.example/twilio/voice/a/turn?miss=0", {"CallSid": "CA1", "From": "+919800000002", "SpeechResult": "hi"}
    sig = twilio.expected_signature("tok", url, params)
    assert twilio.verify(url, params, sig)
    assert not twilio.verify(url, {**params, "From": "+911"}, sig)
    assert not twilio.verify(url.replace("miss=0", "miss=1"), params, sig)
    assert not twilio.verify(url, params, None)


def test_endpoint_rejects_unsigned_when_token_set(tw, monkeypatch):
    monkeypatch.setenv("TWILIO_AUTH_TOKEN", "tok")
    assert post(tw, "/twilio/voice/mumbai-test", CallSid="CA1", From="+919800000002").status_code == 403
    monkeypatch.setenv("PUBLIC_BASE_URL", "https://pub.example")
    params = {"CallSid": "CA1", "From": "+919800000002"}
    sig = twilio.expected_signature("tok", "https://pub.example/twilio/voice/mumbai-test", params)
    r = tw.post("/twilio/voice/mumbai-test", content=urlencode(params), headers={"Content-Type": "application/x-www-form-urlencoded", "X-Twilio-Signature": sig})
    assert r.status_code == 200


# ---- call flow -------------------------------------------------------------------------------------

def test_incoming_call_greets_with_ai_disclosure_and_listens(tw):
    r = post(tw, "/twilio/voice/mumbai-test", CallSid="CA1", From="+919800000002")
    x = r.text
    assert r.headers["content-type"].startswith("application/xml")
    assert '<Gather input="speech"' in x and 'action="/twilio/voice/mumbai-test/turn?miss=0"' in x and 'language="en-IN"' in x
    assert 'voice="Polly.Aditi"' in x and "AI assistant" in x and "Asha" in x


def test_xml_escaping():
    x = twilio.gather('Tom & Jerry <say> "hi"', "/t?a=1&b=2", "Polly.Aditi", "en-IN")
    assert "Tom &amp; Jerry &lt;say&gt;" in x and 'action="/t?a=1&amp;b=2"' in x


def test_full_offline_call_saves_lead_alerts_owner_and_hangs_up(tw):
    sid, frm = "CA9", "+919811112222"
    answers = ["I want to buy a flat", "Andheri West or Versova", "2 BHK", "around 2 crore", "within 1 month", "My name is Rohan Mehta"]
    for a in answers[:-1]:
        r = post(tw, "/twilio/voice/mumbai-test/turn", CallSid=sid, From=frm, SpeechResult=a)
        assert "<Gather" in r.text
    r = post(tw, "/twilio/voice/mumbai-test/turn", CallSid=sid, From=frm, SpeechResult=answers[-1])
    assert "<Hangup/>" in r.text and "Goodbye" in r.text
    lead = tw.get("/api/leads", headers={"X-API-Key": tw.key}).json()[0]
    assert lead["name"] == "Rohan Mehta" and lead["intent"] == "buy" and lead["score"] == "hot" and lead["phone"] == frm
    assert lead["details"]["locations"] == "Andheri West or Versova"
    alert = tw.conn.execute("SELECT * FROM outbox WHERE kind='lead_alert'").fetchone()
    assert alert["to_phone"] == "+919800000001"
    assert "New enquiry (HOT)" in alert["body"] and "wa.me/919811112222" in alert["body"] and "2 crore" in alert["body"]
    # call ends: status callback must not create a duplicate
    assert post(tw, "/twilio/voice/mumbai-test/status", CallSid=sid, From=frm, CallStatus="completed").json()["result"] is None


def test_silence_reprompts_once_then_hangs_up(tw):
    r1 = post(tw, "/twilio/voice/mumbai-test/turn", CallSid="CA2", From="+919800000003", SpeechResult="")
    assert "didn't catch that" in r1.text and "miss=1" in r1.text
    r2 = post(tw, "/twilio/voice/mumbai-test/turn?miss=1", CallSid="CA2", From="+919800000003", SpeechResult="")
    assert "<Hangup/>" in r2.text


def test_hangup_before_details_still_reaches_owner(tw):
    post(tw, "/twilio/voice/mumbai-test/turn", CallSid="CA3", From="+919800000004", SpeechResult="looking for a shop on rent in Dadar")
    r = post(tw, "/twilio/voice/mumbai-test/status", CallSid="CA3", From="+919800000004", CallStatus="completed").json()
    assert r["result"] == "partial_lead"
    body = tw.conn.execute("SELECT body FROM outbox WHERE kind='lead_alert'").fetchone()["body"]
    assert body.startswith("Incomplete call") and "shop on rent in Dadar" in body
    # a caller who hangs up during the greeting is still reported
    post(tw, "/twilio/voice/mumbai-test/status", CallSid="CA4", From="+919800000005", CallStatus="completed")
    assert tw.conn.execute("SELECT COUNT(*) FROM leads WHERE phone='+919800000005' AND complete=0").fetchone()[0] == 1


def test_non_final_status_is_ignored(tw):
    assert post(tw, "/twilio/voice/mumbai-test/status", CallSid="CA5", From="+9198", CallStatus="ringing").json() == {"ok": True}


def test_hidden_caller_id(tw):
    r = post(tw, "/twilio/voice/mumbai-test/turn", CallSid="CA6", From="anonymous", SpeechResult="I want to rent")
    assert r.status_code == 200
    assert tw.conn.execute("SELECT customer_phone FROM conversations WHERE external_id='CA6'").fetchone()[0] == ""


# ---- AC vertical over Twilio -----------------------------------------------------------------------

def test_ac_emergency_over_twilio_dials_on_call(tmp_path, monkeypatch):
    monkeypatch.delenv("TWILIO_AUTH_TOKEN", raising=False)
    c = TestClient(create_app(str(tmp_path / "ac.db")))
    r = post(c, "/twilio/voice/demo-cool-air/turn", CallSid="CA7", From="+971501234567", SpeechResult="I smell gas from the AC")
    assert "<Dial>+971500000003</Dial>" in r.text and "switch off" in r.text


def test_ac_missed_and_abandoned_calls_alert_office(tmp_path, monkeypatch):
    monkeypatch.delenv("TWILIO_AUTH_TOKEN", raising=False)
    app = create_app(str(tmp_path / "ac2.db"))
    c = TestClient(app)
    assert post(c, "/twilio/voice/demo-cool-air/status", CallSid="CA8", From="+971501111111", CallStatus="completed").json()["result"] == "missed_call"
    post(c, "/twilio/voice/demo-cool-air/turn", CallSid="CA9", From="+971502222222", SpeechResult="my AC is not cooling")
    assert post(c, "/twilio/voice/demo-cool-air/status", CallSid="CA9", From="+971502222222", CallStatus="completed").json()["result"] == "callback"
    kinds = [r[0] for r in app.state.conn.execute("SELECT kind FROM outbox ORDER BY id")]
    assert "missed_call" in kinds and "handoff_alert" in kinds


# ---- lead logic ------------------------------------------------------------------------------------

def test_lead_vertical_skips_ac_emergency_keywords(tw):
    co = dict(tw.conn.execute("SELECT * FROM companies WHERE slug='mumbai-test'").fetchone())
    r = agent.handle_message(tw.conn, type("B", (), {"step": lambda self, *a: BrainReply("Which area?")})(), co, "voice", "CA10", "+919800000006",
                             "flat should have a gas pipeline connection")
    assert not r["handed_off"] and r["reply"] == "Which area?"


def test_lead_tools_and_prompt(tw):
    co = dict(tw.conn.execute("SELECT * FROM companies WHERE slug='mumbai-test'").fetchone())
    seen = {}

    class B:
        def step(self, system, messages, tools):
            seen.update(system=system, tools=[t["name"] for t in tools])
            return BrainReply("ok")
    agent.handle_message(tw.conn, B(), co, "voice", "CA11", "+919800000007", "hello")
    assert seen["tools"] == ["save_lead", "handoff_to_human", "end_call"]
    for frag in ("Asha", "Mumbai", "lakh and crore", "Devanagari", "never discuss brokerage", "Never ask for Aadhaar", "India time"):
        assert frag in seen["system"], frag


def test_end_call_stops_the_loop(tw):
    co = dict(tw.conn.execute("SELECT * FROM companies WHERE slug='mumbai-test'").fetchone())
    calls = [BrainReply("Thanks, goodbye.", [ToolCall("e", "end_call", {"reason": "done"})])]

    class B:
        def step(self, *a):
            return calls.pop(0)  # a second call would raise IndexError
    r = agent.handle_message(tw.conn, B(), co, "voice", "CA12", "+919800000008", "that's all")
    assert r["end_call"] and r["reply"] == "Thanks, goodbye."


def test_save_lead_needs_name_or_phone_and_updates_in_place(tw):
    cid = tw.co["id"]
    assert "error" in leads.save_lead(tw.conn, cid, None, "", {"intent": "buy"})
    tw.conn.execute("INSERT INTO conversations(id,company_id,channel,external_id,started_at,last_at) VALUES(77,?, 'voice','CAx','t','t')", (cid,))
    tw.conn.commit()
    a = leads.save_lead(tw.conn, cid, 77, "+919800000009", {"intent": "rent", "name": "Priya"})
    b = leads.save_lead(tw.conn, cid, 77, "+919800000009", {"intent": "rent", "name": "Priya", "budget": "60k"})
    assert a["lead_id"] == b["lead_id"]
    bodies = [r[0] for r in tw.conn.execute("SELECT body FROM outbox WHERE kind='lead_alert' ORDER BY id")]
    assert bodies[0].startswith("New enquiry") and bodies[1].startswith("Updated enquiry")


def test_scoring():
    assert leads.score({"intent": "buy", "timeline": "immediate", "budget": "2 cr"}) == "hot"
    assert leads.score({"intent": "sell", "timeline": "within_1_month"}) == "hot"
    assert leads.score({"intent": "buy", "timeline": "1_3_months"}) == "warm"
    assert leads.score({"intent": "buy", "budget": "1 cr", "financing": "home loan approved"}) == "warm"
    assert leads.score({"intent": "rent", "timeline": "exploring"}) == "cold"


# ---- delivery through Twilio ----------------------------------------------------------------------

class FakeResp:
    def __init__(self, ok=True):
        self.ok = ok

    def raise_for_status(self):
        if not self.ok:
            raise RuntimeError("HTTP 400")

    def json(self):
        return {"sid": "SM1"}


def test_twilio_whatsapp_delivery(tw, monkeypatch):
    from app import tools
    monkeypatch.setenv("TWILIO_ACCOUNT_SID", "AC123")
    monkeypatch.setenv("TWILIO_AUTH_TOKEN", "tok")
    monkeypatch.setenv("TWILIO_WHATSAPP_FROM", "whatsapp:+14155238886")
    sent = []
    monkeypatch.setattr(twilio.httpx, "post", lambda url, data, auth, timeout: sent.append((url, data, auth)) or FakeResp())
    tools.enqueue(tw.conn, tw.co["id"], "+919800000001", "lead_alert", "New enquiry")
    assert delivery.send_pending(tw.conn, tw.co["id"]) == 1
    url, data, auth = sent[0]
    assert url.endswith("/Accounts/AC123/Messages.json") and data == {"From": "whatsapp:+14155238886", "To": "whatsapp:+919800000001", "Body": "New enquiry"}
    assert auth == ("AC123", "tok")
    assert tw.conn.execute("SELECT sent FROM outbox").fetchone()[0] == 1


def test_delivery_uses_template_when_configured(tw, monkeypatch):
    from app import tools
    for k, v in {"TWILIO_ACCOUNT_SID": "AC1", "TWILIO_AUTH_TOKEN": "t", "TWILIO_WHATSAPP_FROM": "whatsapp:+1"}.items():
        monkeypatch.setenv(k, v)
    st = json.loads(tw.co["settings"])
    st["twilio_content_sid"] = "HX123"
    tw.conn.execute("UPDATE companies SET settings=? WHERE id=?", (json.dumps(st), tw.co["id"]))
    tw.conn.commit()
    sent = []
    monkeypatch.setattr(twilio.httpx, "post", lambda url, data, auth, timeout: sent.append(data) or FakeResp())
    tools.enqueue(tw.conn, tw.co["id"], "+919800000001", "lead_alert", "New enquiry text")
    delivery.send_pending(tw.conn, tw.co["id"])
    assert sent[0]["ContentSid"] == "HX123" and json.loads(sent[0]["ContentVariables"]) == {"1": "New enquiry text"} and "Body" not in sent[0]


def test_delivery_failure_retries_then_stops(tw, monkeypatch):
    from app import tools
    for k, v in {"TWILIO_ACCOUNT_SID": "AC1", "TWILIO_AUTH_TOKEN": "t", "TWILIO_WHATSAPP_FROM": "whatsapp:+1"}.items():
        monkeypatch.setenv(k, v)
    monkeypatch.setattr(twilio.httpx, "post", lambda *a, **k: FakeResp(ok=False))
    tools.enqueue(tw.conn, tw.co["id"], "+919800000001", "lead_alert", "x")
    for _ in range(5):
        delivery.send_pending(tw.conn, tw.co["id"])
    row = tw.conn.execute("SELECT sent, attempts, error FROM outbox").fetchone()
    assert row["sent"] == 0 and row["attempts"] == delivery.MAX_ATTEMPTS and "HTTP 400" in row["error"]


def test_unconfigured_twilio_leaves_messages_queued(tw, monkeypatch):
    from app import tools
    monkeypatch.delenv("TWILIO_ACCOUNT_SID", raising=False)
    tools.enqueue(tw.conn, tw.co["id"], "+919800000001", "lead_alert", "x")
    assert delivery.send_pending(tw.conn, tw.co["id"]) == 0
    assert tw.conn.execute("SELECT attempts FROM outbox").fetchone()[0] == 0


# ---- onboarding ------------------------------------------------------------------------------------

def test_mumbai_template_requires_filling_in():
    cfg = json.load(open("onboarding/mumbai-realestate-test.json", encoding="utf-8"))
    errs = " ".join(validate(cfg))
    assert "placeholder at name" in errs and "placeholder at owner_phone" in errs and "settings.owner_name" in errs
    filled = {**cfg, "name": "Asha Realty", "owner_phone": "+919812345678", "settings": {**cfg["settings"], "owner_name": "Asha"}}
    assert validate(filled) == []
    assert any("international format" in e for e in validate({**filled, "owner_phone": "09812345678"}))
