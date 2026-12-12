"""Demo tenant so the product runs on first boot. Prices are illustrative placeholders, not market quotes."""
import secrets

from .db import one


def seed_demo(conn, slug="demo-cool-air") -> dict:
    co = one(conn, "SELECT * FROM companies WHERE slug=?", (slug,))
    if co:
        return co
    key = "vk_" + secrets.token_urlsafe(18)
    cur = conn.execute(
        "INSERT INTO companies(slug,name,api_key,open_hour,close_hour,human_phone,owner_phone,oncall_phone,avg_job_value_aed,amc_pitch) VALUES(?,?,?,?,?,?,?,?,?,?)",
        (slug, "Cool Air Technical Services (demo)", key, 8, 20, "+971500000001", "+971500000002", "+971500000003", 280,
         "from AED 1,499 a year for an apartment covers scheduled servicing and priority visits"))
    cid = cur.lastrowid
    svc = [
        ("inspection", "AC inspection and diagnosis", "فحص وتشخيص المكيف", 75, "inspection", 45),
        ("repair", "AC repair", "إصلاح المكيف", 150, "from", 90),
        ("deep_clean", "AC cleaning / servicing", "تنظيف وصيانة المكيف", 120, "fixed", 60),
        ("gas_refill", "AC gas refill", "تعبئة غاز المكيف", 250, "from", 60),
        ("install", "AC installation", "تركيب المكيف", 350, "from", 150),
    ]
    for code, en, ar, price, ptype, dur in svc:
        conn.execute("INSERT INTO services(company_id,code,name_en,name_ar,price_aed,price_type,duration_min) VALUES(?,?,?,?,?,?,?)", (cid, code, en, ar, price, ptype, dur))
    techs = [("Imran Khan", "+971500000011", "Marina,JLT,JBR,Palm Jumeirah,Dubai Hills"),
             ("Sajid Ali", "+971500000012", "Deira,Bur Dubai,Karama,Al Nahda,Mirdif"),
             ("Ravi Kumar", "+971500000013", "")]
    for n, p, a in techs:
        conn.execute("INSERT INTO technicians(company_id,name,phone,areas) VALUES(?,?,?,?)", (cid, n, p, a))
    conn.commit()
    return one(conn, "SELECT * FROM companies WHERE id=?", (cid,))
