# TD 3 — Quantifying and Deciding

## Files in `td3/`

| File | Owner | Role |
|---|---|---|
| `day-prices.csv` | Data of the day | Dated prices of the paid routes (`2026-12-02` updates for `gpt-oss-120b` and `gpt-oss-20b`) |
| `traces-day-model.csv`, `traces-day-model.jsonl` | Data of the day | 20 replayed trace lines of `inclusionai/ling-3.0-flash-sante:free` |
| `modified-case-en.md` | Data of the day | Modified case specification (`openai/gpt-oss-120b` withdrawn, HTTP 404) |
| `calcul-couts-a.py` | Pair A | Computes `cost-calculation.csv` and `configuration-comparison.csv` from traces and `day-prices.csv` |
| `cost-calculation.csv` | Pair A | Per-attempt token, price, and API-equivalent cost breakdown |
| `configuration-comparison.csv` | Pair A | 6-configuration summary table (calls, tokens, coverage, API-equivalent, real spend, outcomes) |
| `calcul-resultats-b.py` | Pair B | Reproduces outcomes on `C01`–`C20`, applies use-case costs, and builds `decision.md` |
| `decision.md` | Pair B | Use-case decision report (`customer`, $E = 200$ USD, $A = 2$ USD) |
| `slides-b.pptx` | Pair B | Three-slide presentation |

## Rebuild from Repository Root

```bash
python3 td3/calcul-couts-a.py
python3 td3/calcul-resultats-b.py --costs td3/configuration-comparison.csv --report td3/decision.md
```

## Hand Calculation of One Call (Pair A)

- **Question:** `C01`
- **Model:** `groq:openai/gpt-oss-120b`
- **Trace line:** `kit-td1/traces-td1.csv:L663`
- **Tokens:** `tokens_prompt = 638`, `tokens_completion = 101` (on Groq routes, `tokens_reasoning` is already included inside `tokens_completion`, so output tokens are counted once: `101`)
- **Day prices (`td3/day-prices.csv`, `2026-12-02`, Groq Developer, `https://console.groq.com/docs/models`):**
  - Input: `0.33` USD excl. tax per 1,000,000 tokens
  - Output: `0.71` USD excl. tax per 1,000,000 tokens
- **API-equivalent cost:**
  ```
  (638 * 0.33 + 101 * 0.71) / 1,000,000
  = (210.54 + 71.71) / 1,000,000
  = 282.25 / 1,000,000
  = 0.00028225 USD excl. tax
  ```
- **Real spend:** `0` USD excl. tax (`cost_native` empty; Groq Free plan verified at `https://console.groq.com/docs/billing-faqs`, checked `2026-10-05`).
