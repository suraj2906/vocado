"""Unit economics for the Vocado tiers. Edit the INPUTS, run: python scripts/unit_economics.py

Sourced inputs (from the research doc): Retell about USD 0.125/min all-in; CSR salary AED 3,322/month (Indeed, Jul 2026).
Everything else is an ASSUMPTION to be replaced with real quotes before pricing is finalised.
"""
USD_AED = 3.6725  # fixed peg

# --- INPUTS -------------------------------------------------------------------------------------------
COST_PER_MIN_USD = 0.125          # voice stack all-in on a hosted platform (research doc example)
WHATSAPP_COST_PER_CHAT_AED = 0.0  # ASSUMPTION: verify Meta conversation pricing for UAE before launch
WA_CHATS_PER_MONTH = {"after_hours": 150, "full_desk": 400, "season": 700}
FIXED_PER_CUSTOMER_AED = 60       # ASSUMPTION: hosting, monitoring, number rental, support time
CSR_MONTHLY_AED = 3322            # salary only; excludes visa, housing, shift cover
TIERS = {                         # PROPOSAL to test in pilots, not validated prices
    "after_hours": {"price": 1500, "minutes": 800},
    "full_desk":   {"price": 2900, "minutes": 3000},
    "season":      {"price": 3900, "minutes": 5000},
}
SELF_HOSTED_COST_PER_MIN_USD = 0.06  # ASSUMPTION for a LiveKit/Pipecat stack at scale


def row(name, t, per_min_usd):
    voice = t["minutes"] * per_min_usd * USD_AED
    wa = WA_CHATS_PER_MONTH[name] * WHATSAPP_COST_PER_CHAT_AED
    cost = voice + wa + FIXED_PER_CUSTOMER_AED
    gm = t["price"] - cost
    return voice, cost, gm, gm / t["price"], t["price"] / CSR_MONTHLY_AED


def main():
    print(f"AED per voice minute (hosted): {COST_PER_MIN_USD * USD_AED:.2f}   (self-hosted assumption: {SELF_HOSTED_COST_PER_MIN_USD * USD_AED:.2f})\n")
    for label, pm in (("HOSTED (Retell-style)", COST_PER_MIN_USD), ("SELF-HOSTED (assumption)", SELF_HOSTED_COST_PER_MIN_USD)):
        print(label)
        print(f"{'tier':<12}{'price':>8}{'minutes':>9}{'voice':>9}{'total cost':>12}{'gross AED':>11}{'margin':>8}{'price/CSR':>11}")
        for n, t in TIERS.items():
            v, c, g, m, r = row(n, t, pm)
            print(f"{n:<12}{t['price']:>8,}{t['minutes']:>9,}{v:>9,.0f}{c:>12,.0f}{g:>11,.0f}{m:>8.0%}{r:>10.0%}")
        print()
    price = TIERS["full_desk"]["price"]
    jobs_needed = price / 150
    print(f"Customer ROI check: the full-desk tier ({price:,} AED) pays for itself with ~{jobs_needed:.0f} extra jobs a month at AED 150 each (repair starting price), "
          f"or ~{price / 280:.0f} at the AED 280 average job value used in the demo seed.")
    print("Overage: charge AED 0.90 per extra minute (about 2x hosted cost) unless pilots show a better number.")


if __name__ == "__main__":
    main()
