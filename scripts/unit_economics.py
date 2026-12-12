"""Unit economics for the Vocado tiers. Edit the INPUTS, run: python scripts/unit_economics.py

Voice stack costs: docs/research/voice-comparison-2026-12-12.md section 6 (3,000 min/month, list prices, 11-12 Dec 2026;
UAE telephony is a $0.008/min placeholder there because no public UAE number price exists).
NOT RESEARCHED: Twilio's own voice minute, <Gather> speech recognition and Polly prices, which the current Twilio
bridge uses. Check twilio.com/pricing for the country of the number and add a row.

Other sources (docs/research/teardown-2026-12-12.md):
- WhatsApp UAE from 1 Oct 2026: utility US$0.0157, marketing US$0.0576 per message; service replies free for the
  first 1,000 per number per month [REPORTED by a BSP, S59; conflicting older figure exists]. Verify with Meta before launch.
- CSR salary AED 3,322/month (Indeed, research doc).
Tier prices are PROPOSALS to test in pilots. Everything marked ASSUMPTION needs a real number.
"""
USD_AED = 3.6725  # fixed peg

# --- INPUTS -------------------------------------------------------------------------------------------
STACKS_USD_PER_MIN = {  # all-in per conversation minute, from the voice comparison's cost model
    "LiveKit + Scribe + Cartesia, at scale": 0.039,
    "LiveKit + Scribe + Cartesia, pilot":    0.047,
    "Telnyx Voice AI":                       0.061,
    "ElevenLabs Agents":                     0.091,
    "Retell + ElevenLabs voice":             0.107,
    "Retell worst case (calculator $0.43)":  0.43,   # analyst found Retell's calculator above the advertised $0.31 (voice research S48)
}
WA_UTILITY_USD = 0.0157                                    # per template message (job card, confirmation)
WA_MARKETING_USD = 0.0576                                  # per marketing template (AMC renewal), only with consent
UTILITY_MSGS_PER_JOB = 2                                   # technician job card + customer confirmation
FIXED_PER_CUSTOMER_AED = 60                                # ASSUMPTION: hosting, monitoring, number rental, support time
CSR_MONTHLY_AED = 3322
TIERS = {  # price AED/month, included minutes, ASSUMED booked jobs and AMC marketing messages per month
    "after_hours": {"price": 1500, "minutes": 800, "jobs": 40, "amc_msgs": 0},
    "full_desk":   {"price": 2900, "minutes": 3000, "jobs": 150, "amc_msgs": 100},
    "season":      {"price": 3900, "minutes": 5000, "jobs": 250, "amc_msgs": 200},
}


def cost(t, per_min_usd):
    voice = t["minutes"] * per_min_usd * USD_AED
    wa = (t["jobs"] * UTILITY_MSGS_PER_JOB * WA_UTILITY_USD + t["amc_msgs"] * WA_MARKETING_USD) * USD_AED
    return voice, wa, voice + wa + FIXED_PER_CUSTOMER_AED


def table(label, per_min_usd):
    print(f"{label}  ({per_min_usd * USD_AED:.2f} AED/min)")
    print(f"{'tier':<12}{'price':>7}{'min':>7}{'voice':>8}{'WhatsApp':>10}{'total':>8}{'gross':>8}{'margin':>8}{'vs CSR':>8}")
    for n, t in TIERS.items():
        v, w, c = cost(t, per_min_usd)
        g = t["price"] - c
        print(f"{n:<12}{t['price']:>7,}{t['minutes']:>7,}{v:>8,.0f}{w:>10,.0f}{c:>8,.0f}{g:>8,.0f}{g / t['price']:>8.0%}{t['price'] / CSR_MONTHLY_AED:>8.0%}")
    print()


def main():
    print("Full-desk tier (AED 2,900, 3,000 min) by voice stack")
    print(f"{'stack':<40}{'AED/min':>8}{'cost AED':>10}{'margin':>8}")
    for name, pm in STACKS_USD_PER_MIN.items():
        _, _, c = cost(TIERS["full_desk"], pm)
        print(f"{name:<40}{pm * USD_AED:>8.2f}{c:>10,.0f}{(TIERS['full_desk']['price'] - c) / TIERS['full_desk']['price']:>8.0%}")
    print()
    table("Pilot pick: ElevenLabs Agents", STACKS_USD_PER_MIN["ElevenLabs Agents"])
    table("Scale pick: LiveKit stack", STACKS_USD_PER_MIN["LiveKit + Scribe + Cartesia, at scale"])
    print("Concurrency: Retell includes 20 concurrent calls; each extra is $8/month (AED 29). Peak summer evenings for one firm rarely need 20.")
    price = TIERS["full_desk"]["price"]
    print(f"Customer ROI: the full desk ({price:,} AED) pays for itself with ~{price / 280:.0f} extra jobs a month at AED 280, or ~{price / 150:.0f} at the AED 150 repair starting price.")
    print("Overage at AED 0.90/min is 2.7x to 6x the cost of the recommended stacks.")
    print("Avoid open-ended per-minute platforms without a cap: the Retell worst case loses money on every tier.")


if __name__ == "__main__":
    main()
