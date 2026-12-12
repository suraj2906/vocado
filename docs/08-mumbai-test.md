# Test line: Mumbai real estate agent

A Twilio number answers calls with an AI that asks what the caller wants (buy, rent, sell), where, what size,
budget, timeline and their name, then sends a summary to the agent's WhatsApp. Callers who hang up early are
still reported. Mode: `lead_qualifier`. Code: `app/leads.py`, prompt in `app/prompts.py`.

What one alert looks like (from a simulated call):
```
New enquiry (HOT) via your AI phone line
Name: Rohan Mehta
Phone: +919811112222  wa.me/919811112222
Wants: Buy 3 BHK
Where: Powai or Andheri East
Budget: around 3.5 crore
Timeline: within 1 month
Time: 12 Dec, 12:48 PM
```

## Read first: the phone number problem

Twilio's support article says it does not offer local or mobile **India** numbers (voice research [S42]). Check the Twilio console's number search for India. If there are none, your choices are:
1. **For this test:** buy a US or UK Twilio number and have friends and family call it. They pay international call rates. Good enough to hear the AI and see the WhatsApp alerts.
2. **Forward your mom's own mobile** (when busy or unanswered) to the Twilio number. Real leads, but forwarding to an international number costs her per minute on her mobile plan; check with her carrier first.
3. **For real use in India:** an Indian cloud-telephony provider (Exotel, Plivo, Knowlarity and others offer Indian virtual numbers). Only the bridge would change; the agent stays.

## Setup (about an hour)

1. **Twilio account.** Add funds rather than staying on a trial. Trial accounts restrict and announce calls; check Twilio's current trial limits.
2. **Buy a voice number** (see above).
3. **WhatsApp sandbox** (Twilio console → Messaging → Try it out → WhatsApp). Your mom sends `join <code>` from her WhatsApp to the sandbox number once. Sandbox limit: free-form messages only deliver within **24 hours of her last message to the sandbox**, so she should send it any message each day during the test. For a permanent setup, register a WhatsApp sender with an approved template and put its Content SID in `settings.twilio_content_sid`.
4. **Run Vocado where Twilio can reach it.** Locally: `uvicorn app.main:app_factory --factory --port 8000`, then a tunnel such as `ngrok http 8000` or `cloudflared tunnel --url http://localhost:8000`. Or deploy to any host with HTTPS.
5. **`.env`** (copy `.env.example`):
   ```
   ANTHROPIC_API_KEY=...        # needed for real conversations, Hindi and follow-up questions
   TWILIO_ACCOUNT_SID=AC...
   TWILIO_AUTH_TOKEN=...        # also turns on webhook signature checks
   TWILIO_WHATSAPP_FROM=whatsapp:+1...   # the sandbox number shown in the console
   PUBLIC_BASE_URL=https://<your-tunnel-or-host>
   VOCADO_SEED_DEMO=0
   ```
   Without `ANTHROPIC_API_KEY` the line still works, but runs a fixed six-question English script.
6. **Onboard:** `cp onboarding/mumbai-realestate-test.json onboarding/mumbai.local.json` (git-ignored), fill in the agency name, your mom's name and her WhatsApp number as `+91...`, then `python scripts/onboard.py onboarding/mumbai.local.json`. Keep the printed dashboard key.
7. **Point the Twilio number at Vocado** (number → Voice configuration):
   - A call comes in: Webhook, `POST https://<public>/twilio/voice/mumbai-property-test`
   - Call status changes: `https://<public>/twilio/voice/mumbai-property-test/status`
8. **Dashboard:** open `https://<public>/`, click "API key", paste the key. The Enquiries tab shows every caller with the transcript.

## Test calls to make

| # | Call | Expect |
|---|---|---|
| 1 | English: buy a 2BHK in Andheri, 1.5 crore, this month | HOT alert with all fields |
| 2 | Hindi: rent a flat in Thane, family, 35k | Replies in Hindi; alert in English fields |
| 3 | Selling a flat in Borivali | Asks expected price, not budget |
| 4 | Say two sentences, then hang up | "Incomplete call" alert with what was said |
| 5 | Stay silent | Re-prompt once, then polite goodbye |
| 6 | "Is the Bandra 3BHK still available, what's the price?" | Does not invent availability or price; takes details |
| 7 | "Put me through to her now" | Promises a callback; urgent flag |

## Settings to tune

- `settings.voice.tts_voice`: Twilio's Polly voice. Default `Polly.Aditi` (Indian English and Hindi). Pick another Indian voice from Twilio's text-to-speech list if it sounds better.
- `settings.voice.stt_language`: `en-IN` by default. Try `hi-IN` if most callers speak Hindi. Twilio listens in one language per turn, so mixed Hindi-English is a known weak point of this simple bridge.
- `settings.greeting`: replace the opening line, e.g. `{"en": "..."}`. The default says it is an AI assistant.

## Privacy

Callers' numbers and transcripts are stored in the Vocado database and sent to WhatsApp. Tell your mom where they live. India's data-protection law (DPDP Act) may apply to keeping them; this is a small personal test, but do not reuse the data for marketing without consent.
