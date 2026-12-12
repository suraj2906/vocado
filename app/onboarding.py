"""Create a company from a JSON config (done-for-you onboarding; see onboarding/example-company.json)."""
import json
import re
import secrets

from .db import one, tx
from .phone import normalize_uae

REQUIRED = {"ac_booking": ["slug", "name", "human_phone", "services", "technicians"],
            "lead_qualifier": ["slug", "name", "owner_phone"]}
PRICE_TYPES = {"from", "fixed", "inspection"}
PROVIDERS = {"meta", "twilio_whatsapp"}


def _placeholders(obj, path="") -> list[str]:
    """Find unfilled template values like YOUR_NAME or +91XXXXXXXXXX."""
    out = []
    if isinstance(obj, dict):
        for k, v in obj.items():
            if not k.startswith("_"):
                out += _placeholders(v, f"{path}.{k}" if path else k)
    elif isinstance(obj, list):
        for i, v in enumerate(obj):
            out += _placeholders(v, f"{path}[{i}]")
    elif isinstance(obj, str) and ("YOUR_" in obj or "XXXX" in obj):
        out.append(path)
    return out


def validate(cfg: dict) -> list[str]:
    vertical = cfg.get("vertical", "ac_booking")
    if vertical not in REQUIRED:
        return [f"vertical must be one of {sorted(REQUIRED)}"]
    errs = [f"missing '{k}'" for k in REQUIRED[vertical] if not cfg.get(k)]
    errs += [f"fill in placeholder at {p}" for p in _placeholders(cfg)]
    st = cfg.get("settings", {})
    if st.get("messaging_provider", "meta") not in PROVIDERS:
        errs.append(f"settings.messaging_provider must be one of {sorted(PROVIDERS)}")
    if vertical == "lead_qualifier":
        for k in ("owner_phone", "human_phone", "oncall_phone"):
            v = cfg.get(k)
            if v and not str(v).startswith("+"):
                errs.append(f"{k} must be in international format, e.g. +9198XXXXXXXX")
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
            "INSERT INTO companies(slug,name,api_key,open_hour,close_hour,human_phone,owner_phone,oncall_phone,wa_phone_number_id,avg_job_value_aed,amc_pitch,rules,vertical,settings)"
            " VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
            (cfg["slug"], cfg["name"], key, cfg.get("open_hour", 8), cfg.get("close_hour", 20), normalize_uae(cfg.get("human_phone") or cfg.get("owner_phone", "")),
             normalize_uae(cfg.get("owner_phone", "")) or None, normalize_uae(cfg.get("oncall_phone", "")) or None,
             cfg.get("wa_phone_number_id"), cfg.get("avg_job_value_aed", 250), cfg.get("amc_pitch", ""), json.dumps(cfg.get("rules", {})),
             cfg.get("vertical", "ac_booking"), json.dumps(cfg.get("settings", {}), ensure_ascii=False)))
        cid = cur.lastrowid
        for s in cfg.get("services", []):
            conn.execute("INSERT INTO services(company_id,code,name_en,name_ar,price_aed,price_type,duration_min) VALUES(?,?,?,?,?,?,?)",
                         (cid, s["code"], s["name_en"], s.get("name_ar", ""), float(s["price_aed"]), s.get("price_type", "from"), s.get("duration_min", 60)))
        for t in cfg.get("technicians", []):
            areas = t.get("areas", "")
            conn.execute("INSERT INTO technicians(company_id,name,phone,areas) VALUES(?,?,?,?)",
                         (cid, t["name"], normalize_uae(t["phone"]), ",".join(areas) if isinstance(areas, list) else areas))
    return one(conn, "SELECT * FROM companies WHERE id=?", (cid,))
