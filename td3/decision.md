# TD 3 - Pair B: outcomes and decision

**Status: preparation in progress. This is not a final recommendation.**
The use case and its error/abstention costs have been selected. Day-model data, dated prices, Pair A's cost table and Pair C's analysis must be available before finalisation.

## Reproduce the results

From the repository root:

```powershell
python td3/calcul-resultats-b.py
python td3/calcul-resultats-b.py --case C02
python td3/calcul-resultats-b.py --report td3/decision.md
```

The first command prints all outcomes and source lines as JSON. The second prints the evidence for one question. The third rebuilds this report.
By default these commands use the group's chosen scenario: customer-facing figure, 200 USD per error and 2 USD per abstention, sourced to Lecture 3, slide 31.
Optional inputs: `--use-case internal|customer|payout`, `--error-cost USD`, `--abstention-cost USD`, `--cost-origin TEXT`, `--costs td3/configuration-comparison.csv`. Changing the scenario or these amounts requires an explicit `--cost-origin`. The simulator's fictional prices are not input costs.

## Sources and counting rule

- [Retained traces](../kit-td1/traces-td1.csv): last real CSV row per provider/model/question, as in Pair A's workshop. This keeps the primary Dots batch and Qwen's retries.
- [Independent references](../kit-td1/reference-td1.csv), compared only after the decision.
- [Pair A's vote](../kit-td1/skeleton-multi-llm-en.py) and [workshop panels](../kit-td1/atelier-vote.py).
- [Routing policy implementation](../kit-td1/atelier-routage.py). Required quorum checks are applied; the first model's answer alone is not the final routing outcome.
- The optional `td3/traces-day-model.csv` is read as replay evidence without changing the original file. A missing day file is pending evidence, not twenty abstentions.

## Configuration outcomes on the twenty questions

| ID for Pair A | Configuration | Nature | Correct | Incorrect | No answer |
|---|---|---|---:|---:|---:|
| gpt20b-alone | GPT-OSS 20B alone | real | 17 of 20 | 3 of 20 | 0 of 20 |
| gpt120b-alone | GPT-OSS 120B alone | real | 19 of 20 | 1 of 20 | 0 of 20 |
| day-model-alone | Day model alone | replay | 18 of 20 | 2 of 20 | 0 of 20 |
| quorum-td2-2of3 | TD2 quorum: 120B / Cohere / Qwen | real | 16 of 20 | 0 of 20 | 4 of 20 |
| quorum-day-2of3 | Day quorum: 120B / 20B / day model | real + replay | 19 of 20 | 1 of 20 | 0 of 20 |
| routing-td2 | Routing / customer | real | 15 of 20 | 0 of 20 | 5 of 20 |

Every completed row sums to 20. These are the six required configurations. Pending rows have no computed outcome.

### Routing for the selected use case

| Usage | Correct | Incorrect | No answer | Scope |
|---|---:|---:|---:|---|
| customer | 15 of 20 | 0 of 20 | 5 of 20 | Required quorum applied |

Routing reuses an initial answer if its model belongs to the checking panel. An extra initial model outside that panel is still a call to count for Pair A. The baseline uses the simulator's declared available primary routes; an unavailable quorum member remains in its denominator.

### Exact cases to verify

- **GPT-OSS 20B alone**: wrong answers: C02, C08, C11; no answer: none.
- **GPT-OSS 120B alone**: wrong answers: C19; no answer: none.
- **TD2 quorum: 120B / Cohere / Qwen**: wrong answers: none; no answer: C10, C15, C17, C19.
- **Routing / customer**: wrong answers: none; no answer: C08, C10, C15, C17, C19.

## Use case and economic decision

- Selected use case: **Revenue figure displayed to a business customer (online shop)**.
- Cost of an error, E: **200 USD**.
- Cost of an abstention, A: **2 USD**.
- Origin of the assumptions: Lecture 3, slide 31, 'Three use cases, three error costs' ([source PDF](../docs/lectures/cm3-2026-12-11.pdf#page=31)). The group adopts the customer-facing example as educational assumptions; these are not measured business losses.
- Pair A's cost input: td3/configuration-comparison.csv.

For the customer scenario, a wrong revenue figure can trigger a complaint, a refund or a loss of trust. An abstention requires manual handling or delays the answer. These costs describe the consequences of the outcome, separately from the model-call prices. Keep the same scenario and amounts for the modified case.

**Formula:** total cost per question = API-equivalent call cost per question + (wrong answers / 20) x E + (no answer / 20) x A.
Actual spend is displayed separately. It is never added to API equivalent. When the call cost is missing, the total is N/A even if the error/abstention component is known.

| Configuration | Error/abstention component | API equivalent/question (USD) | Actual spend/question (USD) | Total on API basis/question (USD) |
|---|---|---:|---:|---:|
| GPT-OSS 20B alone | (3/20) x E + (0/20) x A = 30 USD | 0.00019908 | 0 | 30.00019908 |
| GPT-OSS 120B alone | (1/20) x E + (0/20) x A = 10 USD | 0.00040114 | 0 | 10.00040114 |
| Day model alone | (2/20) x E + (0/20) x A = 20 USD | N/A | 0 | N/A |
| TD2 quorum: 120B / Cohere / Qwen | (0/20) x E + (4/20) x A = 0.4 USD | N/A | 0 | N/A |
| Day quorum: 120B / 20B / day model | (1/20) x E + (0/20) x A = 10 USD | N/A | 0 | N/A |
| Routing / customer | (0/20) x E + (5/20) x A = 0.5 USD | N/A | 0 | N/A |

**Recommendation: pending.** No configuration is declared optimal without the new model and the call costs. For a customer figure or payout, the unchecked single-model baselines are comparisons, not admissible final choices: a quorum or deterministic check is needed, including on fallback. A payout also requires the review named in the policy.

Pair A can use the IDs in the first table in its `configuration` column. Supported cost columns: `api_equivalent_per_question_usd_ex_tax` (or `api_equivalent_usd_ex_tax`, divided by 20), and `actual_spend_usd_ex_tax` (divided by 20). Pair A must retain the dated prices and evidence.

## Three slides

The [three-slide draft](slides-b.pptx) presents: (1) the five-model matrix with the day-model column pending and failure causes; (2) quorum outcomes and C02; (3) the decision inputs still needed. Add the day model and dated prices, then Pair A's costs and Pair C's tipping point, 95% interval and limits before presenting it as final.

**C02:** 20B and Cohere both return 0; the reference is 590320 cents. The 2/3 and 3/5 panels return 590320 with two and three votes. This is a shared wrong answer outvoted by both panels, not an observed wrong majority. See [the TD2 analysis](../reports/td2.md) and [the executed SQL diagnostic](../td2/B-consensus/diagnostic-c02.sql).

## Work that needs other inputs

- Receive the four day files: `day-prices.csv`, `traces-day-model.csv`, its JSONL copy and `modified-case-en.md`, as provided by the instructor.
- Receive Pair A's cost table and Pair C's analysis. The use case, E, A and their origin are already fixed.
- For slide 2, check the completed day-model panels for an accepted wrong consensus. C02 shows a shared wrong answer, but neither TD2 quorum accepts it; it must not be presented as the accepted wrong-consensus case requested by the brief.
- Cross-review Pair C's tipping point and write `review-B.md` only after a real recalculation, with reviewers, findings and any fixes.
- For the modified case, keep the same use case, E and A; compare at least three new totals from Pair A's second table and explain the decision change.
- Add the completed B contribution to `reports/td3.md` and the final slide evidence.

## Limits

These are observations on this retained twenty-question batch, not a population error rate. Questions are not independent or sampled from real traffic. SQL references exist only on this test bench. The new model is replayed, and no new provider call is made by this script. Zero observed quorum errors does not guarantee correctness on new questions.
