# Teardown: Avoca and Fastyr, and what Vocado copies

**Evidence rule.** "Sourced" = from your research doc (links there). "Inference" = my reading of how these
products must work; verify before relying on it. I could not load fastyr.ai or avoca.ai from this environment,
so nothing below comes from their own sites.

## 1. Avoca (the model Vocado copies)

| | |
|---|---|
| Sourced | YC W23. Replaces the customer-service rep / answering service. Buyers: HVAC, plumbing, electrical contractors. About $1B valuation and eight-figure revenue in about two years (Jun 2026). |
| Sourced | Newer clone: Acrely (YC S25), same job, built around ServiceTitan customers. Bravi (YC F25) does sales admin for installers. |
| Inference | The product is a *vertical* inbound agent, not a platform: it knows the trade's call types (no cooling, leak, maintenance plan), the booking rules and the price book. |
| Inference | Its moat is the **system-of-record integration** (in the US: ServiceTitan and similar). Booking into the customer's own scheduler means switching cost and proof of value. |
| Inference | Pricing is against headcount (a CSR) plus per-call or per-minute usage, and the sales proof is "calls you missed that we booked". |

### The five moves worth copying

1. **One job, one trade.** "Answer every call and book the visit" for AC/maintenance firms. Nothing else in v1.
2. **Be the system of record.** Dubai SMBs run on WhatsApp and Excel, so there is no ServiceTitan to plug into. Vocado ships its own light job board. That is the wedge *and* the lock-in.
3. **Price against a hire.** A Dubai CSR costs about AED 3,322 a month before visa, housing and night cover (Indeed, in the doc). Vocado's full desk is AED 2,900 and works 24/7. See `03-pricing.md`.
4. **Prove it with the missed-call report.** `app/reports.py` produces "AED booked after hours that you would have missed". This is the sales artifact, not a nice-to-have.
5. **Land small, expand.** Free pilot on after-hours and overflow only (day staff untouched), then full desk, then the annual maintenance contract (AMC) upsell and renewal reminders.

## 2. Fastyr (the reference Devang pointed to)

| | |
|---|---|
| Sourced | "AI employees" for sales and customer-success roles; outbound by voice, email, SMS. Buyers: mortgage brokers, agencies, consultancies, inspection firms. Pricing not public. |
| Sourced | Reported ARR $1M to $10M in three months (Nov 2026), Berkeley SkyDeck Batch 19. Single-source write-up, so treat the number as unverified. |
| Inference | The packaging is the lesson: it sells a *role* ("your new SDR") that you hire, not a tool that you configure. Onboarding is done *for* the customer. |
| Inference | Horizontal by role, vertical by customer list. Outbound-heavy, which is the part that does **not** transfer to the UAE (see below). |

### What transfers and what does not

| Fastyr/Avoca trait | Dubai verdict |
|---|---|
| "AI employee" packaging, done-for-you onboarding | **Copy.** Owners of 5-50 technician firms will not configure prompts. Vocado staff set up the price list and areas. |
| Outbound cold calling | **Do not copy.** Cabinet Resolution 56 of 2024: TDRA approval, 9am-6pm, call caps, DNC registry, AED 50k-150k fines per violation. See `04-compliance.md`. |
| Voice-first | **Adapt.** Dubai customers expect WhatsApp (85% want it). Voice for inbound calls, WhatsApp for everything else. |
| English only | **Rebuild.** Arabic (Gulf), English, Hindi, Urdu; mixed in one call. |
| Integrate with ServiceTitan | **Replace** with the built-in job board and WhatsApp job cards to technicians. |

## 3. Reverse-engineered architecture (what `app/` implements)

```
 Customer call ─► telephony/voice bridge ─► POST /api/voice/{co}/turn ─┐
 Customer WhatsApp ─► Meta webhook ─► POST /webhook/whatsapp ──────────┤
                                                                       ▼
                                         agent.handle_message
                                           1. emergency keyword pre-check (no LLM, always hands off)
                                           2. LLM tool loop (max 6 steps)
                                                get_available_slots / get_price / book_job
                                                find_my_jobs / cancel_job / create_amc_lead / handoff_to_human
                                           3. persist transcript + outcome
                                                                       │
              job board · hand-offs · transcripts · weekly report ◄────┘
              WhatsApp outbox: job card to technician, confirmation to customer, alert to human
```

Design decisions worth knowing:

- **Money and time never come from the model.** Prices come from `get_price`, slots from `get_available_slots`; `book_job` re-validates the slot and capacity, so a hallucinated time cannot create a booking (`tests/test_tools.py`).
- **Safety is code, not prompt.** Gas, smoke, burning smell, sparks, flooding trigger an immediate hand-off in four languages before the model is called (`tools.is_emergency`).
- **Fail to a human.** If the model errors, the customer gets a callback promise and the owner gets an alert, never silence.
- **Tenant isolation.** Every query is scoped by `company_id`; the dashboard uses a per-company API key.
- **Provider-neutral brain.** `AnthropicBrain` for production; `RuleBrain` is an offline demo only so the product and tests run without a key.

## 4. Where Vocado can beat the US originals in Dubai

- Gulf Arabic and code-switching as a day-one feature (US products treat Spanish as the second language at best).
- WhatsApp as a first-class channel, including technician dispatch by WhatsApp job card.
- Seasonal framing: the May-September compressor-failure peak is a natural deadline for the sale.
- Cheap human call centers are the real competitor locally, so cost-per-booked-job and 24/7 coverage are the argument, not "AI".
