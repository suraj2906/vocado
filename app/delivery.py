"""Flush the outbox through each company's messaging provider ('meta' WhatsApp Cloud API or 'twilio_whatsapp')."""
import json
import logging

from . import config
from .db import tx

log = logging.getLogger("vocado.delivery")
MAX_ATTEMPTS = 3


def send_pending(conn, company_id: int | None = None, limit: int = 50) -> int:
    q = ("SELECT o.*, c.settings, c.wa_phone_number_id pnid FROM outbox o JOIN companies c ON c.id=o.company_id "
         "WHERE o.sent=0 AND o.attempts<?")
    args: list = [MAX_ATTEMPTS]
    if company_id:
        q += " AND o.company_id=?"
        args.append(company_id)
    sent = 0
    for r in conn.execute(q + " ORDER BY o.id LIMIT ?", (*args, limit)).fetchall():
        st = json.loads(r["settings"] or "{}")
        provider = st.get("messaging_provider", "meta")
        try:
            if provider == "twilio_whatsapp":
                if not config.env("TWILIO_ACCOUNT_SID"):
                    continue  # not configured: leave queued, visible in the dashboard
                from .channels import twilio
                content_sid = st.get("twilio_content_sid") if r["kind"] in ("lead_alert", "missed_call", "handoff_alert") else None
                twilio.send_message(r["to_phone"], r["body"], "whatsapp", content_sid)
            else:
                if not config.env("WHATSAPP_TOKEN") or not r["pnid"]:
                    continue
                from .channels import whatsapp
                whatsapp.send_meta(r["pnid"], r["to_phone"], r["body"])
            with tx(conn):
                conn.execute("UPDATE outbox SET sent=1, attempts=attempts+1, error=NULL WHERE id=?", (r["id"],))
            sent += 1
        except Exception as e:  # keep going; record why
            log.exception("send failed for outbox %s", r["id"])
            with tx(conn):
                conn.execute("UPDATE outbox SET attempts=attempts+1, error=? WHERE id=?", (str(e)[:300], r["id"]))
    return sent
