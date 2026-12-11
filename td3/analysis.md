# TD 3 - Pair C: tipping points, uncertainty and limits

**Use case:** a revenue figure displayed to a business customer. We use **E = 200 USD per wrong answer** and **A = 2 USD per abstention**, the classroom assumptions adopted in [decision.md](decision.md), from Lecture 3, slide 31. They are not measured business losses.

Our operational candidate is the existing TD2 2-of-3 panel, followed by a proposed independent deterministic check. It is **not a proven global cost optimum**. The panel's API-equivalent total is incomplete, the additional check has not been measured, and the twenty-question sample is too small to prove its future error rate.

## 1. Data and cost basis

All six configurations remain in the comparison. The focal comparison below uses the existing TD2 panel because it is the candidate selected for this use case. The day-model configurations are not removed from Pair B's decision: they have replayed data, an undocumented paid price and, for the day quorum, one accepted wrong answer on C19.

| Configuration | Correct / wrong / abstained | API-equivalent calls per question (USD) | Error + abstention component at E = 200, A = 2 (USD/question) | Full API-basis total (USD/question) |
|---|---:|---:|---:|---:|
| GPT-OSS 20B alone | 17 / 3 / 0 | 0.000199081 | 30.00 | 30.000199081 |
| GPT-OSS 120B alone | 19 / 1 / 0 | 0.000401143 | 10.00 | 10.000401143 |
| Day model alone, replay | 18 / 2 / 0 | N/A | 20.00 | N/A |
| TD2 quorum: 120B / Cohere / Qwen | 16 / 0 / 4 | N/A; known part 0.001411263 | 0.40 | N/A |
| Day quorum: 120B / 20B / day model, real + replay | 19 / 1 / 0 | N/A; known part 0.000600224 | 10.00 | N/A |
| TD2 routing, customer use | 15 / 0 / 5 | N/A; known part 0.001532734 | 0.50 | N/A |

Source: [configuration-comparison.csv](configuration-comparison.csv), physical lines 2-7. The calculation divides the full, unrounded totals by **20 questions**, including abstentions. The observed frequencies describe these recorded configurations, **before the proposed additional check**.

For the old quorum, 39 of 59 attempts with usage counters have a paid comparator; there are 65 attempts in total. Routing has 49 priced attempts out of 79 with usage, and 85 total attempts. The six other attempts in each configuration were refused with HTTP 429; they remain in the attempt count and cost zero according to their status evidence. Missing Cohere, Dots and day-model paid prices remain **N/A**, not zero and not the price of a similar model.

Real spend is a separate column. The day-model replay records `cost_native = 0`. For the five other configurations, at least one Groq call has neither a native cost nor proof of the plan used by the account, so the complete real-spend total is **N/A**. A public description of the Groq Free plan does not prove that our account used it. A replay is not new spending on the day. Real spend is never added to API equivalent; it also does not include an unmeasured additional check or human work.

## 2. A fully priced tipping point

The lecture's formula is:

```text
T = calls per question + (wrong / 20) * E + (abstained / 20) * A
```

First compare two fully priced measurement baselines, **20B alone** and **120B alone**. Let **E move** and keep A = 2, the observed counts and the prices fixed:

```text
T_20B  = 0.000199081 + 0.15 * E
T_120B = 0.000401143 + 0.05 * E

T_20B = T_120B
0.10 * E = 0.000202062
E* = 0.00202062 USD per wrong answer
```

Below this threshold, 20B has the lower measured API-basis total; above it, 120B does. At equality the two totals are the same. Our assumed E = 200 is above it, so 120B is the cheaper **unchecked baseline**. Both configurations lack the check required for this customer use case: this exact numerical threshold does not authorize either model to deliver a customer figure alone.

Sources: configuration table lines 2-3; the 20B and 120B price rows in [day-prices.csv](day-prices.csv), lines 3 and 2, respectively. Their prices are dated 2026-12-02.

## 3. Conditional tipping point for the operational candidate

Let S be **120B alone**, the measurement baseline, and Q be the **TD2 2-of-3 quorum**. Define two nonnegative costs in USD per question, averaged over all twenty questions:

- **u:** the unknown API-equivalent cost of the Cohere calls. Their paid price is undocumented. There are 20 calls, 11,194 input tokens and 2,216 output tokens.
- **h:** the unmeasured cost of the proposed additional independent check. This parameter accounts only for a possible cost; it does not claim that the check reduces errors or changes abstentions by a known amount.

