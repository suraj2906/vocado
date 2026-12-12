# Pricing and unit economics

Run `python scripts/unit_economics.py` to regenerate. **Tier prices are proposals to test in pilots, not validated.**
Inputs and sources are listed at the top of the script; source tags refer to `research/teardown-2026-12-12.md`.

## What the research says about price

- Avoca publishes no price. Third-party estimates of $1,000-3,500/month (AED 3,700-12,900) are unsourced and come partly from competitors [S18][S19][S20]. One reviewer's implied ARPU is about $830/month (about AED 3,050) [S18].
- Those numbers assume US CSR wages. No Dubai benchmark was found [section 6], so your pilots have to set the price.
- Per-call alternative to compare against: Smith.ai "$2.75-3.25/call" [S62].
- Fastyr's model: a flat plan with usage credits that **pause at the cap** unless overage is enabled [S29]. Worth copying as a safety valve for owners who fear surprise bills.

## Margins (full-desk tier, AED 2,900/month, 3,000 minutes)

| Voice stack | AED/min | Gross margin |
|---|---|---|
| Retell low ($0.07/min) [S42] | 0.26 | 70% |
| Retell mid ($0.125/min, earlier example) | 0.46 | 49% |
| Retell high ($0.31/min) [S42] | 1.14 | **-21% (loss)** |
| Self-hosted (assumption, $0.06/min) | 0.22 | 74% |

WhatsApp adds little: about AED 38/month at 150 jobs (two utility messages each at $0.0157) plus 100 AMC marketing messages at $0.0576 [S59, reported]. Service replies are free for the first 1,000 per number per month [S59][S60].

**The voice stack decides viability.** Choose a configuration at or below about $0.125/min all-in, or raise prices. The voice comparison research should settle this before you quote any customer.

## Proposed tiers (unchanged, to test)

| Tier | AED/month | Minutes | Notes |
|---|---|---|---|
| After-hours | 1,500 | 800 | The pilot converts into this |
| Full desk | 2,900 | 3,000 | Below one CSR salary (AED 3,322) |
| Season (May-Sep) | 3,900 | 5,000 | More than a CSR salary; expect pushback. May be better as overage |

- Overage: decide after the voice stack is chosen. AED 0.90/min sits below the Retell high-end cost.
- Optional cap: pause the AI and fall back to forwarding at the included minutes, Fastyr-style, if owners fear bills.

## Pilot-to-paid rule

Free for 14 days on after-hours and overflow only. Convert when the report shows at least AED 3,000 of after-hours bookings, the price of the full desk. Kill criterion: fewer than 3 of 5 pilots reach that number means the problem or the pitch is wrong, so do not scale.
