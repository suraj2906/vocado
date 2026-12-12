# Voice stack decision

Research: [`research/voice-comparison-2026-12-12.md`](research/voice-comparison-2026-12-12.md) (tags [Sn] refer to its sources).
Reddit was blocked for that research, so no native-speaker Reddit opinions are included.

## Decision now: Twilio, with a simple Gather bridge

- **Telephony: Twilio** (your call). Built: `/twilio/voice/{slug}` (incoming call), `/turn` (each utterance), `/status` (call ended).
- **How it works:** Twilio transcribes the caller (`<Gather input="speech">`), Vocado's agent decides the reply, Twilio speaks it (`<Say>` with an Amazon Polly voice). The caller can interrupt the speech. Emergencies `<Dial>` the on-call technician; finished calls `<Hangup/>`.
- **Why this first:** it works on a plain Twilio number with no extra vendor, and every part is testable. **Trade-off:** each turn waits for the full transcript and the full reply, so expect noticeably slower turns than the streaming stacks below, and Twilio's built-in speech recognition and Polly voices are not the best for Gulf Arabic.
- **Not verified against live Twilio** from this environment; the TwiML and signature check follow Twilio's documented format and are unit-tested.

## Twilio facts that matter (from the research)

| | |
|---|---|
| UAE numbers | Conflicting: a pre-2024 support article says Twilio "does not offer any Local or Mobile" UAE (or India) numbers [S42]; current guidelines describe UAE toll-free and geographic numbers usable "only to receive inbound voice calls" [S41]. Inbound-only is enough for Vocado. **Confirm with Twilio sales before promising a Dubai number.** |
| India numbers | Same support article title covers India [S42]. Expect no Indian local number on Twilio; see `08-mumbai-test.md` for the workaround. |
| Known issue | Twilio logged a ConversationRelay + ElevenLabs latency incident [S51]; a developer reports ElevenLabs transfers cut off early with Twilio [S50]. |

## Upgrade path for the Dubai product (when Arabic quality matters)

| Step | Stack | Est. cost | Why |
|---|---|---|---|
| Pilot quality | Twilio number → SIP or Twilio integration → **ElevenLabs Agents** with Vocado's tools as webhooks | ~AED 0.33/min [§6] | Best independent Gulf-Arabic evidence: Scribe v2 24.4% WER on Emirati speech [S34]; v3 TTS rated 4.01/5 for UAE dialect by native raters [S37] |
| Scale | **LiveKit** agent + ElevenLabs Scribe v2 STT + Cartesia or ElevenLabs Flash TTS + small fast LLM | ~AED 0.15/min [§6] | Lowest cost; you own latency and turn-taking |
| Middle | Telnyx Voice AI | ~AED 0.22/min [§6] | Claims a Dubai point of presence and UAE numbers (vendor claims) [S22] |

The agent, tools and safety logic stay the same in every option. Only the bridge changes, because `agent.handle_message` is provider-neutral.

## Before choosing: run the one-afternoon test

The research's 10-scenario test (section 7) on 3-4 candidates: English, Emirati Arabic, Arabic-English mix, Hindi, Urdu, noise, interruptions, angry caller, "I smell gas", Levantine price question. Pass mark: at least 90% task success, median latency under 1.2 s, Emirati naturalness at least 3.5/5 with at least one Emirati listener.

## Not decided

- AI disclosure on inbound calls: your call ("we'll see"). The greeting currently discloses; override it per company with `settings.greeting`.
