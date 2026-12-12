# Runbook: from this repo to a live pilot

## 1. Run it locally (2 minutes)
```bash
python3 -m venv .venv && . .venv/bin/activate && pip install -r requirements.txt
cp .env.example .env            # add ANTHROPIC_API_KEY for the real agent
uvicorn app.main:app_factory --factory --port 8000
# the demo company's API key is printed on startup; open http://localhost:8000, click "API key"
python -m pytest                # 32 tests
python -m app.cli               # chat in the terminal
```
Without `ANTHROPIC_API_KEY` the offline `RuleBrain` runs (English demo only). With it, `AnthropicBrain` uses `VOCADO_MODEL` (default `claude-haiku-5-5`, chosen for voice latency; raise to a larger model if booking accuracy needs it).

## 2. Onboard a company
Today: insert rows (`companies`, `services`, `technicians`) like `app/seed.py`. Set `wa_phone_number_id` to route their WhatsApp number. An admin screen is a next step; do it by script for the first five pilots.

## 3. Connect WhatsApp
1. Meta Business account, WhatsApp Business Cloud API app, one number per pilot company.
2. Webhook URL `https://<host>/webhook/whatsapp`, verify token = `WHATSAPP_VERIFY_TOKEN`, set `WHATSAPP_APP_SECRET`.
3. `WHATSAPP_TOKEN` enables sending. Create templates for technician job cards and booking confirmations (business-initiated messages outside 24h).
4. Until then everything queues in the `outbox` table (dashboard tab "WhatsApp outbox").

## 4. Connect voice
`POST /api/voice/{company_slug}/turn` takes `{call_id, caller_phone, text}` with header `X-Voice-Secret`, and returns `{reply, transfer_to, end_call}`. That is deliberately provider-neutral. Options for the bridge, which is **not built yet**:
- **Hosted (fastest):** a voice platform such as Retell with a custom-LLM webhook pointed at this endpoint. Cheapest to start (about AED 0.46/min per the research doc).
- **Self-hosted (best margin):** LiveKit or Pipecat with an Arabic-capable speech-to-text/text-to-speech provider (Maqsam, CNTXT Munsit and others in the research doc). Test Gulf-dialect accuracy on real recordings first.
Whichever you pick, add streaming and a filler phrase to hide latency; this endpoint is request/response.
**Blocker to resolve first:** UAE phone number sourcing (see `04-compliance.md`).

## 5. Deploy
Any container host works: `uvicorn app.main:app_factory --factory`. SQLite is fine for pilots (single process); move to Postgres before multiple workers. Put it behind HTTPS. Set `VOCADO_SEED_DEMO=0` in production, otherwise the demo tenant and its key are created.

## 6. Known gaps (be honest with pilots)
- No voice bridge or number yet; WhatsApp sending needs your Meta credentials.
- Arabic/Hindi/Urdu quality depends entirely on the LLM and speech vendor; the offline brain is English only.
- Slots are fixed 2-hour windows with technician-count capacity, no travel-time routing.
- No admin UI for onboarding; no per-company greetings or business hours beyond open/close hour.
- The Anthropic brain has not been exercised against the live API in this environment (no key); only the loop, tools and offline brain are tested.
