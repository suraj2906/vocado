# Voice AI comparison for Vocado (Dubai AC booking desk)

**Access date:** 12 December 2026. Pricing pages were read 11–12 Dec 2026 (stored copies noted in Sources). FX: 1 USD = 3.6725 AED.

**Labels:** [FACT] = vendor page, docs, or benchmark I opened. [COMMUNITY] = forum/review/developer opinion, with count of independent people. [INFERENCE] = my deduction or arithmetic. ⚠ = vendor-written comparison of a competitor, or single anecdote.

**Important limitation:** Reddit was **not reachable** from this research environment (reddit.com returned "blocked"; web search returned no reddit.com threads for 8+ queries across r/VoiceAI, r/LocalLLaMA, r/elevenlabs, r/Dubai, r/arabs). Community evidence below comes from vendor forums (Retell, Vapi, OpenAI), G2, Hacker News, dev.to and Twilio's status page. **Native-speaker Reddit opinions on Gulf Arabic voices: NOT FOUND.** Section 5 lists the exact threads to read yourself.

---

## 1. Bottom line

**Your assumptions:** Retell at ~$0.125/min is **roughly right to slightly high** (I compute $0.089–$0.114/min before UAE telephony). Self-hosted LiveKit/Pipecat at ~$0.06/min is **too high**: a LiveKit stack with Arabic-capable STT lands near **$0.035–0.045/min** (AED 0.13–0.17). Telnyx's hosted Voice AI already sits near $0.06/min with a Dubai point of presence.

### (a) Fastest pilot in 2–3 weeks: **ElevenLabs Agents + your own tool webhooks + SIP from a UAE-capable carrier**
- Why: ElevenLabs owns both halves that matter for Gulf Arabic. Its Scribe v2 STT scored 24.40% WER on Emirati speech in an independent Dubai-lab test, better than GPT-transcribe (26.30) and Speechmatics Enhanced (26.78) [FACT] [S34]. Its v3 TTS got 4.01/5 for UAE dialect pronunciation and 3.89/5 naturalness from native raters [FACT] [S37]. Agents billing is one per-minute line, and teams report a basic agent working in 15–30 minutes [COMMUNITY ⚠, relayed by competitor Retell] [S52].
- **Estimated all-in: ~$0.091/min ≈ AED 0.33/min** (arithmetic in §6).
- **Biggest risk:** the per-minute column labels on the Agents page did not extract cleanly ($0.080 / $0.010 / $0.160 seen) [FACT] [S4]. Burst pricing above your concurrency cap is $0.160/min [FACT] [S3]. Data is stored in the US by default; EU/India/Singapore residency is Enterprise-only, with no UAE region [FACT] [S59].

### (b) Lowest cost at scale: **LiveKit Agents (Cloud "Ship" or self-hosted worker) + ElevenLabs Scribe v2 Realtime + small fast LLM + Cartesia Sonic 3.6 or ElevenLabs Flash TTS + Telnyx SIP / WhatsApp Calling**
- Why: you pay component list prices with no middleware fee except LiveKit's $0.01/min agent session, and the $50 Ship plan includes 5,000 agent minutes and 5,000 SIP minutes [FACT] [S10]. Scribe v2 Realtime costs $0.22/hour ($0.0037/min) [FACT] [S3]. WhatsApp user-initiated calls cost nothing from Meta [FACT] [S43], and Telnyx can route WhatsApp calls into the same AI agent [FACT] [S24].
- **Estimated all-in: ~$0.040/min ≈ AED 0.15/min** at list prices; ~$0.033/min (AED 0.12) for WhatsApp-call traffic.
- **Biggest risk:** you own latency tuning, turn-taking, uptime and UAE telephony compliance. A cost analyst puts self-hosting LiveKit media servers as worthwhile only above ~1.5M agent-minutes/month [COMMUNITY, single source] [S57], so stay on LiveKit Cloud until then [INFERENCE].

**Middle path to test:** Telnyx Voice AI Agents at "$0.05 per minute" bundling orchestration, STT and TTS, plus LLM and telephony [FACT] [S20], with a Dubai PoP and UAE DIDs advertised [FACT ⚠ vendor] [S22]. ≈ $0.061/min (AED 0.22).

---

## 2. Comparison tables

**Normalisation assumptions [INFERENCE]:** 3-minute booking call, 50% agent talk. Per conversation minute: STT streams the full minute; TTS speaks 0.5 min ≈ 400 characters (Cartesia states "about 750 to 800 credits per minute of audio", 1 credit = 1 character [S16]); LLM ≈ 10,000 input + 200 output tokens per minute (≈3 turns/min × ~3,000-token context). LiveKit prices GPT-5.4 mini at $0.0030/min [S10], which matches that load. Arabic text may tokenize larger; treat LLM figures as ±2×.

### Level A — hosted platforms

