"""Create a company from a JSON config (done-for-you onboarding; see onboarding/example-company.json)."""
import json
import re
import secrets

from .db import one, tx
from .phone import normalize_uae

REQUIRED = ["slug", "name", "human_phone", "services", "technicians"]
PRICE_TYPES = {"from", "fixed", "inspection"}


def validate(cfg: dict) -> list[str]:
    errs = [f"missing '{k}'" for k in REQUIRED if not cfg.get(k)]
    if cfg.get("slug") and not re.fullmatch(r"[a-z0-9-]{3,40}", cfg["slug"]):
        errs.append("slug must be 3-40 chars of a-z, 0-9, -")
    for i, s in enumerate(cfg.get("services", [])):
        for k in ("code", "name_en", "price_aed"):
            if k not in s:
                errs.append(f"services[{i}] missing '{k}'")
        if s.get("price_type", "from") not in PRICE_TYPES:
            errs.append(f"services[{i}] price_type must be one of {sorted(PRICE_TYPES)}")
    for i, t in enumerate(cfg.get("technicians", [])):
        if not t.get("name") or not t.get("phone"):
            errs.append(f"technicians[{i}] needs name and phone")
    rules = cfg.get("rules", {})
    for wd, h in rules.get("hours", {}).items():
        if h is not None and not (isinstance(h, list) and len(h) == 2 and 0 <= h[0] < h[1] <= 24):
            errs.append(f"rules.hours[{wd}] must be [open, close] or null")
    return errs


def create_company(conn, cfg: dict) -> dict:
    errs = validate(cfg)
    if errs:
        raise ValueError("; ".join(errs))
    if one(conn, "SELECT 1 x FROM companies WHERE slug=?", (cfg["slug"],)):
        raise ValueError(f"company '{cfg['slug']}' already exists")
    key = "vk_" + secrets.token_urlsafe(18)
    with tx(conn):
        cur = conn.execute(
            "INSERT INTO companies(slug,name,api_key,open_hour,close_hour,human_phone,owner_phone,oncall_phone,wa_phone_number_id,avg_job_value_aed,amc_pitch,rules)"
            " VALUES(?,?,?,?,?,?,?,?,?,?,?,?)",
            (cfg["slug"], cfg["name"], key, cfg.get("open_hour", 8), cfg.get("close_hour", 20), normalize_uae(cfg["human_phone"]),
             normalize_uae(cfg.get("owner_phone", "")) or None, normalize_uae(cfg.get("oncall_phone", "")) or None,
             cfg.get("wa_phone_number_id"), cfg.get("avg_job_value_aed", 250), cfg.get("amc_pitch", ""), json.dumps(cfg.get("rules", {}))))
        cid = cur.lastrowid
        for s in cfg["services"]:
            conn.execute("INSERT INTO services(company_id,code,name_en,name_ar,price_aed,price_type,duration_min) VALUES(?,?,?,?,?,?,?)",
                         (cid, s["code"], s["name_en"], s.get("name_ar", ""), float(s["price_aed"]), s.get("price_type", "from"), s.get("duration_min", 60)))
        for t in cfg["technicians"]:
            areas = t.get("areas", "")
            conn.execute("INSERT INTO technicians(company_id,name,phone,areas) VALUES(?,?,?,?)",
                         (cid, t["name"], normalize_uae(t["phone"]), ",".join(areas) if isinstance(areas, list) else areas))
    return one(conn, "SELECT * FROM companies WHERE id=?", (cid,))