For the configurations as traced, use h = 0. For a cost-only scenario including the proposed check, retain h as unknown. At fixed A = 2 and the observed frequencies:

```text
T_S = 0.000401143 + 0.05 * E
T_Q_as_traced = 0.001411263 + u + 0.20 * 2
T_Q_cost_scenario = 0.001411263 + u + h + 0.20 * 2

T_S = T_Q_cost_scenario
0.05 * E = 0.401010120 + u + h
E* = 8.0202024 + 20*u + 20*h
```

The complete numerical threshold is **N/A** until u and h are known. **8.02 USD is only the lower-bound threshold obtained when u = h = 0.** It is not the measured threshold for the complete candidate. Above the full conditional threshold Q is cheaper than S; below it S is cheaper. This comparison still treats S as an unchecked baseline, not a permitted final customer configuration.

At our E = 200:

```text
T_S = 10.000401143
T_Q_cost_scenario = 0.401411263 + u + h

Q is cheaper than S if and only if u + h < 9.59898988 USD/question.
```

We have no measured bound establishing that condition. As a sensitivity counterexample, the hypothetical u = 10 and h = 0 would give Q = 10.401411263, above S = 10.000401143. This is not a Cohere price claim; it shows why an unknown price cannot be declared harmless. No invented price is substituted into the configuration table.

At E = 200, keeping S at its observed 5% error rate and Q at its observed 20% abstention rate, the cost condition on Q's error rate is:

```text
p_wrong_Q < 0.0479949494 - (u+h)/200
```

Thus the often rounded **4.80% ceiling assumes u = h = 0**. Conversely, if Q has zero errors and its observed abstention rate, S is cheaper when its error rate is below `0.0020050506 + (u+h)/200`. The 0.20% figure is also conditional on zero missing and additional costs.

Sources: configuration table lines 3 and 5, Cohere price row 5, and the corresponding cost and trace rows listed by `evidence.quorum-td2-2of3` in the calculation output. The old panel abstains on C19, where 120B alone gives the wrong value; the day panel accepts the shared wrong value. This shows why voting does not guarantee correctness.

### The existing quorum versus the existing routing rule

Both recorded configurations have zero wrong answers, so moving E cannot separate them. Their abstention rates differ: 4/20 for the quorum, 5/20 for routing. The attempt records show that routing contains all 65 quorum attempts plus 10 calls to 20B and 10 to Dots.

Let **v >= 0** be the unknown API-equivalent cost per question of those additional Dots calls. The same Cohere calls occur on both sides, so their unknown cost cancels:

```text
T_routing - T_Q_as_traced = 0.000121471 + v + 0.05 * A
```

This is positive for every A >= 0. There is no nonnegative abstention-cost tipping point: the **recorded quorum is cheaper than recorded routing**, including the unpriced extra calls. This statement concerns the traced configurations. It extends to proposed additional checks only if Q's additional check costs no more than routing's. It is not a comparison of all possible routing policies.

Sources: configuration table lines 5 and 7; attempt inclusion is checked from [cost-calculation.csv](cost-calculation.csv) by the script, with exact cost and trace row references in its `evidence` output.

## 4. Wilson intervals and decision at the upper bound

For n = 20, observed rate p and z = 1.96, the 95% Wilson interval is:

```text
centre = (p + z*z/(2*n)) / (1 + z*z/n)
half_width = z * sqrt(p*(1-p)/n + z*z/(4*n*n)) / (1 + z*z/n)
interval = [centre - half_width, centre + half_width]
```

| Frequency | Count | Observed | 95% Wilson interval |
|---|---:|---:|---:|
| 120B wrong | 1/20 | 5% | 0.888% to 23.614% |
| Old quorum wrong | 0/20 | 0% | 0% to 16.113% |
| Old quorum abstained | 4/20 | 20% | 8.066% to 41.602% |
| Routing abstained | 5/20 | 25% | 11.186% to 46.871% |

Zero observed errors does not establish a zero error rate. The 16.113% upper bound is well above the conditional 4.80% economic ceiling. The binomial model is a sensitivity aid here: the exercise questions are not an independent random sample of customer traffic.

Recompute with E = 200 and A = 2. All Q costs below retain **+ u + h** and therefore have a complete numerical total of **N/A**.

