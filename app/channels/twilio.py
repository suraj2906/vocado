"""Twilio: voice webhooks (TwiML <Gather input="speech">) and WhatsApp/SMS sending.

Voice design: Twilio does speech-to-text (Gather) and text-to-speech (Say); Vocado's agent decides what to say.
This is the simplest bridge that works on a plain Twilio number. Each turn adds roughly a second over a
streaming stack; ConversationRelay or SIP into LiveKit/ElevenLabs is the upgrade path (docs/07-voice-stack.md).
NOT yet exercised against live Twilio from this repo's environment.
"""
from __future__ import annotations

import base64
import hashlib
import hmac
import logging
from xml.sax.saxutils import escape, quoteattr

import httpx

from .. import config

log = logging.getLogger("vocado.twilio")
API = "https://api.twilio.com/2010-04-01"


# ---- request validation ---------------------------------------------------------------------------

def expected_signature(auth_token: str, url: str, params: dict[str, str]) -> str:
    """Twilio's X-Twilio-Signature: base64(HMAC-SHA1(auth_token, url + each POST key+value sorted by key))."""
    payload = url + "".join(k + params[k] for k in sorted(params))
    return base64.b64encode(hmac.new(auth_token.encode(), payload.encode(), hashlib.sha1).digest()).decode()


def verify(url: str, params: dict[str, str], signature: str | None) -> bool:
    token = config.env("TWILIO_AUTH_TOKEN")
    if not token:
        return True  # dev mode: set TWILIO_AUTH_TOKEN in production
    return hmac.compare_digest(expected_signature(token, url, params), signature or "")


def public_url(request) -> str:
    """The URL Twilio called. Behind a proxy or tunnel set PUBLIC_BASE_URL (e.g. https://abc.ngrok.app)."""
    base = config.env("PUBLIC_BASE_URL").rstrip("/")
    if not base:
        return str(request.url)
    q = request.url.query
    return base + request.url.path + (("?" + q) if q else "")


# ---- TwiML ----------------------------------------------------------------------------------------

def _say(text: str, voice: str) -> str:
    return f"<Say voice={quoteattr(voice)}>{escape(text)}</Say>" if text else ""


def gather(text: str, action: str, voice: str, language: str, speech_model: str | None = None) -> str:
    """Speak, then listen. The caller can interrupt the speech. Silence still posts to `action`."""
    model = f" speechModel={quoteattr(speech_model)}" if speech_model else ""
    return ("<?xml version=\"1.0\" encoding=\"UTF-8\"?><Response>"
            f"<Gather input=\"speech\" action={quoteattr(action)} method=\"POST\" speechTimeout=\"auto\" "
            f"language={quoteattr(language)} actionOnEmptyResult=\"true\"{model}>{_say(text, voice)}</Gather></Response>")


def say_and_hangup(text: str, voice: str) -> str:
    return f"<?xml version=\"1.0\" encoding=\"UTF-8\"?><Response>{_say(text, voice)}<Hangup/></Response>"


def say_and_dial(text: str, voice: str, number: str) -> str:
    return f"<?xml version=\"1.0\" encoding=\"UTF-8\"?><Response>{_say(text, voice)}<Dial>{escape(number)}</Dial></Response>"


# ---- messaging ------------------------------------------------------------------------------------

def send_message(to_phone: str, body: str, channel: str = "whatsapp", content_sid: str | None = None) -> str:
    """Send via Twilio's Messages API. Returns the message SID. Raises on failure.

    WhatsApp sandbox: the recipient must first send 'join <code>' to the sandbox number, and free-form messages
    only deliver within 24 hours of their last message. Outside that window use an approved template
    (content_sid, with the text passed as variable 1).
    """
    sid, token = config.env("TWILIO_ACCOUNT_SID"), config.env("TWILIO_AUTH_TOKEN")
    if not (sid and token):
        raise RuntimeError("TWILIO_ACCOUNT_SID and TWILIO_AUTH_TOKEN are required to send")
    if channel == "whatsapp":
        frm = config.env("TWILIO_WHATSAPP_FROM")
        if not frm:
            raise RuntimeError("TWILIO_WHATSAPP_FROM is required, e.g. whatsapp:+14155238886 for the sandbox")
        to = "whatsapp:" + to_phone
    else:
        frm = config.env("TWILIO_SMS_FROM")
        to = to_phone
    data = {"From": frm, "To": to}
    if content_sid:
        import json
        data.update(ContentSid=content_sid, ContentVariables=json.dumps({"1": body[:1000]}))
    else:
        data["Body"] = body[:1600]
    r = httpx.post(f"{API}/Accounts/{sid}/Messages.json", data=data, auth=(sid, token), timeout=10)
    r.raise_for_status()
    return r.json().get("sid", "")
