"""LLM back-ends behind one tiny interface.

A Brain takes (system, messages, tools) and returns a BrainReply with text and/or tool calls.
Messages use Anthropic's block format so the loop in agent.py is provider-neutral.
"""
from __future__ import annotations

import re
import uuid
from dataclasses import dataclass, field
from datetime import timedelta

from . import config


@dataclass
class ToolCall:
    id: str
    name: str
    input: dict


@dataclass
class BrainReply:
    text: str = ""
    tool_calls: list[ToolCall] = field(default_factory=list)


class AnthropicBrain:
    def __init__(self, api_key: str | None = None, model: str | None = None):
        import anthropic
        self.client = anthropic.Anthropic(api_key=api_key or config.env("ANTHROPIC_API_KEY"))
        self.model = model or config.model()

    def step(self, system, messages, tools) -> BrainReply:
        r = self.client.messages.create(model=self.model, max_tokens=700, system=system, tools=tools, messages=messages)
        text = "".join(b.text for b in r.content if b.type == "text").strip()
        calls = [ToolCall(b.id, b.name, dict(b.input)) for b in r.content if b.type == "tool_use"]
        return BrainReply(text, calls)


# ---------------------------------------------------------------------------------------------
# Offline demo brain: a small slot-filling state machine. English (+ a few Arabic keywords).
# It exists so the product, dashboard and tests run with no API key. It is NOT the production brain.
# ---------------------------------------------------------------------------------------------

AREAS = ["marina", "jvc", "jumeirah village circle", "jlt", "downtown", "business bay", "deira", "bur dubai", "al barsha", "barsha",
         "palm jumeirah", "arabian ranches", "mirdif", "silicon oasis", "sports city", "motor city", "dubai hills", "al quoz", "karama",
         "international city", "discovery gardens", "damac hills", "jbr", "difc", "al nahda", "satwa", "jumeirah"]
SERVICE_HINTS = [
    ("gas_refill", ["gas", "refill", "recharge", "غاز"]),
    ("deep_clean", ["clean", "service", "servicing", "تنظيف", "صيانة"]),
    ("install", ["install", "installation", "new ac", "move", "relocat", "تركيب"]),
    ("repair", ["leak", "noise", "noisy", "not working", "not cooling", "warm", "hot air", "not turning", "broken", "repair", "تسرب", "لا يبرد", "خربان"]),
]


def _user_text(messages) -> list[str]:
    out = []
    for m in messages:
        if m["role"] == "user" and isinstance(m["content"], str):
            out.append(m["content"])
    return out


def _assistant_text(m) -> str:
    c = m["content"]
    if isinstance(c, str):
        return c
    return " ".join(b.get("text", "") for b in c if b.get("type") == "text")


def _last_tool_result(messages, name_hint=None):
    import json
    for m in reversed(messages):
        if m["role"] == "user" and isinstance(m["content"], list):
            for b in m["content"]:
                if b.get("type") == "tool_result":
                    try:
                        return json.loads(b["content"])
                    except Exception:
                        return {}
    return {}


class RuleBrain:
    def step(self, system, messages, tools) -> BrainReply:
        texts = _user_text(messages)
        blob = " | ".join(texts)
        low = blob.lower()
        last = messages[-1]

        # Right after a tool result: narrate it.
        if last["role"] == "user" and isinstance(last["content"], list):
            res = _last_tool_result(messages)
            if "slots" in res:
                sl = res["slots"][:3]
                if not sl:
                    return BrainReply("I'm sorry, I can't see an open slot. A colleague will call you back during working hours.",
                                      [ToolCall(uuid.uuid4().hex, "handoff_to_human", {"reason": "no slots available", "urgency": "normal"})])
                opts = "; ".join(f"{i+1}) {s['label']}" for i, s in enumerate(sl))
                return BrainReply(f"I have these visit windows: {opts}. Which one suits you?")
            if res.get("status") in ("booked", "already_booked"):
                return BrainReply(f"Done. Job #{res['job_id']} is booked for {res['slot_start'][:10]} at {res['slot_start'][11:16]} with {res.get('technician','our technician')}. "
                                  f"Starting price AED {res.get('price_aed', 0):.0f}; the technician confirms the final price. You'll get a WhatsApp confirmation. "
                                  "Would you like our annual maintenance contract details too?")
            if res.get("status") == "handed_off":
                return BrainReply("I've passed this to a colleague who will call you back shortly.")
            if res.get("error"):
                return BrainReply("Let me check the available times again.", [ToolCall(uuid.uuid4().hex, "get_available_slots", {})])
            return BrainReply("Noted. Anything else I can help with?")

        if any(w in low for w in ("human", "person", "manager", "complain", "refund", "موظف")):
            return BrainReply("Of course, I'll pass you to a colleague.", [ToolCall(uuid.uuid4().hex, "handoff_to_human", {"reason": "customer asked for a person or complained", "urgency": "normal"})])

        name = None
        m = re.search(r"(?:my name is|i am|i'm|this is|name:)\s+([A-Za-z]+(?: [A-Za-z]+)?)", blob, re.I)
        if m:
            name = m.group(1).strip().title()
        area = next((a for a in AREAS if a in low), None)
        addr = None
        m = re.search(r"(?:building|bldg|villa|apartment|apt|flat|tower)\s*[\w\- ]{1,30}", blob, re.I)
        if m:
            addr = m.group(0).strip()
        service = next((code for code, kws in SERVICE_HINTS if any(k in low for k in kws)), None)
        if "ac" in low and not service:
            service = "inspection"

        if "yes" in low.split()[-1:] and "amc" in low:
            pass

        # Slot choice after offered options
        asked_slots = any(m["role"] == "assistant" and "visit windows" in _assistant_text(m) for m in messages)
        if asked_slots and name and area and addr and service:
            choice = re.search(r"\b([123])\b", texts[-1]) or re.search(r"\b(first|second|third)\b", texts[-1], re.I)
            if choice:
                idx = {"first": 1, "second": 2, "third": 3}.get(choice.group(1).lower(), None) or int(choice.group(1))
                slots = None
                import json
                for mm in messages:
                    if mm["role"] == "user" and isinstance(mm["content"], list):
                        for b in mm["content"]:
                            if b.get("type") == "tool_result":
                                try:
                                    j = json.loads(b["content"])
                                    if "slots" in j:
                                        slots = j["slots"]
                                except Exception:
                                    pass
                if slots and idx <= len(slots):
                    phone = (re.search(r"(\+?\d[\d ]{8,13}\d)", blob) or [None, ""])[1]
                    return BrainReply("Booking that now.", [ToolCall(uuid.uuid4().hex, "book_job", {
                        "customer_name": name, "customer_phone": phone or "", "area": area.title(), "address": addr,
                        "service_code": service, "issue": texts[0][:120], "slot_start": slots[idx - 1]["slot_start"]})])

        if not service:
            return BrainReply("Hello, you've reached the booking desk. What's wrong with your AC?")
        if not name:
            return BrainReply("I can help with that. May I have your name?")
        if not area:
            return BrainReply(f"Thanks {name}. Which area are you in?")
        if not addr:
            return BrainReply("Please share your building and apartment or villa number.")
        return BrainReply("One moment while I check the schedule.", [ToolCall(uuid.uuid4().hex, "get_available_slots", {"area": area.title()})])


def default_brain():
    if config.env("ANTHROPIC_API_KEY"):
        return AnthropicBrain()
    return RuleBrain()
