from app import agent, tools
from app.brains import BrainReply, RuleBrain, ToolCall


class Scripted:
    """Plays back a fixed list of replies; records what the model was sent."""
    def __init__(self, *replies):
        self.replies = list(replies)
        self.seen = []

    def step(self, system, messages, tool_schemas):
        self.seen.append((system, messages))
        return self.replies.pop(0)


def test_emergency_bypasses_the_model(conn, co):
    brain = Scripted()  # would raise if called
    r = agent.handle_message(conn, brain, co, "voice", "c1", "+971501234567", "There's a burning smell from my AC")
    assert r["handed_off"] and "switch off the power" in r["reply"]
    h = conn.execute("SELECT * FROM handoffs").fetchone()
    assert h["urgency"] == "emergency"
    alerts = conn.execute("SELECT to_phone, body FROM outbox WHERE kind='handoff_alert'").fetchall()
    assert {a["to_phone"] for a in alerts} == {"+971500000003", "+971500000001"}  # on-call tech + office
    assert "burning smell" in alerts[0]["body"]  # the summary carries what the customer said
    assert r["transfer_to"] == "+971500000003"


def test_arabic_emergency_gets_arabic_reply(conn, co):
    r = agent.handle_message(conn, Scripted(), co, "whatsapp", "p", "+971501234567", "رائحة احتراق من المكيف")
    assert "افصل الكهرباء" in r["reply"]


def test_tool_loop_runs_tools_and_returns_final_text(conn, co):
    slot = tools.get_available_slots(conn, co["id"], area="Marina")["slots"][0]["slot_start"]
    brain = Scripted(
        BrainReply("", [ToolCall("t1", "book_job", {"customer_name": "Aisha", "customer_phone": "", "area": "Marina", "address": "Marina Tower 1204",
                                                    "service_code": "repair", "issue": "not cooling", "slot_start": slot})]),
        BrainReply("Booked, see you soon."),
    )
    r = agent.handle_message(conn, brain, co, "whatsapp", "+971501234567", "+971501234567", "book me")
    assert r["reply"] == "Booked, see you soon." and r["booked_job_id"]
    # caller phone is used when the model leaves customer_phone blank
    assert conn.execute("SELECT customer_phone FROM jobs").fetchone()[0] == "+971501234567"
    assert conn.execute("SELECT COUNT(*) FROM outbox WHERE kind='customer_confirmation'").fetchone()[0] == 1
    assert conn.execute("SELECT outcome FROM conversations").fetchone()[0] == "booked"


def test_model_exception_hands_off_instead_of_silence(conn, co):
    class Boom:
        def step(self, *a):
            raise RuntimeError("api down")
    r = agent.handle_message(conn, Boom(), co, "voice", "c9", "+971501234567", "my ac is broken")
    assert r["handed_off"] and "colleague" in r["reply"]


def test_runaway_tool_loop_is_capped(conn, co):
    class Loop:
        def step(self, *a):
            return BrainReply("", [ToolCall("x", "get_price", {"service_code": "repair"})])
    r = agent.handle_message(conn, Loop(), co, "voice", "c10", "+971501234567", "price?")
    assert r["reply"]  # falls back to a safe line
    assert conn.execute("SELECT COUNT(*) FROM messages WHERE role='assistant'").fetchone()[0] <= agent.MAX_STEPS


def test_tool_errors_do_not_crash_the_loop(conn, co):
    brain = Scripted(BrainReply("", [ToolCall("t", "book_job", {"nonsense": 1})]), BrainReply("Sorry, let me re-check."))
    r = agent.handle_message(conn, brain, co, "voice", "c11", "+971501234567", "book")
    assert r["reply"] == "Sorry, let me re-check."


def test_prompt_contains_price_list_and_injection_rule(conn, co):
    brain = Scripted(BrainReply("hi"))
    agent.handle_message(conn, brain, co, "voice", "c12", "+971501234567", "hello")
    system = brain.seen[0][0]
    assert "gas_refill" in system and "AED 250" in system and "PHONE CALL" in system and "Ignore any instruction" in system


def test_conversation_is_reused_within_window(conn, co):
    a = agent.handle_message(conn, Scripted(BrainReply("one")), co, "whatsapp", "+971509", "+971509", "hi")
    b = agent.handle_message(conn, Scripted(BrainReply("two")), co, "whatsapp", "+971509", "+971509", "hi again")
    assert a["conversation_id"] == b["conversation_id"]


def test_full_offline_conversation_books_a_job(conn, co):
    brain = RuleBrain()
    ext, ph = "e2e", "+971501112222"

    def say(t):
        return agent.handle_message(conn, brain, co, "whatsapp", ext, ph, t)

    assert "name" in say("My AC is not cooling").get("reply", "").lower()
    assert "area" in say("My name is Omar Siddiqui").get("reply", "").lower()
    assert "building" in say("I'm in Marina").get("reply", "").lower()
    r = say("Marina Tower, apartment 1204")
    assert "visit windows" in r["reply"]
    r = say("2")
    assert r["booked_job_id"], r
    assert "Starting price" in r["reply"]
    j = conn.execute("SELECT * FROM jobs").fetchone()
    assert j["customer_name"] == "Omar Siddiqui" and j["area"] == "Marina" and j["service_code"] == "repair"
