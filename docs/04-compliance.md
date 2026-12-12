# UAE compliance checklist

**This is an engineering checklist from the research doc, not legal advice.** Have a UAE lawyer confirm before launch.

| Area | Rule (per research doc) | What Vocado does |
|---|---|---|
| Outbound telemarketing | Cabinet Resolution 56 of 2024: TDRA approval, 9am-6pm, one call/day and two/week if unanswered, no DNC numbers, calls only from local numbers registered to the company's licence. Fines AED 50,000-150,000 per violation. | **v1 is inbound only.** No cold outreach by AI. Outbound limited to existing customers (job confirmations, reminders): get a lawyer's view on whether these are "telemarketing" before sending renewal or AMC promotions. |
| Telephony | **Unconfirmed:** how to get UAE numbers for an AI agent via a licensed carrier; VoIP is restricted. | Week-1 task: ask a licensed carrier/CPaaS, and whether a UAE entity is needed first. Fallback: the customer forwards their existing number to the agent. Do not launch voice before this is answered. |
| Personal data | Federal PDPL limits cross-border transfers, no general localization rule. | Tell callers the call is handled by an AI assistant and recorded (add to greeting). Keep transcripts per company; add retention and deletion. Check where the LLM and speech vendors process data. |
| Health data | ICT in Health Fields Law requires UAE storage. | Out of scope for this product (AC). Matters only if you later build the clinic product. |
| WhatsApp | Meta rules: opt-in, templates for business-initiated messages outside 24h. | Customer-initiated chats are free-form. Job cards to technicians and confirmations after a phone call need approved templates. |
| AI disclosure | Customers prefer humans (90%, 2023 survey). | Disclose on the first line: "AI booking assistant". Always offer a human. |

## Code-level controls already in the repo
- Emergency keywords bypass the model and hand off (tested).
- Per-company data isolation and API keys (tested).
- Webhook signature verification when `WHATSAPP_APP_SECRET` is set (tested).
- Prompt-injection rule in the system prompt; tools re-validate every input server-side.

## Still to build before real customers
- [ ] Call recording consent line + retention policy
- [ ] Per-customer data export and deletion
- [ ] Production auth for the dashboard (currently one API key per company)
- [ ] Rate limiting on public endpoints
