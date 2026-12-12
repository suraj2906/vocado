# Vocado

AI booking desk for AC and maintenance companies in Dubai. It answers customer calls and WhatsApp in place of a
call-center agent, books the visit, dispatches the technician on WhatsApp, offers the annual maintenance contract,
and reports the jobs it booked after hours.

A second mode, `lead_qualifier`, answers a real estate agent's calls, collects what the caller needs and sends it to
the agent's WhatsApp (test setup for a Mumbai agent: `docs/08-mumbai-test.md`). Phone calls run on Twilio.

Modelled on Avoca (US, YC W23). Built from the research doc "Dubai AI agent startups: market research and plans"
(Idea 1) and the sourced teardown in `docs/research/teardown-2026-12-12.md`, which found that Fastyr is not a voice
or trades product.

## What is in the repo

| Path | What |
|---|---|
| `app/` | FastAPI backend: agent loop, tools, WhatsApp + voice endpoints, dashboard API, reports |
| `web/dashboard.html` | Owner dashboard: job board, hand-offs, transcripts, weekly report, demo chat |
| `site/index.html` | Landing page (EN + AR blurb) |
| `tests/` | 75 tests: booking and owner rules, emergencies, hand-offs, marketing compliance, Twilio calls, lead qualifier, delivery, webhooks, auth, onboarding |
| `app/channels/twilio.py`, `app/leads.py`, `app/delivery.py` | Twilio voice bridge and WhatsApp sending; lead-qualifier mode; outbox delivery per provider |
| `app/compliance.py` | Marketing guard for UAE Resolution 56 (consent, opt-out, DNCR, hours, caps) |
| `scripts/onboard.py`, `onboarding/` | Onboard a company from one JSON config |
| `docs/research/` | Sourced research the docs cite |
| `scripts/unit_economics.py` | Pricing and margin model |
| `docs/01-teardown-avoca-fastyr.md` | What Vocado copies from Avoca, and what the research changed in the code |
| `docs/02-gtm-playbook.md` | ICP, outreach scripts (EN/AR), discovery questions, objections, pilot mechanics |
| `docs/03-pricing.md` | Tiers, margins, pilot-to-paid rule |
| `docs/04-compliance.md` | UAE rules checklist |
| `docs/05-runbook.md` | Run, onboard, connect WhatsApp and voice, deploy, known gaps |
| `docs/06-30-day-plan.md` | Concrete 30-day plan |
| `docs/07-voice-stack.md` | Voice stack decision (Twilio now, upgrade path for Gulf Arabic) |
| `docs/08-mumbai-test.md` | Step-by-step: real estate test line in Mumbai |

## Quick start

```bash
python3 -m venv .venv && . .venv/bin/activate && pip install -r requirements.txt
python -m pytest
uvicorn app.main:app_factory --factory --port 8000   # prints the demo API key; open http://localhost:8000
```

## Status (read this)

Working and tested: booking engine with owner rules and fees, agent loop, emergency transfer to on-call, callback
hand-offs, call disclosure, marketing compliance guard, WhatsApp webhook/outbox and location pins, dashboard with
CSV export, reports, JSON onboarding.
Twilio voice bridge (Gather speech + Polly voice) and Twilio WhatsApp alerts are built and unit-tested, but not yet
run against live Twilio. Not built: a streaming voice bridge for Arabic quality, a campaign sender, an onboarding UI.
Not available on Twilio, per its own support article: local India numbers (UAE numbers unclear; confirm with Twilio). The Claude-backed brain is written but untested against the live API here (no key);
the tests use scripted and offline brains. See `docs/05-runbook.md` section 6.
