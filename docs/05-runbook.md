# Runbook: from this repo to a live pilot

## 1. Run it locally (2 minutes)
```bash
python3 -m venv .venv && . .venv/bin/activate && pip install -r requirements.txt
cp .env.example .env            # add ANTHROPIC_API_KEY for the real agent
uvicorn app.main:app_factory --factory --port 8000
# the demo company's API key is printed on startup; open http://localhost:8000, click "API key"
python -m pytest                # 75 tests
python -m app.cli               # chat in the terminal
```
Without `ANTHROPIC_API_KEY` the offline `RuleBrain` runs (English demo only). With it, `AnthropicBrain` uses `VOCADO_MODEL` (default `claude-haiku-5-5`, chosen for voice latency; raise to a larger model if booking accuracy needs it).

## 2. Onboard a company
Copy `onboarding/example-company.json`, fill in the company's real price list, technicians and areas, on-call number and rules, then:
```bash
python scripts/onboard.py onboarding/<company>.json
```
It validates the config, creates the company and prints its dashboard API key (send it privately). Rules:
- `hours`: per weekday (0=Mon ... 4=Fri, 5=Sat, 6=Sun), `[open, close]` or `null` for closed
- `closed_dates`, `holiday_fees` (date → AED), `weekday_fees` (weekday → AED)
- `oncall_phone` receives emergency alerts and live transfers; `human_phone` receives callback tickets
Set `wa_phone_number_id` to route their WhatsApp number.

## 3. Connect WhatsApp
1. Meta Business account, WhatsApp Business Cloud API app, one number per pilot company.
2. Webhook URL `https://<host>/webhook/whatsapp`, verify token = `WHATSAPP_VERIFY_TOKEN`, set `WHATSAPP_APP_SECRET`.
3. `WHATSAPP_TOKEN` enables sending. Create templates for technician job cards and booking confirmations (business-initiated messages outside 24h).
4. Until then everything queues in the `outbox` table (dashboard tab "WhatsApp outbox").

## 4. Connect voice

**Twilio (built):** point the number's "A call comes in" webhook to `POST https://<host>/twilio/voice/{slug}` and "Call status changes" to `/twilio/voice/{slug}/status`. Set `TWILIO_AUTH_TOKEN` (signature checks) and `PUBLIC_BASE_URL`. Voice and language per company in `settings.voice` (`tts_voice`, `stt_language`, `greeting_language`). Step-by-step example: `08-mumbai-test.md`. Stack choice and upgrade path: `07-voice-stack.md`.

**Any other provider (generic endpoints):**
1. At call start, play `GET /api/voice/{company_slug}/greeting` (AI and recording disclosure, EN and AR).
2. Each turn: `POST /api/voice/{company_slug}/turn` with `{call_id, caller_phone, text}` and header `X-Voice-Secret`. It returns `{reply, transfer_to, end_call}`.
3. When `transfer_to` is set (emergencies only), transfer the call to that number. Otherwise never transfer: other hand-offs are callbacks.

Options for a streaming bridge (better latency and Arabic), **not built yet**:
- **Hosted (fastest):** a voice platform such as Retell with a custom-LLM webhook pointed at this endpoint. Cheapest to start (about AED 0.46/min per the research doc).
- **Self-hosted (best margin):** LiveKit or Pipecat with an Arabic-capable speech-to-text/text-to-speech provider (Maqsam, CNTXT Munsit and others in the research doc). Test Gulf-dialect accuracy on real recordings first.
Whichever you pick, add streaming and a filler phrase to hide latency; this endpoint is request/response.
- **Numbers:** Telnyx advertises UAE numbers and a Dubai point of presence (vendor claim [S52]); du and e& are the licensed operators. Retell includes 20 concurrent calls, then $8 per extra concurrent call per month [S42].
**Blocker to resolve first:** whether an AI may answer on a forwarded or virtual UAE number (see `04-compliance.md`).

## 5. Deploy
Any container host works: `uvicorn app.main:app_factory --factory`. SQLite is fine for pilots (single process); move to Postgres before multiple workers. Put it behind HTTPS. Set `VOCADO_SEED_DEMO=0` in production, otherwise the demo tenant and its key are created.

## 6. Known gaps (be honest with pilots)
- The Twilio bridge is built but untested against live Twilio; turns are slower than a streaming stack. No UAE number confirmed yet.
- WhatsApp sending needs Meta or Twilio credentials.
- Arabic/Hindi/Urdu quality depends entirely on the LLM and speech vendor; the offline brain is English only.
- Slots are fixed 2-hour windows with technician-count capacity, no travel-time routing.
- Onboarding is by JSON script, not a UI; there is no Excel import of past customers yet (CSV export exists).
- The marketing guard exists but no campaign sender uses it yet.
- The Anthropic brain has not been exercised against the live API in this environment (no key); only the loop, tools and offline brain are tested.
- The offline demo brain does not mention visit fees or ask permission before the AMC offer; only the Claude prompt does.