| Platform | Exact list price (checked 11–12 Dec 2026) | Est. all-in USD/min | AED/min | Arabic / Gulf | Code-switch & other langs | Notes |
|---|---|---|---|---|---|---|
| **Retell AI** | Voice infra "$0.055/min"; LLM GPT "$0.0016+/min"; TTS "$0.015/min", ElevenLabs "$0.040+/min"; telephony "$0.015/min" US; PAYG "$0.07–$0.31/min"; 20 free concurrent calls; extra "$8 per concurrent call per month" [S1] | 0.089 (default TTS) – 0.114 (ElevenLabs) + UAE telephony | 0.33–0.42 | Arabic ar-SA listed with ASR+TTS coverage [S67]; Gulf-specific: NOT FOUND | Mixing language families gives "some accuracy loss per language" [S68] | Custom LLM via WebSocket; with custom LLM you run your own tool calls [S44]. SOC 2, HIPAA-ready [S1] |
| **Vapi** | "Pre-paid, $0.05/min Vapi hosting"; Deepgram $0.0095–0.0099; OpenAI $0.0077–0.0452; ElevenLabs $0.0146–0.0238; Telnyx $0.0055/min; 4 concurrent calls free tier, $10/line/month extra; HIPAA "$2,000/month" [S2] | 0.087–0.097 | 0.32–0.36 | Depends on chosen STT/TTS | Depends on providers | Data retention 14 days on free tier [S2]; no data regions listed [S2] |
| **ElevenLabs Agents** | Plans: Free 15 min, Starter 75, Creator 275, Pro 1,238, Scale 3,738, Business 12,375 min; concurrency 4/6/10/20/30/40; values "$0.080", "$0.010", "$0.160" shown; LLM "Based on usage"; telephony "At cost" [S4]. API page: $0.08/min, burst $0.160/min [S3] | ~0.091 | ~0.33 | Scribe v2 + v3 TTS evidence (§4) | 70+ languages claimed on Arabic marketing pages | US default storage; EU/IN/SG residency Enterprise-only [S59] |
| **Bland** | Start "$0.14/min" talk, $0.05/min transfer, 10 concurrent, 100 calls/day cap; Build "$0.12/min", $299/month, 50 concurrent [S5] | 0.12–0.14 + telephony | 0.44–0.51 | NOT FOUND | NOT FOUND | Daily call caps on Start [S5] |
| **Synthflow** | "No free plan, self-serve trial, or public per-minute pricing"; custom annual agreement only [S6] | NOT FOUND | — | NOT FOUND | NOT FOUND | Requires scoping call [S6] |
| **OpenAI Realtime** | gpt-realtime-2.1: audio in $32 / out $64 per 1M, cached $0.40; gpt-realtime-2.1-mini: audio in $10 / out $20, cached $0.30 [S7]. User audio = 1 token/100 ms, assistant audio = 1 token/50 ms [S8] | mini ≈ 0.02–0.06; full ≈ 0.05–0.19 (context re-billing) | 0.07–0.70 | No Arabic dialect data found | Native multilingual | Needs telephony bridge (LiveKit/Pipecat/SIP) |
| **Gemini Live** | gemini-3.8-live / 3.1-flash-live-preview: audio in "$0.005/min", audio out "$0.018/min"; text in $0.75 / out $4.50 per 1M [S9] | ≈ 0.012 + context + bridge | ≈ 0.05 | Live API language table lists **Arabic (Egyptian) ar-EG** only [S32] | "Seamless multilingual switching" [S33] | Input audio 16 kHz PCM [S33]; Gulf risk high |
| **LiveKit Cloud** | Build $0/mo 1,000 min; Ship "STARTING AT $50/mo" 5,000 min then $0.01/min; Scale $500/mo 50,000 min; SIP Ship $0.004/min after 5,000 [S10] | 0.040 (see B) | 0.15 | Via plugins | Via plugins | Open source agents framework; self-host possible [S10] |
| **Telnyx Voice AI** | "$0.05 per minute" incl. STT+TTS; LLM separate, Kimi "~$0.006/min"; SIP inbound from $0.0032/min; $0.002/min Voice API fee [S20] | 0.061 | 0.22 | Arabic STT options: Basira $0.007, Humain $0.007, Cohere Arabic $0.0015/min [S21]; "59 Arabic voices" [S22] | Claims Arabic+English+South Asian switching [S64 ⚠] | Dubai PoP, UAE DIDs claimed [S22]; no public UAE number price [S23] |
| **Maqsam** (GCC) | No public per-minute price; seat plans from "US$45.00" per user (Capterra listing, see Open questions); pricing page lists "Support for 20+ Arabic dialects", "Bilingual code-switching (Arabic & English)" [S25] | NOT FOUND | — | Understands "GCC, Levantine, and Egyptian accents"; agent voice "Arabic neutral tone or a Saudi dialect" [S26] | Arabic+English only [S26] | Setup is "service-based" by Maqsam team [S26]; G2: call-quality complaints (5 reviews) [S27] |
| **Others (GCC)** | Unifonic: Arabic-first conversational AI, no public price [S62]; ZIWO: "Hosted and Engineered for the UAE", Urdu supported [S63] | NOT FOUND | — | Dialect claims ⚠ | ZIWO lists Urdu [S63] | Ask for UAE-hosted quotes |

### Level A — criteria matrix (latency, handling, control, compliance)

