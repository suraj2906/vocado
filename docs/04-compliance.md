# UAE compliance checklist

**An engineering checklist, not legal advice.** Have a UAE telecom lawyer confirm before launch. Source tags refer to
`research/teardown-2026-12-12.md`; [S45] is the primary text of Cabinet Resolution 56 of 2024 and [S46] the penalties table in Resolution 57.

## Telemarketing (Resolution 56), primary text

| Rule | Article | Vocado |
|---|---|---|
| Applies to all UAE-licensed companies, free zones included | Art. 3 | Applies to your pilot customers and to you |
| "Telemarketing" covers marketing calls, SMS **and messages via social media apps** (WhatsApp) | Art. 1 | AMC renewal and promo WhatsApps are telemarketing |
| Communication **at the consumer's request** is excluded | Art. 1 | Inbound booking calls and chats are outside it (inference; confirm with a lawyer) |
| Prior approval to telemarket; local numbers from licensed UAE telecoms, registered under the company's licence | Art. 4(1), 4(3) | Paperwork per customer before any campaign. Not automated |
| State identity and purpose at the start; disclose recording at the start | Art. 4(7), 4(11) | Greeting does both on every call (`/api/voice/{slug}/greeting`) |
| Marketing only 09:00-18:00; no callback after a rejection; one call a day and two a week when unanswered; never to DNCR numbers | Art. 4 | Enforced by `compliance.check_marketing` |
| Automated systems must ask whether the consumer wants to continue before marketing | Art. 5(6)-(7) | Agent asks permission before the AMC offer |
| Penalties, e.g. AED 10,000 / 25,000 / 50,000 for not recording marketing calls; fines up to AED 150,000 | Res. 57 [S46]; [S49] | AED 19M fines and 9,400 numbers cut reported in 2026 [S50] |

**Unverified:** a vendor claims TDRA's 2025 guidelines make AI disclosure mandatory [S51, vendor]. The primary text was not found. Vocado discloses anyway.

## Numbers and telephony

- Licensed operators: e& (Etisalat) and du. Vendors claim all VoIP must be TDRA-licensed and PSTN calls must transit e& or du [S51, vendor]. Telnyx advertises UAE numbers and a Dubai point of presence [S52, vendor].
- **Still open:** whether an AI agent may answer on a forwarded du/e& number, and whether a free-zone startup can hold numbers for clients. No primary rule found. Ask du Business, e& Business and TDRA. Do not launch voice before this is answered.

## Data

- Federal PDPL limits cross-border transfers; no general localisation rule (research doc). Health data must stay in the UAE, which is not relevant to AC.
- Check where your speech and LLM vendors process audio and transcripts; prefer a UAE or Middle East region where offered.

## WhatsApp

- Meta per-message pricing since 1 July 2025 [S58]. Business-initiated messages need approved templates. Marketing templates also count as telemarketing under Res. 56.

## Controls in the code (all tested)

- [x] Greeting with identity, AI and recording disclosure (EN/AR)
- [x] Emergency keywords bypass the model; live transfer to the on-call technician
- [x] Marketing guard: consent required, opt-out by "STOP"/"توقف", rejection is permanent, DNCR list, 09:00-18:00, 1/day and 2/week caps
- [x] Consent recorded when a customer asks for AMC details
- [x] Per-company isolation and API keys; WhatsApp signature check; CSV formula-injection guard

## Still to do before real customers

- [ ] Lawyer sign-off on the inbound exclusion and on reminders/renewals as marketing or not
- [ ] Prior approval and number registration for any customer running AMC campaigns
- [ ] Load the TDRA DNCR export (`compliance.add_to_dncr`); the source and format of that export are not confirmed
- [ ] Call recording storage, retention period, export and deletion per customer
- [ ] Production auth for the dashboard; rate limiting on public endpoints