| Scenario | Q cost expression (USD/question) | S cost (USD/question) | Does Q's economic advantage hold? |
|---|---:|---:|---|
| Observed error and abstention frequencies | 0.401411263 + u + h | 10.000401143 | Only if u+h < 9.59898988 |
| Q error at its upper bound; Q abstention and S error as observed | 0.001411263 + 0.1611301255*200 + 0.20*2 + u + h = **32.627436362 + u + h** | **10.000401143** | **No, even if u=h=0** |
| Both error rates at their upper bounds; Q abstention also at its upper bound; S abstention kept at observed zero | 0.001411263 + 0.1611301255*200 + 0.4160217220*2 + u + h = **33.059479806 + u + h** | 0.000401143 + 0.2361358935*200 = **47.227579846** | Only if u+h < 14.168100039 |

The adverse scenario removes the economic advantage. The last row is a different sensitivity scenario, **not a simultaneous 95% confidence bound on the difference of costs** and not proof that Q is robustly cheaper. These rates are measured before the additional check; its effectiveness has not been measured.

We retain Q plus an independent check as a **conditional operational candidate**, because an unchecked customer figure is not allowed and a shared wrong answer can pass a vote. We do not claim that it is the cheapest admissible configuration, that its accuracy is guaranteed, or that its additional check is already validated. Its cost and effect on errors and abstentions must be measured before making such claims. A proposed check must use an independently justified query or rule for the question, not simply repeat the same model answer. If this check cannot establish a valid result, the proposed delivery rule is abstention or human review.

## 5. Limits

- **The twenty questions are neither independent nor drawn from real traffic.** Several are variants in the same family. Their frequencies cannot establish production error rates or a permanent ranking of models.
- **The reference values exist only on this test bench.** The verdicts use the kit's SQLite data and independent reference file. For a new customer question, the appropriate independent check still needs to be specified and validated.
- **The day model is replayed.** Reusing the pilot's counters and answers does not create new independent live observations or new day spending. Its results remain in the six-configuration table and must inform the decision, but are not substituted for the old panel's observations in this threshold.
- **API costs are incomplete.** Cohere, Dots and the day model have no documented exact-model paid comparator in the evidence. Their full totals remain N/A. u, h and v are parameters, not measured prices or established upper bounds. Prices are dated 2026-12-02 and may change.
- **E and A are classroom assumptions.** The choice must be reconsidered if the customer's actual losses differ. Human work and the proposed additional control are not measured; no discount or cache saving is invented.
- **A quorum can accept a shared error.** C19 demonstrates this for the day panel. Zero errors for the old panel does not guarantee zero future errors, and the proposed independent check has no measured success rate in this table.
- **The modified case changes the available configurations.** This baseline analysis does not preserve a recommendation involving 120B if that model is withdrawn; the modified-case table and decision must be read separately.

## 6. Reproduction and evidence

Run from the repository root:

```powershell
python td3/calcul-analyse-c.py
```

The script makes no network call and writes no file. It outputs structured JSON with these stable sections:

| JSON section | Figures reproduced |
|---|---|
| `configurations` | All six outcome counts, separate real spend, known API components and N/A totals |
| `fully_priced_baseline_comparison` | Exact 20B/120B threshold 0.00202062 |
| `primary_conditional_comparison` | Q/S equations, lower bound 8.0202024, u+h condition 9.59898988, conditional rate ceilings |
| `quorum_vs_routing` | Attempt inclusion and cost difference with v |
| `wilson_95` | Counts, rates and four intervals |
| `upper_bound_sensitivity` | Adverse and alternative scenarios, with incomplete Q totals still N/A |
| `evidence` | Configuration row, every cost row, corresponding physical trace rows and dated price sources |

The inputs are [configuration-comparison.csv](configuration-comparison.csv), [cost-calculation.csv](cost-calculation.csv) and [day-prices.csv](day-prices.csv). The output cites exact physical CSV lines, including multiline SQL records. For the example C19, see `kit-td1/traces-td1.csv:L767` (120B), `:L895` (20B), `td3/traces-day-model.csv:L114` (day model), and `kit-td1/reference-td1.csv:L20` (reference 1990 cents).

Optional u/h values require an explicit scenario description. They are labelled hypotheses in the output and do not replace measured N/A fields:

```powershell
python td3/calcul-analyse-c.py --cohere-cost-per-question 10 --check-cost-per-question 0 --scenario-source "Sensitivity counterexample, not a price measurement"
```