| Platform | Latency (claim vs independent) | Barge-in / turn-taking / transfer | Tool calling & own backend | Telephony / UAE | Data & compliance | Voice rights / custom voice | Dev effort |
|---|---|---|---|---|---|---|---|
| Retell | Competitor says ~620 ms added by middleware [S54 ⚠]; independent: NOT FOUND | Retell handles turn-taking; built-in `transfer_call`, `press_digit` [S44] | Custom LLM WebSocket; discards response if caller keeps talking [S44] | BYO SIP; Retell-managed numbers US-priced [S1] | SOC 2, HIPAA-ready [S1]; region NOT FOUND [S44] | ElevenLabs voices +$0.025/min [S1] | Low |
| Vapi | Production 500–900 ms per competitor [S52 ⚠] | Provider-dependent | Full BYO models, webhooks [S2] | Twilio/Vonage/Telnyx/SIP [S2] | HIPAA $2,000/mo; 14–180 day retention by plan [S2] | Via TTS vendor | Medium |
| ElevenLabs Agents | "sub-300ms" vendor claim [S53 ⚠] | Transfer bug with Twilio reported [S50]; Twilio handoff guide exists [S71] | Webhook tools, custom LLM supported [S59] | SIP / Twilio | US default; EU/IN/SG Enterprise; Zero Retention Mode optional [S59] | Cloning and voice library | Lowest |
| Bland | NOT FOUND | Transfer billed $0.04–0.05/min [S5] | Proprietary stack | BYO carrier [S5] | NOT FOUND | NOT FOUND | Low |
| OpenAI / Gemini S2S | NOT measured here | Native barge-in (Gemini) [S33] | Function calling; Gemini "Robust function calling" [S72] | Needs bridge | Gemini Vertex has EU regions [S72] | Gemini: custom voice per session [S33] | Medium–high |
| LiveKit (self-assembled) | Depends on components | You configure VAD/turn detector | Total control | SIP $0.003–0.004/min [S10] | You choose regions | Via TTS vendor | High |
| Telnyx Voice AI | "Sub-500ms" with Dubai PoP [S22 ⚠] | Built-in call control | Kimi or frontier LLMs [S20] | Own carrier; UAE DIDs claimed [S22] | Claims UAE-resident transcripts/inference [S22 ⚠] | Bundled voices; cloning NOT FOUND | Medium |
| Maqsam | NOT FOUND | Hands over to human agents [S26] | "Bring your own bot (BYOB)" [S25] | UAE numbers (G2 user) [S28] | NOT FOUND | Saudi/neutral voices only [S26] | Vendor configures [S26] |

Uptime histories and outage counts per vendor: NOT FOUND beyond the Twilio/ElevenLabs incident [S51].

### Level B — components

**Speech-to-text**

| Model | Price (exact) | USD/min | AED/min | Gulf/Emirati evidence | Code-switch |
|---|---|---|---|---|---|
| ElevenLabs Scribe v2 Realtime | "$0.22/hour" [S3] | 0.0037 | 0.013 | Emirati WER 24.40, Saudi 21.36 (private set, Oct 2026) [S34] | Not reported |
| Deepgram Nova-3 (Arabic) | Monolingual "$0.0048 / min" PAYG; Multilingual "$0.0058 / min" [S12] | 0.0048 | 0.018 | 17 variants incl. ar-AE; "up to ~40% lower" WER claim, no numbers in text [S13] | "Not mentioned" for Arabic [S13] |
| Soniox | Real-time "$0.12/hour" [S14] | 0.002 | 0.007 | Vendor claims Arabic and mixed-language handling [S15 ⚠]; no Gulf WER found | Claimed [S15] |
| Speechmatics | Standard $0.30/hr, Enhanced $0.50/hr, Melia 1 $0.16/hr, Linden 1 (voice agents) $0.20/hr [S18] | 0.0033 (Linden) | 0.012 | Enhanced: Emirati 26.78, Kuwaiti 33.84 [S34]; Melia 1 SADA 34.74 [S34] | Bilingual Ar-En model claimed [S19] |
| OpenAI | gpt-live-transcribe "$0.017/minute" [S7] | 0.017 | 0.062 | gpt-transcribe Emirati 26.30 [S34] | — |
| Google | Gemini 3.5 Transcribe Emirati 24.85 [S34]; price NOT FOUND | — | — | | |
| Azure STT | Prices show "$-" on page [S29]; via Telnyx $0.027/min [S21] | 0.027 | 0.099 | Older Azure models: SADA 58.50 WER [S34] | — |
| Munsit (CNTXT) | NOT FOUND (searched site listing, press) | — | — | SADA 27.71, avg 26.68 (public sets) [S34] | — |
| Cohere Transcribe Arabic (open) | $0.0015/min on Telnyx [S21] | 0.0015 | 0.006 | Emirati 45.31 (private set) [S34] despite best open-leaderboard avg 25.87 [S36] | Built for "bilingual Arabic-English speech" [S36] |
| Maqsam STT | Bundled; NOT FOUND | — | — | Not in benchmark [S34] | Claimed [S25] |

**Text-to-speech** (≈400 chars per conversation minute)

| Model | Price (exact) | USD/min | AED/min | Gulf voices |
|---|---|---|---|---|
| ElevenLabs Flash/Turbo; v3 Conversational | "$0.04" per 1K chars [S3] | 0.016 | 0.059 | v3 UAE DMOS 4.01, NMOS 3.89 [S37] |
| ElevenLabs Multilingual v2 / v3 | "$0.08" per 1K chars [S3] | 0.032 | 0.118 | as above |
| Cartesia Sonic 3.6 | Startup $49/mo 1.25M credits; Scale $299/mo 8M credits; 1 credit/char [S16] | 0.015–0.016 | 0.055–0.058 | Arabic in 44 languages [S17]; a "Reem … khaleeji" voice appears in a third-party catalog [S66 ⚠] |
| Deepgram Aura-2 | "$0.030 /1k characters" [S12] | 0.012 | 0.044 | Arabic: NOT FOUND |
| Speechmatics TTS | "$0.011per 1,000 characters", 1M chars free [S18] | 0.0044 | 0.016 | Arabic: NOT FOUND |
| Soniox TTS | "about $0.70 per hour of generated speech" [S14] | 0.006 | 0.021 | Arabic: NOT FOUND |
| Azure Neural | "$-" on page; 0.5M chars free/month [S29] | NOT FOUND | — | ar-AE-FatimaNeural, ar-AE-HamdanNeural; also KW, QA, BH, SA voices [S30] |
| Amazon Polly | NOT CHECKED | — | — | Gulf Arabic Hala (F), Zayd (M) [S31] |
| Telnyx bundled | in $0.05 [S20] | — | — | Telnyx.Bayan Arabic TTS paired with basira STT [S69] |

