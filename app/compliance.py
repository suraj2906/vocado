"""Guard for MARKETING outreach (AMC renewals, tune-up promos) under UAE Cabinet Resolution 56 of 2024.

From the primary text (docs/research/teardown-2026-12-12.md, section 7):
- "Telemarketing" includes marketing calls, SMS and messages via social media apps (WhatsApp) (Art. 1).
- Communication at the consumer's own request is excluded (Art. 1), so inbound booking is out of scope.
- Marketing only 09:00-18:00; no callback after a rejection; at most one call a day and two a week when unanswered;
  never to numbers on the Do Not Call Registry; prior approval and company-registered local numbers (Art. 4).
- Automated systems must ask whether the consumer wants to continue before marketing (Art. 5(6)-(7)).

This module enforces the per-message checks. It does NOT replace the prior-approval and number-registration
steps, which are paperwork, and a lawyer should confirm the interpretation before any campaign runs.
"""
from __future__ import annotations

from datetime import datetime, timedelta

from . import config
from .db import one, tx
from .phone import normalize_uae

MARKETING_START_HOUR = 9
MARKETING_END_HOUR = 18
MAX_PER_DAY = 1
MAX_PER_WEEK = 2
OPT_OUT_WORDS = {"stop", "unsubscribe", "opt out", "optout", "no more messages", "توقف", "إيقاف", "ايقاف", "الغاء الاشتراك", "إلغاء الاشتراك"}


def is_opt_out(text: str) -> bool:
    return (text or "").strip().lower().strip(".!") in OPT_OUT_WORDS


def record_consent(conn, company_id: int, phone: str, purpose: str, granted: bool, source: str) -> None:
    with tx(conn):
        conn.execute("INSERT INTO consents(company_id,phone,purpose,granted,source,created_at) VALUES(?,?,?,?,?,?)",
                     (company_id, normalize_uae(phone), purpose, int(granted), source, config.now().isoformat(timespec="seconds")))


def opt_out(conn, company_id: int, phone: str, source: str = "customer said stop") -> None:
    """A rejection is permanent for marketing: record it for every purpose."""
    record_consent(conn, company_id, phone, "*", False, source)


def has_consent(conn, company_id: int, phone: str, purpose: str) -> bool:
    r = one(conn, "SELECT granted FROM consents WHERE company_id=? AND phone=? AND purpose IN (?, '*') ORDER BY id DESC LIMIT 1",
            (company_id, normalize_uae(phone), purpose))
    return bool(r and r["granted"])


def add_to_dncr(conn, phones: list[str]) -> int:
    """Load numbers from the TDRA Do Not Call Registry export (operator uploads it)."""
    ts = config.now().isoformat(timespec="seconds")
    with tx(conn):
        for p in phones:
            conn.execute("INSERT OR IGNORE INTO dncr(phone,added_at) VALUES(?,?)", (normalize_uae(p), ts))
    return len(phones)


def check_marketing(conn, company_id: int, phone: str, purpose: str, at: datetime | None = None) -> tuple[bool, str]:
    """Return (allowed, reason). Call before EVERY marketing call or WhatsApp marketing template."""
    at = (at or config.now()).astimezone(config.DUBAI)
    p = normalize_uae(phone)
    if one(conn, "SELECT 1 x FROM dncr WHERE phone=?", (p,)):
        return False, "number is on the Do Not Call Registry"
    last = one(conn, "SELECT granted FROM consents WHERE company_id=? AND phone=? AND purpose IN (?, '*') ORDER BY id DESC LIMIT 1",
               (company_id, p, purpose))
    if not last:
        return False, "no recorded consent for this purpose"
    if not last["granted"]:
        return False, "customer opted out or rejected; no further marketing"
    if not (MARKETING_START_HOUR <= at.hour < MARKETING_END_HOUR):
        return False, "outside 09:00-18:00 Dubai time"
    day0 = at.replace(hour=0, minute=0, second=0, microsecond=0)
    n_day = one(conn, "SELECT COUNT(*) c FROM marketing_log WHERE company_id=? AND phone=? AND created_at>=?", (company_id, p, day0.isoformat()))["c"]
    if n_day >= MAX_PER_DAY:
        return False, "already contacted today"
    n_week = one(conn, "SELECT COUNT(*) c FROM marketing_log WHERE company_id=? AND phone=? AND created_at>=?",
                 (company_id, p, (at - timedelta(days=7)).isoformat()))["c"]
    if n_week >= MAX_PER_WEEK:
        return False, "already contacted twice this week"
    return True, "ok"


def log_marketing(conn, company_id: int, phone: str, channel: str, outcome: str, at: datetime | None = None) -> None:
    """outcome: sent | answered | unanswered | rejected. A rejection also opts the number out."""
    at = (at or config.now()).astimezone(config.DUBAI)
    with tx(conn):
        conn.execute("INSERT INTO marketing_log(company_id,phone,channel,outcome,created_at) VALUES(?,?,?,?,?)",
                     (company_id, normalize_uae(phone), channel, outcome, at.isoformat(timespec="seconds")))
    if outcome == "rejected":
        opt_out(conn, company_id, phone, f"rejected {channel} marketing")
