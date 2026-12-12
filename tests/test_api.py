import hashlib
import hmac
import json

import pytest
from fastapi.testclient import TestClient

from app import reports
from app.channels import whatsapp
from app.main import create_app


@pytest.fixture
def client(tmp_path):
    app = create_app(str(tmp_path / "t.db"))
    c = TestClient(app)
    c.key = app.state.conn.execute("SELECT api_key FROM companies").fetchone()[0]
    c.conn = app.state.conn
    return c


def H(c):
    return {"X-API-Key": c.key}


def test_dashboard_requires_key(client):
    assert client.get("/api/jobs").status_code == 401
    assert client.get("/api/jobs", headers={"X-API-Key": "wrong"}).status_code == 401
    assert client.get("/api/jobs", headers=H(client)).status_code == 200


def test_voice_turn_flow_and_hand_off_transfer_number(client):
    r = client.post("/api/voice/demo-cool-air/turn", json={"call_id": "c1", "caller_phone": "0501234567", "text": "I can smell gas"})
    j = r.json()
    assert r.status_code == 200 and j["transfer_to"] == "+971500000003" and "switch off" in j["reply"]  # on-call tech


def test_voice_unknown_company_404(client):
    assert client.post("/api/voice/nope/turn", json={"call_id": "x", "text": "hi"}).status_code == 404


def test_voice_secret_enforced_when_configured(client, monkeypatch):
    monkeypatch.setenv("VOICE_SHARED_SECRET", "s3cret")
    body = {"call_id": "c", "text": "hi"}
    assert client.post("/api/voice/demo-cool-air/turn", json=body).status_code == 401
    assert client.post("/api/voice/demo-cool-air/turn", json=body, headers={"X-Voice-Secret": "s3cret"}).status_code == 200


def test_whatsapp_verify_handshake(client):
    ok = client.get("/webhook/whatsapp", params={"hub.mode": "subscribe", "hub.verify_token": "change-me", "hub.challenge": "1234"})
    assert ok.text == "1234"
    assert client.get("/webhook/whatsapp", params={"hub.mode": "subscribe", "hub.verify_token": "bad", "hub.challenge": "1"}).status_code == 403


def wa_payload(pnid, frm, text):
    return {"entry": [{"changes": [{"value": {"metadata": {"phone_number_id": pnid}, "messages": [{"from": frm.lstrip("+"), "id": "wamid.1", "type": "text", "text": {"body": text}}]}}]}]}


def test_whatsapp_inbound_routes_to_company_and_queues_reply(client):
    client.conn.execute("UPDATE companies SET wa_phone_number_id='PN1'")
    client.conn.commit()
    r = client.post("/webhook/whatsapp", json=wa_payload("PN1", "+971501234567", "My AC is not cooling"))
    assert r.json() == {"handled": 1}
    out = client.get("/api/outbox", headers=H(client)).json()
    assert any(o["kind"] == "agent_reply" and o["to_phone"] == "+971501234567" for o in out)
    # unknown business number is ignored, not an error
    assert client.post("/webhook/whatsapp", json=wa_payload("UNKNOWN", "+9715", "hi")).json() == {"handled": 0}


def test_whatsapp_signature(monkeypatch):
    monkeypatch.setenv("WHATSAPP_APP_SECRET", "sek")
    body = b'{"a":1}'
    good = "sha256=" + hmac.new(b"sek", body, hashlib.sha256).hexdigest()
    assert whatsapp.verify_signature(body, good)
    assert not whatsapp.verify_signature(body, "sha256=deadbeef")
    assert not whatsapp.verify_signature(body, None)


def test_whatsapp_bad_signature_rejected(client, monkeypatch):
    monkeypatch.setenv("WHATSAPP_APP_SECRET", "sek")
    assert client.post("/webhook/whatsapp", content=json.dumps(wa_payload("PN1", "+9715", "hi")), headers={"x-hub-signature-256": "sha256=00"}).status_code == 401


def test_job_patch_and_tenant_scoping(client):
    from app import tools
    conn = client.conn
    slot = tools.get_available_slots(conn, 1, area="Deira")["slots"][0]["slot_start"]
    j = tools.book_job(conn, 1, "Raj", "0501234567", "Deira", "Al Rigga bldg 3", "repair", "leak", slot)
    assert client.patch(f"/api/jobs/{j['job_id']}", json={"status": "done"}, headers=H(client)).json()["status"] == "done"
    assert client.patch(f"/api/jobs/{j['job_id']}", json={"status": "weird"}, headers=H(client)).status_code == 400
    conn.execute("INSERT INTO companies(slug,name,api_key) VALUES('b','B','kb')")
    conn.commit()
    assert client.patch(f"/api/jobs/{j['job_id']}", json={"status": "done"}, headers={"X-API-Key": "kb"}).status_code == 404
    assert client.get("/api/jobs", headers={"X-API-Key": "kb"}).json() == []


def test_weekly_report_counts_after_hours_value(client):
    from app import tools
    conn = client.conn
    conn.execute("INSERT INTO conversations(id,company_id,channel,customer_phone,external_id,started_at,last_at,after_hours) VALUES(1,1,'voice','+9715','c',datetime('now'),datetime('now'),1)")
    conn.execute("UPDATE conversations SET started_at=?, last_at=?", (reports.config.now().isoformat(), reports.config.now().isoformat()))
    conn.commit()
    slot = tools.get_available_slots(conn, 1, area="Marina")["slots"][0]["slot_start"]
    tools.book_job(conn, 1, "A", "0501234567", "Marina", "x", "repair", "i", slot, conversation_id=1)
    r = client.get("/api/report/weekly", headers=H(client)).json()
    assert r["jobs_booked"] == 1 and r["jobs_booked_after_hours"] == 1 and r["after_hours_value_aed"] == 150
    assert "you would likely have missed" in r["text"]


def test_demo_chat_endpoint(client):
    r = client.post("/api/demo/chat", json={"session": "s1", "text": "my ac is leaking"})
    assert r.status_code == 200 and r.json()["reply"]


def test_dashboard_page_served(client):
    assert client.get("/").status_code == 200


def test_concurrent_requests_do_not_share_a_connection(client):
    """Regression: the dashboard fires /api/jobs and /api/technicians in parallel; a shared sqlite connection
    across FastAPI's thread pool failed with 'bad parameter or other API misuse'."""
    from concurrent.futures import ThreadPoolExecutor

    from app import tools
    for area in ("Marina", "Deira"):
        slot = tools.get_available_slots(client.conn, 1, area=area)["slots"][0]["slot_start"]
        tools.book_job(client.conn, 1, "A", "050123456" + str(len(area) % 10), area, "x", "repair", "i", slot)
    paths = ["/api/jobs", "/api/technicians", "/api/conversations", "/api/report/weekly", "/api/outbox"] * 12
    with ThreadPoolExecutor(max_workers=12) as ex:
        codes = list(ex.map(lambda p: client.get(p, headers=H(client)).status_code, paths))
    assert codes == [200] * len(paths)


def test_threadlocal_connection_rejects_memory():
    from app.db import ThreadLocalConnection
    with pytest.raises(ValueError):
        ThreadLocalConnection(":memory:")
