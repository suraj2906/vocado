from app import tools
from app.phone import normalize_uae


def first_slot(conn, co, area="Marina"):
    return tools.get_available_slots(conn, co["id"], area=area)["slots"][0]["slot_start"]


def book(conn, co, slot, phone="0501234567", area="Marina", **kw):
    return tools.book_job(conn, co["id"], customer_name=kw.get("name", "Aisha"), customer_phone=phone, area=area,
                          address="Marina Tower, apt 1204", service_code="repair", issue="AC not cooling", slot_start=slot)


def test_phone_normalization():
    assert normalize_uae("050 123 4567") == "+971501234567"
    assert normalize_uae("00971501234567") == "+971501234567"
    assert normalize_uae("+971 50 123 4567") == "+971501234567"
    assert normalize_uae("501234567") == "+971501234567"


def test_slots_are_future_and_limited(conn, co):
    s = tools.get_available_slots(conn, co["id"])["slots"]
    assert 0 < len(s) <= tools.MAX_SLOTS
    assert s == sorted(s, key=lambda x: x["slot_start"])


def test_booking_assigns_area_technician_and_queues_job_card(conn, co):
    slot = first_slot(conn, co)
    r = book(conn, co, slot)
    assert r["status"] == "booked" and r["technician"] == "Imran"  # Marina belongs to Imran (or Ravi, who covers any)
    cards = [o for o in conn.execute("SELECT * FROM outbox WHERE kind='technician_job_card'").fetchall()]
    assert len(cards) == 1 and "AC not cooling" in cards[0]["body"]


def test_no_double_booking_beyond_capacity(conn, co):
    slot = first_slot(conn, co)
    # Marina is covered by Imran (areas) and Ravi (any) = 2 techs. Third booking in the same slot must fail.
    assert book(conn, co, slot, phone="0501111111")["status"] == "booked"
    assert book(conn, co, slot, phone="0502222222")["status"] == "booked"
    third = book(conn, co, slot, phone="0503333333")
    assert "no longer available" in third["error"]


def test_same_customer_same_slot_is_idempotent(conn, co):
    slot = first_slot(conn, co)
    a = book(conn, co, slot)
    b = book(conn, co, slot)
    assert b["status"] == "already_booked" and b["job_id"] == a["job_id"]


def test_booking_validates_inputs(conn, co):
    slot = first_slot(conn, co)
    assert "error" in tools.book_job(conn, co["id"], "", "0501234567", "Marina", "x", "repair", "i", slot)
    assert "error" in tools.book_job(conn, co["id"], "A", "12", "Marina", "x", "repair", "i", slot)
    assert "error" in tools.book_job(conn, co["id"], "A", "0501234567", "Marina", "x", "nope", "i", slot)
    assert "error" in tools.book_job(conn, co["id"], "A", "0501234567", "Marina", "x", "repair", "i", "not-a-date")
    assert "error" in tools.book_job(conn, co["id"], "A", "0501234567", "Marina", "x", "repair", "i", "2020-01-01T10:00+04:00")


def test_price_quote_never_invented(conn, co):
    assert tools.get_price(conn, co["id"], "repair")["price_type"] == "from"
    assert "valid_codes" in tools.get_price(conn, co["id"], "rocket")


def test_cancel_requires_matching_phone(conn, co):
    r = book(conn, co, first_slot(conn, co))
    assert "error" in tools.cancel_job(conn, co["id"], r["job_id"], "0509999999")
    assert tools.cancel_job(conn, co["id"], r["job_id"], "0501234567")["status"] == "cancelled"


def test_cancel_frees_the_slot(conn, co):
    slot = first_slot(conn, co)
    a = book(conn, co, slot, phone="0501111111")
    book(conn, co, slot, phone="0502222222")
    tools.cancel_job(conn, co["id"], a["job_id"], "0501111111")
    assert book(conn, co, slot, phone="0503333333")["status"] == "booked"


def test_tenant_isolation(conn, co):
    conn.execute("INSERT INTO companies(slug,name,api_key) VALUES('other','Other Co','k2')")
    conn.commit()
    other = conn.execute("SELECT id FROM companies WHERE slug='other'").fetchone()["id"]
    assert tools.get_available_slots(conn, other)["slots"] == []  # no technicians => nothing offered
    assert "error" in tools.get_price(conn, other, "repair")


def test_emergency_detection_multilingual():
    for t in ["I smell gas near the AC", "there is smoke from the unit", "فيه رائحة احتراق من المكيف", "sparks coming out", "water flooding the room"]:
        assert tools.is_emergency(t), t
    assert not tools.is_emergency("my AC is not cooling")
