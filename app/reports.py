"""The weekly 'calls you would have missed' report. This is the sales artifact: it proves ROI to the owner."""
from datetime import timedelta

from . import config
from .db import one, rows


def weekly(conn, company_id: int, days: int = 7) -> dict:
    since = (config.now() - timedelta(days=days)).isoformat(timespec="seconds")
    co = one(conn, "SELECT * FROM companies WHERE id=?", (company_id,))
    conv = rows(conn, "SELECT * FROM conversations WHERE company_id=? AND started_at>=?", (company_id, since))
    jobs = rows(conn, "SELECT * FROM jobs WHERE company_id=? AND created_at>=? AND status!='cancelled'", (company_id, since))
    conv_by_id = {c["id"]: c for c in conv}
    after = [c for c in conv if c["after_hours"]]
    after_jobs = [j for j in jobs if j["conversation_id"] in conv_by_id and conv_by_id[j["conversation_id"]]["after_hours"]]
    amc = one(conn, "SELECT COUNT(*) c FROM amc_leads WHERE company_id=? AND created_at>=?", (company_id, since))["c"]
    ho = rows(conn, "SELECT * FROM handoffs WHERE company_id=? AND created_at>=?", (company_id, since))
    booked_value = sum(j["quote_aed"] or 0 for j in jobs)
    return {
        "company": co["name"], "period_days": days,
        "conversations": len(conv), "calls": sum(1 for c in conv if c["channel"] == "voice"),
        "whatsapp_chats": sum(1 for c in conv if c["channel"] == "whatsapp"),
        "after_hours_conversations": len(after),
        "jobs_booked": len(jobs), "jobs_booked_after_hours": len(after_jobs),
        "booked_value_aed": round(booked_value),
        "after_hours_value_aed": round(sum(j["quote_aed"] or 0 for j in after_jobs)),
        "amc_leads": amc, "handoffs": len(ho), "emergency_handoffs": sum(1 for h in ho if h["urgency"] == "emergency"),
        "booking_rate": round(len(jobs) / len(conv), 2) if conv else 0,
    }


def as_text(r: dict) -> str:
    return (f"{r['company']} - last {r['period_days']} days\n"
            f"Handled {r['conversations']} conversations ({r['calls']} calls, {r['whatsapp_chats']} WhatsApp).\n"
            f"{r['after_hours_conversations']} came after hours, when nobody was answering.\n"
            f"Booked {r['jobs_booked']} jobs (AED {r['booked_value_aed']:,} at starting prices); "
            f"{r['jobs_booked_after_hours']} of them after hours (AED {r['after_hours_value_aed']:,}) that you would likely have missed.\n"
            f"{r['amc_leads']} annual-contract leads. {r['handoffs']} hand-offs to your team ({r['emergency_handoffs']} emergencies).")
