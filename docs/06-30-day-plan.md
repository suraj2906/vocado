# 30-day plan (from your research doc, made concrete)

Goal: 2 free pilots running on real after-hours calls, and a report showing booked jobs, by day 30.

| When | Task | Done when |
|---|---|---|
| Week 1 | Talk to 5 AC owners via Devang using the 10 discovery questions (`02-gtm-playbook.md`) | Notes on missed-call volume, who answers nights, current booking tool |
| Week 1 | Ask du Business, e& Business and TDRA: can an AI answer on a forwarded or virtual UAE number, and can a free-zone startup hold numbers for clients? Ask Dubai Economy and Tourism who approves telemarketing for a maintenance firm | Written answers; decision on forwarding vs owned numbers |
| Week 1 | Lawyer review of `04-compliance.md` (inbound, recording, AI disclosure, WhatsApp templates) | Go/no-go on voice |
| Week 1 | Decide who sells on the ground in Dubai, and entity and time commitment | Named owner for sales |
| Week 1 | Ask Devang what he meant by Fastyr (its site shows no voice product) | Clear reference, or drop it |
| Week 1 | Call Avoca's "Talk to our AI" line with test scenarios (no-cool emergency, price question, angry caller); book a demo as a prospect to learn price and contract | Notes on script, emergency logic and pricing |
| Week 1 | Pick the anchor customer: one respected 20-50 technician firm willing to co-build | Named firm and a start date |
| Weeks 2-3 | Set `ANTHROPIC_API_KEY`, run 20 scripted calls per language (EN/AR/HI/UR) through `/api/demo/chat`; fix prompt and price-list gaps | Failure log with fixes |
| Weeks 2-3 | Build the voice bridge (Retell custom-LLM or LiveKit) against `/api/voice/.../turn` | A real phone call books a job |
| Weeks 2-3 | Meta WhatsApp Business setup and templates | Job card reaches a technician's phone |
| Week 4 | Onboard 2 pilots; after-hours and overflow only | Calls forwarded, WhatsApp connected |
| Week 4 | Send the weekly report; review transcripts with each owner | AED booked after hours per pilot |
| Day 30 | Decide using the pilot rule in `03-pricing.md` | Scale, change pitch, or stop |

## Decisions only you can make
- Who is on the ground in Dubai (Devang?) and the legal entity.
- Whether you build alongside your full-time job: the voice bridge and onboarding are the real work, not the agent.
- Whether to self-host voice now or start hosted and optimise margin after pilots.
