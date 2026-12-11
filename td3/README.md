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
| `analysis.md`, `calcul-analyse-c.py` | Pair C | Conditional tipping points, Wilson intervals and sensitivity scenarios |
| `calcul-cas-modifie.py` | Integration | Reuses the same vote/routing contracts with 120B withdrawn |
| `modified-case-table.csv`, `modified-case-cost-calculation.csv` | Integration | Second six-configuration table and per-attempt evidence; baseline retained separately |
| `modified-case.md` | Integration | New decision at the same E/A, six line-by-line changes and cost difference |
| `slide3-sources.md` | Pair B | Each displayed figure linked to its calculation, traces and prices |
| `review-A.md`, `review-B.md`, `review-C.md` | Technical review | Actual recomputations, findings and fixes; human validation status stated honestly |
| `../reports/td3.md` | Subgroup | Consolidated session report and limitations |

## Rebuild from Repository Root

```powershell
python td3/calcul-couts-a.py
python td3/calcul-resultats-b.py --costs td3/configuration-comparison.csv --report td3/decision.md
python td3/calcul-resultats-b.py --diagnostic-c19
python td3/calcul-analyse-c.py
python td3/calcul-cas-modifie.py --report td3/modified-case.md
```

Python 3 and its standard library are sufficient. These are local calculations; no API key or provider request is needed. A prints/rebuilds the baseline CSVs; B rebuilds the decision and exposes the C19 SQL diagnostic; C prints the threshold/uncertainty JSON; the last command creates the two modified-case CSVs and decision report. The supplied day files are read, never overwritten. On systems where the command is `python3`, substitute it for `python`.

## Cost and scope conventions

- The baseline selects the primary Dots batch in `td1/raw-traces/traces-E.csv`, retaining all relevant attempts; the extra Dots run remains archived but is not mixed into this batch.
- Successful executions with wrong numbers still consume tokens. Proven pre-answer HTTP 429/404 refusals count as attempts with zero API cost. Missing counters or unknown execution status remain unknown.
- Coverage is **costed attempts / attempts with known usage**, not accuracy. The whole cost remains N/A when an answered route lacks an exact-model paid comparator; show only the explicitly labelled known subtotal.
- API-equivalent cost and actual spend are separate. A missing Groq `cost_native` plus a generic Free-plan documentation link does not prove that the account paid zero. Those actual-spend aggregates are N/A. Explicit native zeros on the supplied OpenRouter rows remain zero; this does not establish a paid-route equivalent.
- The old quorum and routing contain real TD1 observations. The day-model row is replay; the new quorum is real + replay. The modified case is a counterfactual recomputation, including prescribed unmeasured fallback calls if the retained routing policy requires them.
- E = 200 USD/error and A = 2 USD/abstention are adopted educational assumptions from Lecture 3, slide 31. They are held fixed in both situations. The simulator's fictional cash/allocation fields are not API price measurements.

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
- **Actual spend:** `N/A` for this call: `cost_native` is empty. The earlier Free-plan assertion, citing the billing FAQ on `2026-10-05`, is not an account invoice or proof of the plan used by this call. It does not change the API-equivalent calculation above.

## Retained checkpoints and submission

Commit `31d5aaae27ccfa79a8548646be4b9d3e8448884a` preserves the group's earlier baseline, before this finalization and before the added modified-case deliverables. Subsequent technical review files identify the version actually checked. No later commit is described as having been pushed at the historical 15:30 classroom checkpoint.

The [review of B by Malo Gervaise and Damien Catau](review-A.md), [review of C by Ilias Hormatallah](review-B.md) and [review of A by Benoit Payet and Maximilien Studer](review-C.md) record the confirmed review cycle and the group's approval of the TD3 work, as reported by Ilias Hormatallah. Each file retains the computational verification, findings, fixes and commits before and after the technical review. Acceptance of the results is distinguished from the execution method of the computational checks. For submission, publish the final commit and record its full hash and report URL in Moodle. See [the consolidated report](../reports/td3.md).
