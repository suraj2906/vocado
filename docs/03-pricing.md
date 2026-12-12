# Pricing and unit economics

Run `python scripts/unit_economics.py` to regenerate. **Tier prices are proposals to test in pilots, not validated.**
Sourced inputs: Retell about $0.125/min all-in (about AED 0.46), CSR AED 3,322/month. Everything else is an assumption flagged in the script.

| Tier | Price AED/mo | Included minutes | Gross margin, hosted stack | Gross margin, self-hosted (assumed) |
|---|---|---|---|---|
| After-hours | 1,500 | 800 | 72% | 84% |
| Full desk | 2,900 | 3,000 | 50% | 75% |
| Season (May-Sep) | 3,900 | 5,000 | 40% | 70% |

- Overage: AED 0.90 per extra minute (about 2x hosted cost).
- WhatsApp conversation fees are **not** in the margins: the script sets them to 0 until real Meta pricing for the UAE is checked.
- The Season tier costs more than a CSR salary (117%). Expect pushback; test whether owners value 24/7 plus peak overflow, or drop it and use overage.

## Customer ROI line for sales

The full desk pays for itself with about 10 extra booked jobs a month at AED 280 average job value (about 19 at the AED 150 repair starting price). The free pilot's missed-call report supplies the owner's own number, which beats any benchmark.

## Pilot-to-paid rule

Free for 14 days on after-hours and overflow only. Convert when the report shows at least AED 3,000 of after-hours bookings, which is the price of the full desk. Kill criterion for you: fewer than 3 of 5 pilots reaching that number means the problem or the pitch is wrong, so do not scale.