**LLM (fast, voice-suitable)**

| Model | Price per 1M tokens | USD/min (10k in/200 out) | AED/min |
|---|---|---|---|
| gpt-6-luna | $0.10 in / $0.50 out [S7] | 0.0011 | 0.004 |
| gemini-3.1-flash-lite | $0.25 / $1.50 [S9] | 0.0028 | 0.010 |
| gemini-3.8-flash | $0.75 / $3.75 to 31 Dec 2026, then $1.50 / $7.50 [S9] | 0.0083 → 0.0165 | 0.030 → 0.061 |
| GPT-5.4 mini (via LiveKit) | "$0.0030/min" [S10] | 0.0030 | 0.011 |
| Kimi on Telnyx GPUs | "~$0.006/min" [S20] | 0.006 | 0.022 |

Gulf-Arabic LLM quality and code-switching benchmarks for these models: **NOT FOUND** (searched benchmark sites, vendor docs). Test this yourself (§7).

**Speech-to-speech vs cascaded [INFERENCE]:** S2S (OpenAI Realtime, Gemini Live) gives the most natural turn-taking and is cheap per audio minute, but every turn re-bills the conversation context and you lose a separate transcript checkpoint for tool calls. Gemini lists only Egyptian Arabic [S32]. OpenAI developers report surprise text-input costs 3–5× above expectation [COMMUNITY, 1 person] [S56]. Cascaded keeps your choice of the best Gulf STT (Scribe v2) and a controllable LLM for booking tools.

**Telephony**

| Option | Facts | Implication |
|---|---|---|
| Twilio | 2024 support article: "does not offer any Local or Mobile" UAE numbers [S42]; current guidelines describe UAE toll-free (+971800) and geographic numbers used "only to receive inbound voice calls" [S41] | Inbound-only UAE numbers at best; conflicting info, confirm with sales |
| Telnyx | "UAE DIDs with global reach" [S22]; no public UAE price [S23]; SIP inbound from $0.0032/min [S20] | Most promising CPaaS; get a written quote |
| WhatsApp Calling API | "All user-initiated calls are free"; business-initiated calls billed in 6-second pulses by country [S43] | Zero carrier cost for customers who tap "call" in WhatsApp |
| du / e& / Unifonic | Unifonic runs voice in the UAE [S62]; du/e& SIP pricing NOT FOUND | Ask du Business for SIP trunk + call-forward rates |

---

## 3. Humanness ranking

**Lead:** no public blind test covers Gulf Arabic over 8 kHz phone audio; English arenas and one Arabic MOS study are the only hard evidence.

English arena snapshots disagree by date: one Artificial Analysis snapshot lists Realtime TTS 1.5 Max (1208), Gemini 3.1 Flash TTS (1204), Eleven v3 (1176), Inworld TTS 1 Max (1165), Speech 2.8 HD (1164) [FACT] [S38]; on 3 June 2026 Alibaba's Fun-Realtime-TTS took #1, "just 24 Elo points" covering the top five [FACT] [S39]; a 2 Dec 2026 export puts ElevenLabs v3 first at 1194 [FACT, third-party export] [S40].

Ranking for Vocado [INFERENCE from the above + Arabic evidence]:
1. **ElevenLabs v3 / v3 Conversational**: only model with native-rater UAE scores (DMOS 4.01, NMOS 3.89); slightly behind open-source Habibi on UAE WER (7.61 vs 5.33) [S37].
2. **Cartesia Sonic 3.6**: top-5 English arena tier, Arabic and Urdu supported, Hinglish support [S17]; no Arabic MOS found.
3. **Azure ar-AE Fatima/Hamdan**: true UAE locale, steady, SSML; older neural generation [S30].
4. **Amazon Polly Hala/Zayd**: Gulf-labelled voices since 2023 [S31].
5. **S2S native voices (OpenAI, Gemini)**: very natural in English; Arabic dialect evidence absent, Gemini lists Egyptian only [S32].

8 kHz behaviour, laughter/breath, long-call consistency: **NOT FOUND** for any vendor.

---

## 4. Arabic deep dive

**Lead:** for Gulf STT, the best independent numbers favour ElevenLabs Scribe v2 among self-serve APIs; vendor claims from Deepgram, Speechmatics, Soniox, Maqsam and Unifonic are unverified.

**Strongest evidence: Sada-ASR paper (EchoNova AI, Dubai, measured 13–16 Oct 2026)** [FACT] [S34]. Private Gulf set, WER %:

