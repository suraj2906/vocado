"""WhatsApp Business Cloud API (Meta) adapter: verify, parse inbound, send outbound."""
import hashlib
import hmac
import logging

import httpx

from .. import config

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


def send_meta(phone_number_id: str, to_phone: str, body: str) -> None:
    """Send one text through the WhatsApp Cloud API. Raises on failure.

    NOTE: free-form text only delivers inside the 24h customer-service window. Business-initiated messages
    (technician job cards, confirmations after a phone call, renewal reminders) must use pre-approved
    WhatsApp templates in production; see docs/05-runbook.md.
    """
    resp = httpx.post(f"{GRAPH}/{phone_number_id}/messages", headers={"Authorization": f"Bearer {config.env('WHATSAPP_TOKEN')}"}, timeout=10,
                      json={"messaging_product": "whatsapp", "to": to_phone.lstrip("+"), "type": "text", "text": {"body": body}})
    resp.raise_for_status()
