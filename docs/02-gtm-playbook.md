# Go-to-market playbook: AC and maintenance companies, Dubai

## Strategy in one line (from the Avoca teardown)
Avoca built for **one anchor customer** for three months, and that customer introduced the first ten (Fortune, research [S3]). Do the same: find one respected 20-50 technician AC firm, run Vocado for them for free or at cost until it books jobs reliably, then use their name, their numbers and their introductions. Do not chase ten logos before one works.

## Ideal customer
- AC, MEP or handyman company with **5-50 technicians**, running Google Ads or Dubizzle/Facebook ads (paying for calls they may miss).
- Owner or operations manager decides alone. Facility-management firms with annual contracts come later.
- Signals of pain: calls ring out at night, one coordinator juggling WhatsApp and Excel, summer overtime.

## Competition you will be compared with (research section 7)
| Who | What | Your answer |
|---|---|---|
| A cheap human call center or the owner's own phone | The real incumbent | 24/7, every language, every call logged, costs less than one agent |
| Facilio Helpdesk AI | Voice + WhatsApp agent for UAE **facilities-management** firms; vendor claims 80% of calls handled, live in 3 days [S53] | Built for small AC firms, priced for them, with its own job board |
| Callab.ai, Actualize "Faseeh", CNTXT Munsit, HeyBreez | Arabic voice AI vendors and platforms [S54]-[S57] | They sell engines and enterprise projects; Vocado is a finished booking desk for one trade. Some are possible suppliers |
| Urban Company | Consumer marketplace for AC servicing in Dubai [S61] | Owners keep their own customers and margin instead of paying a marketplace |

## Offer (one sentence)
"Your phone and WhatsApp answered 24/7 in Arabic, English, Hindi and Urdu, every job booked and sent to your technician on WhatsApp. Free 14-day pilot on after-hours calls only, and you pay nothing unless it books you jobs."

## Outreach
Your own first-time outreach to businesses is fine; do not use any bulk or automated calling (see `04-compliance.md`). Send each message by hand from a normal WhatsApp or LinkedIn account, to owners whose number is published on their business listing.

**WhatsApp, English**
> Hi {name}, I'm {you}. I'm testing an AI booking desk for AC companies in Dubai: it answers calls and WhatsApp at night and in the summer rush, books the visit and sends the job to your technician. Could I run it free on your after-hours calls for two weeks? You'd get a report of every booking it caught. 5 minutes to explain?

**WhatsApp, Arabic (have a native speaker review before sending)**
> مرحبا {name}، أنا {you}. أجرّب نظام حجز بالذكاء الاصطناعي لشركات التكييف في دبي: يرد على المكالمات والواتساب ليلًا وفي موسم الذروة، يحجز الزيارة ويرسل المهمة للفني. هل تسمح لي بتجربته مجانًا على مكالمات ما بعد الدوام لمدة أسبوعين؟ ستحصل على تقرير بكل حجز تم.

**Phone opener (when *they* take your call, 20 seconds)**
> "I won't take long. Do you miss calls after 8pm or when all lines are busy? I have a way to book those jobs automatically, free for two weeks, no change for your day staff."

## Discovery call: 10 questions (10 minutes)
1. How many calls a day in July? How many go unanswered?
2. Who answers at night and on Fridays? What does that person cost you?
3. Where do bookings live today: WhatsApp, Excel, an app?
4. What is an average job worth? And an AMC?
5. What share of enquiries come from ads, and what does a lead cost?
6. What languages do your callers speak?
7. How does a technician learn about a job today?
8. What would make you NOT trust an AI with a customer? (Hear objections early.)
9. Which jobs must always go to a human?
10. If it booked 10 extra jobs a month, what would that be worth?

## ROI framing for Dubai (not US maths)
Avoca's pitch rests on a missed call being a "$30,000-40,000" install [S3]. That does not hold for Dubai AC servicing. Argue per routine job (AED 150-350) and, above all, per **annual maintenance contract** (from about AED 1,499 a year for an apartment, research doc): one AMC captured covers about half a month of the full desk. Lead with "jobs and contracts booked while you were closed", which is how Avoca frames it ("on track to book $1B in jobs" [S4]).

## Objections
| Objection | Answer |
|---|---|
| "Customers hate bots." | 90% prefer humans (Zbooni, 2023), so it opens as the booking desk, answers fast, and hands to your staff on request or on any complaint. Pilot is after-hours only, when the alternative is voicemail. |
| "What if it says something wrong?" | Prices come from your list, times from your calendar, and it never promises a fix, only a visit. Every call is transcribed for you to review. Emergencies go straight to a human. |
| "Arabic accents?" | Show the live demo in their dialect. If the speech model fails, you swap providers; say so honestly. |
| "I already have a call center." | Keep it for the day. Pilot only covers nights and overflow, and the report shows what it caught. Later: score your human agents' calls too (Avoca's "Coach" [S14], on the roadmap). |
| "Too expensive." | AED 2,900 vs a CSR at AED 3,322 plus visa, housing, cover; it works 24/7. |

## Pilot mechanics
1. Day 0: collect price list, service areas, technician WhatsApp numbers, after-hours window. You configure (`app/seed.py` shows the shape).
2. Forward their after-hours calls/overflow to the Vocado number; connect their WhatsApp Business number.
3. Day 7: send the weekly report on WhatsApp. Day 14: review calls together, then offer the full desk.
4. Record every failure in a shared log. It is your product roadmap.

## Sales assets in this repo
- Landing page: `site/index.html`. Avoca's main call to action is "Talk to our AI" [S1]: once the voice bridge exists, put a live demo number at the top of the page.
- Live demo: dashboard "Demo chat" tab (`/`)
- Onboarding: `scripts/onboard.py` with `onboarding/example-company.json`. Collect the same fields on the discovery call, so setup is done the same day.
- Owner report: `/api/report/weekly` (text version goes straight into WhatsApp)
