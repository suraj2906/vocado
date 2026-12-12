# Vocado

AI booking desk for AC and maintenance companies in Dubai. It answers customer calls and WhatsApp in place of a
call-center agent, books the visit, dispatches the technician on WhatsApp, offers the annual maintenance contract,
and reports the jobs it booked after hours.

Modelled on Avoca (US, YC W23) with Fastyr as the packaging reference. Built from the research doc
"Dubai AI agent startups: market research and plans" (Idea 1).

## What is in the repo

| Path | What |
|---|---|
| `app/` | FastAPI backend: agent loop, tools, WhatsApp + voice endpoints, dashboard API, reports |
| `web/dashboard.html` | Owner dashboard: job board, hand-offs, transcripts, weekly report, demo chat |
| `site/index.html` | Landing page (EN + AR blurb) |
| `tests/` | 32 tests: booking rules, emergencies, agent loop, webhooks, auth, tenant isolation |
| `scripts/unit_economics.py` | Pricing and margin model |
| `docs/01-teardown-avoca-fastyr.md` | Reverse-engineering of Avoca and Fastyr, what to copy, what not |
| `docs/02-gtm-playbook.md` | ICP, outreach scripts (EN/AR), discovery questions, objections, pilot mechanics |
| `docs/03-pricing.md` | Tiers, margins, pilot-to-paid rule |
| `docs/04-compliance.md` | UAE rules checklist |
| `docs/05-runbook.md` | Run, onboard, connect WhatsApp and voice, deploy, known gaps |
| `docs/06-30-day-plan.md` | Concrete 30-day plan |

## Quick start

```bash
python3 -m venv .venv && . .venv/bin/activate && pip install -r requirements.txt
python -m pytest
uvicorn app.main:app_factory --factory --port 8000   # prints the demo API key; open http://localhost:8000
```

## Status (read this)

Working and tested: booking engine, agent loop, emergency hand-off, WhatsApp webhook/outbox, dashboard, reports.
Not built: the **telephony/voice bridge** (endpoint is ready, provider wiring is not), UAE phone number sourcing,
a company-onboarding UI. The Claude-backed brain is written but untested against the live API here (no key);
the tests use scripted and offline brains. See `docs/05-runbook.md` section 6.