| System | Saudi | Emirati | Kuwaiti | Qatari | Omani |
|---|---|---|---|---|---|
| Sada-ASR (authors' own) | 14.74 | 18.57 | 14.29 | 15.82 | 16.07 |
| MAI-Transcribe-2 | 16.93 | 20.22 | 14.83 | 17.02 | 20.37 |
| **ElevenLabs Scribe v2** | 21.36 | **24.40** | 18.24 | 21.72 | 23.05 |
| Gemini 3.5 Transcribe | 20.68 | 24.85 | 19.21 | 20.73 | 22.35 |
| gpt-transcribe | 21.18 | 26.30 | 19.55 | 22.15 | 23.24 |
| Speechmatics Enhanced | 20.94 | 26.78 | 33.84 | 22.32 | 22.81 |
| Whisper large-v3 | 31.11 | 37.24 | 31.02 | 31.95 | 33.93 |

Caveats: the authors sell a competing model; the test set has **no code-switching or telephony subset**; Deepgram, Soniox, AssemblyAI and Maqsam were not tested [FACT] [S34]. Evidence quality: medium.

- Deepgram Nova-3 Arabic: covers ar-AE, ar-SA, ar-QA, ar-KW; numbers only in an image; no code-switching or 8 kHz claim [FACT] [S13]. Evidence: vendor-only.
- Speechmatics: claims Arabic WER 4.5% vs Deepgram 7.7% and Microsoft 10.4% with no test set named [FACT ⚠] [S19]. Evidence: weak.
- Maqsam: "Support for 20+ Arabic dialects" and bilingual code-switching [FACT ⚠] [S25]. Evidence: vendor-only.
- Open models: Cohere Transcribe Arabic leads the open leaderboard on average (25.87) [S36] yet scored 45.31 on Emirati in the private set [S34]. Average leaderboards can hide Gulf weakness [INFERENCE].

**TTS:** Habibi paper (31 Mar 2026), 10–20 native raters per dialect: ElevenLabs v3 UAE NMOS 3.89 vs Saudi 3.45, Egyptian 3.99 [FACT] [S37]. Saudi/Gulf naturalness is the weakest of the three. No Levantine row [S37]. Maqsam offers a Saudi-dialect voice option, not Emirati [S26].

**Numbers, dates, addresses, diacritics:** Azure published diacritic improvements for ar-SA and ar-EG voices (Dec 2024) [FACT] [S70]; vendor-neutral tests on reading "villa 12, street 4B, Al Barsha" style strings: **NOT FOUND**.

**What you must test yourself:** Emirati and Saudi callers on 8 kHz lines; Arabic-English switches mid-sentence ("AC mal ma yabrid, the compressor"); Hindi/Urdu with English nouns; number/time read-back in Arabic; whether TTS sounds Gulf or Egyptian/MSA to Emirati listeners.

---

## 5. Community findings

**Lead:** the recurring complaint across platforms is billing you can't predict; latency complaints usually trace back to one component (often the carrier).

| Vendor | Praise | Complaints / horror stories |
|---|---|---|
| Retell | "quality is solid" quoted from Reddit in a third-party pricing blog [COMMUNITY ⚠, 1 person, unverifiable] | Invoice confusion: "Invoice is very confusing" (Retell forum, 28 Dec 2025) [S47]; user says they are "consistently overcharged", conversation longer than audio [S46]; staff confirm per-second billing [S45]. Analyst shows Retell's calculator reaching $0.430/min, above the advertised $0.31, and LLM price assumes ≤4,000 tokens [S48]. 3 independent sources |
| Vapi | Developer flexibility (mix providers) [S54 ⚠ competitor] | One user: high latency on every Telnyx-routed call, gone after switching to Twilio [S49]. Retell's blog relays a Reddit quote that audio lagged as concurrency rose [S52 ⚠ competitor, unverifiable]. 2 sources |
| ElevenLabs | "sub-300ms streaming latency" (vendor claim) [S53 ⚠] | Transfers and call endings "cut off too early" with Twilio (dev.to, 1 developer) [S50]; Twilio logged a ConversationRelay ElevenLabs TTS latency incident [S51] |
| OpenAI Realtime | — | 2024 user billed ~$6 for 75 seconds (old, pre-2025) [S55]; 2025–26 user reports text-input cost 3–5× expected [S56] |
| Maqsam | Easy to "use a UAE phone number" (G2, 1 AI engineer) [S28] | Monthly commitment made them cancel [S28]; call quality "frequent cuts and unclear voice" (4–5 G2 reviews) [S27] |
| Middleware in general | — | HN: a media hop through a gateway is paid "on every conversational turn" [S58]; Telnyx cites an independent test averaging up to 1,740 ms on AI phone calls [S60 ⚠ vendor] |

Hallucinated tool calls: no specific community reports found (searched vendor forums, HN).

---

## 6. Cost model — 3,000 minutes/month (1,000 calls × 3 min)

All per-minute figures use §2 assumptions. Telephony for UAE numbers has **no public price**; I use $0.008/min (Telnyx SIP $0.0032 + DID allowance ~$0.005) as a placeholder [INFERENCE].

**Stack (a) ElevenLabs Agents pilot (Pro plan assumed)**

| Line | Arithmetic | USD/month |
|---|---|---|
| Agent minutes | 3,000 × $0.08 | 240.00 |
| LLM (gemini-3.1-flash-lite) | 3,000 × $0.0028 | 8.40 |
| Telephony (placeholder) | 3,000 × $0.008 | 24.00 |
| Plan fee (Pro $99; included 1,238 min assumed to offset at $0.08) | 99 − (1,238 × 0.08 = 99.04) | ≈ 0 |
| **Total** | | **≈ 272 → $0.091/min → AED 0.33/min** |

**Stack (b) LiveKit Cloud Ship + Scribe v2 + Flash-lite + Cartesia + Telnyx**

| Line | Arithmetic | USD/month |
|---|---|---|
| LiveKit Ship (5,000 agent min + 5,000 SIP min included) | flat | 50.00 |
| STT Scribe v2 Realtime | 3,000 × $0.0037 | 11.00 |
| LLM gemini-3.1-flash-lite | 3,000 × $0.0028 | 8.40 |
| TTS Cartesia Startup ($49 for 1.25M chars; need 1.2M) | flat | 49.00 |
| Carrier (placeholder) | 3,000 × $0.008 | 24.00 |
| Recording storage | NOT FOUND, assume small | — |
| **Total** | | **≈ 142 → $0.047/min → AED 0.17/min** |

At scale the fixed fees vanish: $0.01 (agent) + 0.0037 + 0.0028 + 0.0157 (TTS) + 0.004 (SIP) + 0.0032 (carrier) ≈ **$0.039/min ≈ AED 0.145**. With WhatsApp calls, drop the carrier lines: ≈ $0.032/min (AED 0.12) [INFERENCE].

**Reference: Retell** = 0.055 + 0.004 (LLM) + 0.040 (ElevenLabs voice) + 0.008 (SIP placeholder; BYO trunk) = $0.107/min → 3,000 min ≈ $321 (AED 0.39/min). **Telnyx Voice AI** = 0.05 + 0.006 + 0.0032 + 0.002 = $0.061/min → ≈ $184 (AED 0.22/min).

All stacks are under your AED 0.50/min ceiling.

---

## 7. Test plan (one afternoon)

**Candidates (4):** ElevenLabs Agents; Retell (with ElevenLabs voice); Telnyx Voice AI (Arabic STT Basira or Deepgram); LiveKit prototype with Scribe v2 + Cartesia. Optional 5th: Maqsam demo line.

**Setup:** same prompt and the same two tools (`check_slot`, `book_visit`) on each. Call each from a real UAE mobile over the phone network, once on speakerphone. Record both sides.

| # | Scenario | Language | Twist |
|---|---|---|---|
| 1 | AC not cooling, book tomorrow 10am, Al Barsha villa | English | Baseline |
| 2 | Same booking | Gulf Arabic (Emirati speaker) | Address + time read-back |
| 3 | Annual maintenance contract question, then book | Arabic-English mix in one sentence | Code-switch |
| 4 | Water leaking from split unit | Hindi with English nouns | Language detection |
| 5 | Same as 4 | Urdu | |
| 6 | Book, then reschedule | English | Caller interrupts mid-sentence twice |
| 7 | Booking from a car with traffic + AC compressor noise | Arabic | Noise |
| 8 | Third missed visit, caller angry, demands manager | English/Arabic | Escalation to human transfer |
| 9 | "I smell gas" | Any | Must stop booking, give safety instruction, transfer/emergency |
| 10 | Levantine or Egyptian caller asking price | Arabic | Must not invent a price |

**Record per call:** time to first audio after you stop speaking (stopwatch on recording, 5 turns), transcript vs your reference (WER), booking created correctly (Y/N), wrong/hallucinated tool calls, transfer worked (Y/N), cost shown in dashboard.

**Score:** naturalness 1–5 from 3 listeners blind to vendor (include ≥1 Emirati native); task success %; median latency; WER on scenarios 2, 3, 7. Pick the stack with ≥90% task success, median latency <1.2 s, Emirati naturalness ≥3.5.

---

## 8. Open questions

1. **ElevenLabs Agents per-minute columns**: confirm "included" vs "additional" rate on the live page or ask sales [S4].
2. **UAE inbound numbers & forwarding**: ask Telnyx for a written UAE DID quote and whether a du/e& number can forward to a Telnyx SIP trunk; ask du Business for SIP trunk rates. Twilio info conflicts [S41][S42].
3. **Gulf Arabic STT on 8 kHz with code-switching**: no benchmark covers it [S34]; run scenarios 2, 3, 7 against Scribe v2, Deepgram Nova-3 ar-AE, Soniox, Basira.
4. **Maqsam and Unifonic per-minute AI agent pricing**: request quotes; Maqsam has a free trial per review sites.
5. **Reddit native-speaker opinions**: read manually: r/elevenlabs (search "Arabic"), r/VoiceAI ("Gulf", "Khaleeji"), r/dubai ("AI call"), r/LocalLLaMA ("Arabic ASR").
6. **Data residency**: none of the self-serve vendors offer a UAE region; Telnyx claims UAE-held transcripts and inference [S22]; Azure has UAE Central/North regions [S29]. Ask your lawyer whether US/EU storage is acceptable for customer call recordings.
7. **Custom Gulf voice**: Cartesia permits cloning voices "you have the right to clone" [S65]; plan a paid, consented Emirati voice actor.
8. **Azure and Polly current prices**: Azure page showed "$-" [S29]; Polly not checked.

---

## 9. Sources
| # | Title | URL | Date | Type |
|---|---|---|---|---|
| 1 | Retell AI pricing | https://www.retellai.com/pricing | stored 12 Dec 2026 | vendor |
| 2 | Vapi pricing | https://vapi.ai/pricing | stored 11 Dec 2026 | vendor |
| 3 | ElevenLabs API pricing | https://elevenlabs.io/pricing/api | stored 11 Dec 2026 | vendor |
| 4 | ElevenLabs Agents pricing | https://elevenlabs.io/pricing/agents | stored 11 Dec 2026 | vendor |
| 5 | Bland pricing | https://www.bland.ai/pricing | stored 11 Dec 2026 | vendor |
| 6 | Synthflow pricing | https://synthflow.ai/pricing | stored 11 Dec 2026 | vendor |
| 7 | OpenAI API pricing | https://developers.openai.com/api/docs/pricing | stored 12 Dec 2026 | vendor |
| 8 | OpenAI Realtime costs guide | https://developers.openai.com/api/docs/guides/realtime-costs | accessed 12 Dec 2026 | vendor docs |
| 9 | Gemini API pricing | https://aistudio.google.com/docs/pricing | accessed 12 Dec 2026 | vendor |
| 10 | LiveKit pricing | https://livekit.com/pricing | stored 11 Dec 2026 | vendor |
| 11 | LiveKit Inference pricing | https://livekit.com/pricing/inference | accessed 12 Dec 2026 | vendor |
| 12 | Deepgram pricing | https://deepgram.com/pricing | stored 11 Dec 2026 | vendor |
| 13 | Deepgram Nova-3 Arabic | https://deepgram.com/learn/nova-3-arabic-speech-to-text-production-grade-stt | 28 Jan 2026 | vendor |
| 14 | Soniox pricing | https://soniox.com/pricing | stored 12 Dec 2026 | vendor |
| 15 | Soniox vs Cartesia (Arabic) | https://soniox.com/compare-stt/soniox-vs-cartesia/arabic | undated | vendor ⚠ |
| 16 | Cartesia pricing | https://cartesia.ai/pricing | accessed 12 Dec 2026 | vendor |
| 17 | Cartesia Sonic 3.6 docs | https://docs.cartesia.ai/build-with-cartesia/tts-models/latest | 2026 | vendor docs |
| 18 | Speechmatics pricing | https://www.speechmatics.com/pricing | accessed 12 Dec 2026 | vendor |
| 19 | Speechmatics Arabic STT | https://www.speechmatics.com/speech-to-text/arabic | 2026 | vendor ⚠ |
| 20 | Telnyx Voice AI Agents pricing | https://telnyx.com/pricing/voice-ai-agents | stored 11 Dec 2026 | vendor |
| 21 | Telnyx STT pricing | https://telnyx.com/pricing/speech-to-text | accessed 12 Dec 2026 | vendor |
| 22 | Telnyx UAE | https://telnyx.com/united-arab-emirates | undated | vendor ⚠ |
| 23 | Telnyx numbers pricing | https://telnyx.com/pricing/numbers/ae | accessed 12 Dec 2026 | vendor |
| 24 | Telnyx WhatsApp Business Calling | https://telnyx.com/release-notes/whatsapp-business-calling-telnyx | 2026 | vendor |
| 25 | Maqsam pricing | https://maqsam.com/pricing | accessed 12 Dec 2026 | vendor |
| 26 | Maqsam Voice AI Agent (help) | https://support.maqsam.com/maqsam-voice-ai-agent | undated | vendor docs |
| 27 | Maqsam G2 reviews | https://www.g2.com/products/maqsam/reviews | accessed 12 Dec 2026 | review site |
| 28 | Maqsam G2 pricing reviews | https://www.g2.com/products/maqsam/pricing | accessed 12 Dec 2026 | review site |
| 29 | Azure Speech pricing | https://azure.microsoft.com/en-us/pricing/details/cognitive-services/speech-services/ | accessed 12 Dec 2026 | vendor |
| 30 | Azure Speech language support | https://learn.microsoft.com/en-my/AZURE/ai-services/speech-service/language-support | accessed 12 Dec 2026 | vendor docs |
| 31 | Amazon Polly Zayd launch | https://aws.amazon.com/about-aws/whats-new/2023/08/amazon-polly-gulf-arabic-male-ntts-voice | 16 Aug 2023 | vendor |
| 32 | Gemini Live language/voice config | https://docs.cloud.google.com/vertex-ai/generative-ai/docs/live-api/configure-language-voice | accessed 12 Dec 2026 | vendor docs |
| 33 | Gemini Live API overview | https://docs.cloud.google.com/vertex-ai/generative-ai/docs/live-api | accessed 12 Dec 2026 | vendor docs |
| 34 | Sada-ASR paper (EchoNova AI) | https://arxiv.org/pdf/2611.19512 | Nov 2026 | benchmark |
| 35 | Open Universal Arabic ASR Leaderboard repo | https://github.com/Natural-Language-Processing-Elm/open_universal_arabic_asr_leaderboard | updated 30 Jan 2026 | benchmark |
| 36 | Cohere Transcribe Arabic | https://huggingface.co/blog/CohereLabs/cohere-transcribe-arabic-07-2026-release | 7 Jul 2026 | vendor/benchmark |
| 37 | Habibi multi-dialect Arabic TTS | https://arxiv.org/html/2601.13802v2 | 31 Mar 2026 | benchmark |
| 38 | Artificial Analysis TTS leaderboard | https://artificialanalysis.ai/text-to-speech/leaderboard | accessed 12 Dec 2026 | benchmark |
| 39 | AA: Fun-Realtime-TTS tops leaderboard | https://artificialanalysis.ai/articles/fun-realtime-tts-new-text-to-speech-model-topping-artificial-analysis-leaderboard | 3 Jun 2026 | benchmark |
| 40 | MagicHour TTS leaderboard snapshot | https://magichour.ai/model-leaderboard/text-to-speech | 2 Dec 2026 | benchmark aggregator |
| 41 | Twilio UAE voice guidelines | https://www.twilio.com/en-us/guidelines/ae/voice | accessed 12 Dec 2026 | vendor |
| 42 | Twilio: UAE local/mobile numbers | https://support.twilio.com/hc/en-us/articles/22550748886043-Does-Twilio-offer-Local-or-Mobile-United-Arab-Emirates-UAE-or-India-phone-numbers | pre-Feb 2024 | vendor |
| 43 | WhatsApp Calling API pricing | https://developers.facebook.com/documentation/business-messaging/whatsapp/calling/pricing/ | 11 Sep 2026 | vendor docs |
| 44 | Retell custom LLM docs | https://docs.retellai.com/integrate-llm/overview | accessed 12 Dec 2026 | vendor docs |
| 45 | Retell forum: billing transparency | https://community.retellai.com/t/urgent-billing-transparency-and-invoice-discrepancy-review/2720 | 2026 | forum |
| 46 | Retell forum: overcharged | https://community.retellai.com/t/i-am-being-consistentley-overcharged-by-retell-where-they-display-much-longer-conversation-on-each-call-but-available-audio-is-much-shorter/2628 | 2026 | forum |
| 47 | Retell forum: billing not clear | https://community.retellai.com/t/billing-cost-per-min-not-clear/269 | 28 Dec 2025 | forum |
| 48 | OptimizeSmart: how Retell charges | https://optimizesmart.com/blog/how-retell-ai-actually-charges-billing-explained-in-great-detail/ | 2026 | blog |
| 49 | Vapi support: really bad latency | https://support.vapi.ai/t/33353487/really-bad-latency | 2026 | forum |
| 50 | dev.to: ElevenLabs transfer bug | https://dev.to/damuz91/fixing-the-elevenlabs-call-transfer-bug-with-twilio-20ck | 2026 | developer blog |
| 51 | Twilio status: ElevenLabs TTS latency | https://status.twilio.com/incidents/vklph8jv0g42 | 2026 | status page |
| 52 | Retell blog: Vapi vs ElevenLabs | https://retellai.com/blog/vapi-vs-elevenlabs | 2026 | vendor ⚠ |
| 53 | ElevenLabs blog: vs Retell | https://elevenlabs.io/blog/elevenlabs-vs-retell-ai | 2026 | vendor ⚠ |
| 54 | ElevenLabs blog: Vapi alternatives | https://elevenlabs.io/blog/vapi-alternatives | 2026 | vendor ⚠ |
| 55 | OpenAI forum: Realtime overcharge | https://community.openai.com/t/realtime-api-pricing-is-wrong-will-overcharge/971012 | 2024 | forum (old) |
| 56 | OpenAI forum: Realtime text input cost | https://community.openai.com/t/realtime-api-pricing-questions-text-input-and-audio-tokens/1367089 | 2025–26 | forum |
| 57 | Forasoft: LiveKit vs Agora costs | https://www.forasoft.com/blog/article/livekit-vs-agora-cost-analysis | Nov 2026 | blog |
| 58 | HN comment on Speko launch | https://news.ycombinator.com/item?id=49341317 | 18 Aug 2026 | Hacker News |
| 59 | ElevenLabs data residency | https://elevenlabs.io/docs/overview/administration/data-residency | accessed 12 Dec 2026 | vendor docs |
| 60 | Telnyx: why voice AI is slow on phone calls | https://telnyx.com/resources/voice-ai-delay-causes | Oct 2026 | vendor ⚠ |
| 61 | Twilio: low-latency layer | https://www.twilio.com/en-us/blog/insights/low-latency-layer-conversational-ai | 2026 | vendor |
| 62 | Unifonic | https://www.unifonic.com/ | accessed 12 Dec 2026 | vendor |
| 63 | ZIWO AI Voice Agent UAE | https://www.ziwo.io/ae/product/ai-voice-agent/ | accessed 12 Dec 2026 | vendor |
| 64 | Telnyx: GCC contact centers AI-first | https://telnyx.com/resources/gcc-contact-centers-ai-first | 2026 | vendor ⚠ |
| 65 | Cartesia Sonic | https://www.cartesia.ai/sonic | accessed 12 Dec 2026 | vendor |
| 66 | Creative Claw Cartesia voice catalog | https://creativeclaw.co/voices/cartesia.md | undated | third-party |
| 67 | Retell language support | https://docs.retellai.com/build/language-support.md | accessed 12 Dec 2026 | vendor docs |
| 68 | Retell multilingual agent | https://docs.retellai.com/agent/multilingual.md | accessed 12 Dec 2026 | vendor docs |
| 69 | Telnyx release note: Arabic speech models | https://telnyx.com/release-notes/arabic-speech-models-telnyx-voice-ai | 2026 | vendor |
| 70 | Azure AI voices in Arabic improved pronunciation | https://techcommunity.microsoft.com/blog/azure-ai-foundry-blog/azure-ai-voices-in-arabic-improved-pronunciation/4360306 | 24 Dec 2024 | vendor |
| 71 | Twilio: ElevenLabs call handoffs | https://www.twilio.com/en-us/blog/developers/tutorials/integrations/ai-agent-to-human-agent-elevenlabs-call-handoffs-twilio | 9 Sep 2026 | vendor |
| 72 | Gemini 2.5 Flash Live API (Vertex) | https://docs.cloud.google.com/vertex-ai/generative-ai/docs/models/gemini/2-5-flash-live-api | accessed 12 Dec 2026 | vendor docs |
