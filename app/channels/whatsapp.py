"""WhatsApp Business Cloud API (Meta) adapter: verify, parse inbound, send outbound."""
import hashlib
import hmac
import logging

import httpx

from .. import config
from ..db import tx

log = logging.getLogger("vocado.whatsapp")
GRAPH = "https://graph.facebook.com/v21.0"


def verify_signature(raw_body: bytes, header: str | None) -> bool:
    secret = config.env("WHATSAPP_APP_SECRET")
    if not secret:
        return True  # dev mode; set WHATSAPP_APP_SECRET in production
    if not header or not header.startswith("sha256="):
        return False
    mac = hmac.new(secret.encode(), raw_body, hashlib.sha256).hexdigest()
    return hmac.compare_digest(mac, header[7:])


def parse_inbound(payload: dict) -> list[dict]:
    """Yield {phone_number_id, from, text, wa_id} for each text message in a webhook payload."""
    out = []
    for entry in payload.get("entry", []):
        for ch in entry.get("changes", []):
            v = ch.get("value", {})
            pnid = v.get("metadata", {}).get("phone_number_id")
            for m in v.get("messages", []):
                if m.get("type") == "text":
                    out.append({"phone_number_id": pnid, "from": "+" + m["from"].lstrip("+"), "text": m["text"]["body"], "wa_id": m.get("id")})
                elif m.get("type") == "location":
                    loc = m.get("location", {})
                    desc = ", ".join(x for x in (loc.get("name"), loc.get("address")) if x)
                    out.append({"phone_number_id": pnid, "from": "+" + m["from"].lstrip("+"), "wa_id": m.get("id"),
                                "text": f"[Shared location pin: {desc or 'no name'} ({loc.get('latitude')}, {loc.get('longitude')})]"})
                elif m.get("type") in ("audio", "voice"):
                    out.append({"phone_number_id": pnid, "from": "+" + m["from"].lstrip("+"), "text": "[voice note received]", "wa_id": m.get("id")})
    return out


def send_pending(conn, company_id: int | None = None, phone_number_id: str | None = None, limit: int = 50) -> int:
    """Flush the outbox through the Graph API. Without WHATSAPP_TOKEN, rows stay queued (visible in the dashboard).

    NOTE: free-form text only delivers inside the 24h customer-service window. Business-initiated messages
    (technician job cards, confirmations after a phone call, renewal reminders) must use pre-approved
    WhatsApp templates in production; see docs/05-runbook.md.
    """
    token = config.env("WHATSAPP_TOKEN")
    if not token:
        return 0
    q = "SELECT o.*, c.wa_phone_number_id pnid FROM outbox o JOIN companies c ON c.id=o.company_id WHERE o.sent=0"
    args: list = []
    if company_id:
        q += " AND o.company_id=?"
        args.append(company_id)
    rows_ = conn.execute(q + " ORDER BY o.id LIMIT ?", (*args, limit)).fetchall()
    sent = 0
    for r in rows_:
        pnid = r["pnid"] or phone_number_id
        if not pnid:
            continue
        try:
            resp = httpx.post(f"{GRAPH}/{pnid}/messages", headers={"Authorization": f"Bearer {token}"}, timeout=10,
                              json={"messaging_product": "whatsapp", "to": r["to_phone"].lstrip("+"), "type": "text", "text": {"body": r["body"]}})
            resp.raise_for_status()
            with tx(conn):
                conn.execute("UPDATE outbox SET sent=1 WHERE id=?", (r["id"],))
            sent += 1
        except Exception:
            log.exception("whatsapp send failed for outbox %s", r["id"])
    return sent
