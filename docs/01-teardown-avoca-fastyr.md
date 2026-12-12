# Teardown summary: what Vocado copies from Avoca, and what the research changed

Full research with sources: [`research/teardown-2026-12-12.md`](research/teardown-2026-12-12.md) (accessed 12 Dec 2026).
Source tags like [S9] refer to its numbered Sources list. "Inference" = my reading, not a sourced fact.

## The two references

**Avoca is the model. Fastyr is not a comparable company.**

| | Avoca | Fastyr |
|---|---|---|
| What it is | AI call-answering, booking and outbound for home-service trades; English and Spanish [S1][S15][S17] | An "AI-native workspace" where agents handle email, CRM and documents; **no phone, SMS, WhatsApp or booking product** [S31][S32] |
| Customers | Mid-size to large US contractors on ServiceTitan, incl. PE roll-ups; "1,000+" claimed, 800+ reported [S1][S3] | Agencies, consultancies, inspection firms, lending; no named customers [S30] |
| Price | Not public; third-party estimates of $1,000-3,500/month are unsourced [S18][S19][S20] | "$2,000/month" Scale plan with credits that pause at the cap [S29] |
| Traction | $125M+ raised, $1B valuation; "eight figures" ARR (single interview) [S4][S6] | Seed, 1-10 employees [S34] |

**Correction to the earlier research doc:** it described Fastyr as selling outbound voice "AI employees" for sales. Fastyr's own pages show no voice product [S31]. Ask Devang what he meant: possibly the "AI employee" packaging, or an older version of the company (PitchBook still lists "call center software" [S35]). The only transferable Fastyr ideas are per-agent permissions and approvals, and usage credits that pause at a cap [S29][S32].

## Avoca's product, as sourced

- Three product groups: **Book** (AI CSR, scheduler, web chat), **Win Back** (speed-to-lead, outbound campaigns, Google LSA), **Coach** (scores human CSRs) [S1].
- Inbound call: answer in about 2 seconds, recognise the caller, fork emergency vs routine ("Emergency calls get routed to your on-call tech immediately. Everything else gets booked." [S9]), apply owner rules (fees, holidays, on-call schedule, booking windows [S8]), book into ServiceTitan respecting capacity [S10][S13], warm-transfer with full context [S9], then summaries, tags and alerts [S66].
- Outbound: tune-ups, unsold estimates, expiring memberships, as SMS + call sequences from ServiceTitan segments [S10][S11][S69].
- Onboarding is sales-led with forward-deployed engineers who embed with customers; no self-serve, no published trial [S1][S14][S22].
- Go-to-market: built for one anchor customer (Rescue Air) for 3 months, who introduced the first customers; then trade shows, podcasts, ServiceTitan and FieldRoutes marketplaces [S3][S13][S67][S70].
- Weak spots: thin independent reviews, opaque per-minute pricing, complex emergency calls exposing the AI, overflow transfers looping back to busy staff [S18][S20][S21][S26].

## What changed in Vocado because of this research

| Finding | Change made | Where |
|---|---|---|
| Owner-controlled rules: fees, holidays, on-call, booking windows [S8] | Per-weekday hours, closed dates, holiday and weekday visit fees; fees shown on slots, jobs, job cards and confirmations | `tools.company_rules`, `day_hours`, `visit_fee` |
| Emergencies go to the on-call tech [S9] | Emergencies alert and live-transfer to `oncall_phone` (office also alerted) | `tools.handoff_to_human` |
| Overflow transferred back into a busy line loops callers [S26] | Only emergencies transfer live; every other hand-off is a callback ticket with a conversation summary | `handoff_to_human`, voice `transfer_to` |
| Res. 56 requires identity and recording disclosure; automated systems must ask before marketing [S45] | Greeting with AI + recording notice (EN/AR); agent asks permission before the AMC offer | `prompts.greeting`, `/api/voice/{slug}/greeting` |
| WhatsApp marketing counts as telemarketing [S45] | Marketing guard: consent, opt-out ("STOP"/"توقف"), DNCR, 09:00-18:00, 1/day and 2/week caps, rejection = permanent | `app/compliance.py` |
| WhatsApp location pin intake (Facilio UAE case study) [S53] | Location messages parsed and used as the address | `channels/whatsapp.parse_inbound` |
| No field-service system at the ICP; Avoca offers exports and webhooks [S8] | CSV (Excel) export of jobs; formula injection neutralised | `/api/jobs.csv` |
| Forward-deployed, done-for-you onboarding [S22]; Facilio goes live in 3 business days [S53] | Onboard a company from one JSON config | `scripts/onboard.py`, `onboarding/example-company.json` |
| Real Retell and WhatsApp prices [S42][S59] | Cost model with the low/mid/high Retell range and WhatsApp fees | `scripts/unit_economics.py`, `03-pricing.md` |

## What still does not transfer (from the research, section 6)

- ServiceTitan-centred integration: Vocado must be the system of record itself (inference).
- SMS-first outbound with US 10DLC: in the UAE the channel is WhatsApp, and marketing on it falls under Res. 56 [S45].
- US ticket sizes in ROI ("$30,000-40,000" install [S3]): argue ROI per routine job and per AMC instead.
- US pricing levels: no Dubai benchmark found. Pilots must set the price.

## Not built yet that the research ranks as Must

- Voice inbound in Arabic and English with mid-call switching. The endpoint exists; the voice bridge and number do not.
- Excel **import** of past customers and AMCs (export exists).
