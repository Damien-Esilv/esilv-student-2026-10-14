# Slide 3 — figure-to-source map

DIA7 — subgroup 5. This document supports slide 3 of `slides-b.pptx`. It separates observations, historical prices, classroom assumptions and unmeasured parameters. Technical source checks are documented in [review-C.md](review-C.md), alongside the group's reported sign-off.

## Reproduce the figures

Run from the repository root:

```powershell
python td3/calcul-couts-a.py
python td3/calcul-resultats-b.py
python td3/calcul-analyse-c.py
```

The first command regenerates Pair A's cost CSVs from retained traces and dated prices. The other two print the outcome and sensitivity calculations. No command needs a new model call. The JSON from `calcul-analyse-c.py` includes an `evidence` object listing each contributing cost row, raw-trace physical line and price row.

All `L` references below are **physical file lines**, counting the header as line 1. Some raw CSV records span several physical lines because they contain complete SQL. The exact starting line is recorded in `cost-calculation.csv`'s `attempt_id` and `evidence` fields.

Every money figure on slide 3 is **USD excluding tax per original question**, unless explicitly described as a cost per wrong answer. All configuration totals are divided by **20**, including abstentions. Actual spend is shown separately and is never added to API-equivalent cost. Arithmetic uses full batch totals before division; the slide rounds API components and full totals to six decimal places.

## Input and evidence map

| Configuration / slide row | Summary record | Contributing `cost-calculation.csv` lines | Retained raw evidence and paid-price rows |
|---|---|---|---|
| 20B alone | `configuration-comparison.csv:L2` | L2–L21 | `kit-td1/traces-td1.csv`; every starting line is in the 20 cost records. `day-prices.csv:L3`: input 0.17 / output 0.36 per million tokens. |
| 120B alone | `configuration-comparison.csv:L3` | L22–L41 | `kit-td1/traces-td1.csv`; starting lines in the 20 cost records. `day-prices.csv:L2`: 0.33 / 0.71. |
| Ling alone (replay) | `configuration-comparison.csv:L4` | L42–L61 | `traces-day-model.csv`; all 20 replay records have source native cost 0. `day-prices.csv:L7`: exact paid comparator N/A. |
| Old 2-of-3 quorum | `configuration-comparison.csv:L5` | L62–L126 | 120B + Cohere + Qwen in `kit-td1/traces-td1.csv`, including all Qwen refusals and retries. `day-prices.csv:L2,L4,L5`: 120B, Qwen 0.80 / 4.00, Cohere N/A. |
| New 2-of-3 quorum | `configuration-comparison.csv:L6` | L127–L186 | 120B + 20B in `kit-td1/traces-td1.csv` and Ling in `traces-day-model.csv`. `day-prices.csv:L2,L3,L7`. |
| Customer routing | `configuration-comparison.csv:L7` | L187–L271 | Selected calls in `kit-td1/traces-td1.csv`, including Qwen refusals/retries, plus primary Dots calls read directly from `td1/raw-traces/traces-E.csv`. `day-prices.csv:L2`–L6. Merged Dots records and the additional Dots experiment are excluded from this cost selection. |

The numeric Groq comparison prices were documented on **2026-12-02**; they are dated comparison inputs, not a claim about a new live quote. Cohere and Dots retain their **2026-10-14** “not documented” entries. Ling's N/A entry is dated **2026-12-02**. The preserved provider URL and status are in each price record.

For each priced attempt, API equivalent = `(input_tokens × input_price + output_tokens × output_price) / 1,000,000`. A full API total is N/A when a required exact-model paid price is missing. A known subtotal does not fill the missing part. A documented refusal before an answer has zero cost and remains in the attempt count; it is excluded from coverage's “with usage” denominator.

## Every displayed table figure

Reproduce this section with `python td3/calcul-analyse-c.py`, JSON key `configurations`. The referenced summary record and its contributing cost/trace/price records are identified in the input map above.

| Displayed figure | Exact calculation / measurement | Source record and fields |
|---|---|---|
| 20B loss **30.00** | `(3/20) × 200 + (0/20) × 2 = 30` | `configuration-comparison.csv:L2`, `incorrect=3`, `abstentions=0`. |
| 20B API **0.000199** | `(12814 × 0.17 + 5009 × 0.36) / 1,000,000 / 20 = 0.000199081` | Summary L2, input/output token totals and full batch API cost `0.00398162`; prices L3; cost rows L2–L21. |
| 20B coverage **20/20** | 20 priced attempts / 20 attempts with usage | Summary L2, `costed_attempts`, `known_usage_attempts`. |
| 20B actual **N/A** | Full source spend unknown; Groq `cost_native` absent and account-specific billing evidence unavailable | Summary L2, `actual_spend_usd_ex_tax`, `actual_spend_evidence`; cost rows L2–L21. |
| 20B full API total **30.000199** | `30 + 0.000199081 = 30.000199081` | Summary L2; JSON `configurations.gpt20b-alone.api_basis_total_per_question_usd`. |
| 120B loss **10.00** | `(1/20) × 200 + (0/20) × 2 = 10` | Summary L3, `incorrect=1`, `abstentions=0`. |
| 120B API **0.000401** | `(12814 × 0.33 + 5344 × 0.71) / 1,000,000 / 20 = 0.000401143` | Summary L3, full batch API cost `0.00802286`; prices L2; cost rows L22–L41. |
| 120B coverage **20/20** | 20 priced / 20 with usage | Summary L3, coverage counts. |
| 120B actual **N/A** | Full native spend unknown, not proved zero by a generic free-plan description | Summary L3, actual-spend fields; cost rows L22–L41. |
| 120B full API total **10.000401** | `10 + 0.000401143 = 10.000401143` | Summary L3; JSON `configurations.gpt120b-alone.api_basis_total_per_question_usd`. |
| Ling loss **20.00** | `(2/20) × 200 + (0/20) × 2 = 20` | Summary L4, incorrect C18 and C19; independent reference comparison. |
| Ling API **N/A** | No documented paid comparator for this exact model | Summary L4, `api_equivalent_usd_ex_tax`; prices L7; cost rows L42–L61. |
| Ling coverage **0/20** | 0 priced / 20 with usage | Summary L4, coverage counts. |
| Ling actual **0 (replay)** | Sum of reported source native costs `0 / 20 = 0` | Summary L4 and all 20 replay trace records, through cost rows L42–L61. This is replay evidence, not 20 newly billed calls. |
| Ling full API total **N/A** | Missing API component prevents a complete total despite known loss 20 | Summary L4; JSON `configurations.day-model-alone.api_basis_total_per_question_usd`. |
| Old quorum loss **0.40** | `(0/20) × 200 + (4/20) × 2 = 0.40` | Summary L5, `incorrect=0`, `abstentions=4`. |
| Old quorum API **N/A** | Twenty Cohere attempts lack an exact paid price; known subtotal `0.02822526` is incomplete | Summary L5; prices L5; cost rows L62–L126. |
| Old quorum coverage **39/59** | 39 priced / 59 with usage; 65 total attempts include 6 proved Qwen HTTP 429 refusals without usage | Summary L5, all attempt/coverage fields. |
| Old quorum actual **N/A** | Cohere native costs and refusal zeros are known; remaining Groq native costs are not | Summary L5 actual-spend fields; cost rows L62–L126. |
| Old quorum full API total **N/A** | Complete API component unknown; conditional form is `0.401411263 + u` before any additional check | Summary L5; JSON `configurations.quorum-td2-2of3`; definition of `u` below. |
| New quorum loss **10.00** | `(1/20) × 200 + (0/20) × 2 = 10` | Summary L6; the accepted wrong value is C19. |
| New quorum API **N/A** | Ling's paid price is missing; known subtotal `0.01200448` remains incomplete | Summary L6; prices L7; cost rows L127–L186. |
| New quorum coverage **40/60** | 40 priced / 60 with usage | Summary L6, coverage counts. |
| New quorum actual **N/A** | Ling replay costs are reported zero but the two Groq models' native spend is unknown | Summary L6 actual-spend fields; cost rows L127–L186. |
| New quorum full API total **N/A** | Missing Ling API component prevents the full total | Summary L6; JSON `configurations.quorum-day-2of3.api_basis_total_per_question_usd`. |
| Routing loss **0.50** | `(0/20) × 200 + (5/20) × 2 = 0.50` | Summary L7, `incorrect=0`, `abstentions=5`. |
| Routing API **N/A** | Cohere and Dots paid prices are missing; known subtotal `0.03065468` is incomplete | Summary L7; prices L5–L6; cost rows L187–L271. |
| Routing coverage **49/79** | 49 priced / 79 with usage; 85 total attempts include 6 proved Qwen HTTP 429 refusals without usage | Summary L7, all attempt/coverage fields. |
| Routing actual **N/A** | Native evidence is incomplete for contributing Groq calls | Summary L7 actual-spend fields; cost rows L187–L271. |
| Routing full API total **N/A** | Required API prices are missing | Summary L7; JSON `configurations.routing-td2.api_basis_total_per_question_usd`. |

## Every displayed assumption, threshold and uncertainty figure

Reproduce numerical results with `python td3/calcul-analyse-c.py`. Use case: a revenue figure displayed to a business customer. The candidate is the old 2-of-3 quorum plus an independent check before release. Its added check has not been measured. Observed error/abstention frequencies below describe the traced quorum before that proposed check.

| Displayed figure | Meaning, calculation and source |
|---|---|
| **E = 200 USD** per wrong answer | Adopted classroom scenario, not estimated from traces or claimed as real business loss. `docs/lectures/cm3-2026-12-11.pdf`, slide/page 31; adopted in `td3/decision.md`. JSON `E_usd`. |
| **A = 2 USD** per abstention | Same classroom example and adoption. JSON `A_usd`. This includes the assumed handling burden of an abstention; it is distinct from API charges. |
| Denominator **20 questions** | C01–C20 in `kit-td1/reference-td1.csv`, evaluated once per configuration. Outcomes sum to 20 in each summary row L2–L7. JSON `N`. Costs include all selected attempts, including retries, but still divide by 20 original questions. |
| **2-of-3** candidate | The declared old panel is 120B/Cohere/Qwen, threshold 2 distinct models. `configuration-comparison.csv:L5`, `panel`, `threshold`; `reports/td2.md` Step 1. The proposed added check is independent reference verification, not a fourth vote. |
| **8.0202024 + 20(u+h)** USD per wrong answer | Set `S = 0.000401143 + 0.05E` equal to `Q = 0.001411263 + u + h + 0.20 × 2`. The old-quorum known API subtotal is `0.02822526/20 = 0.001411263`. Thus `E* = (0.001411263 − 0.000401143 + 0.40 + u + h)/0.05`. Summary L3 and L5, their cost/trace/price records; JSON `primary_conditional_comparison.threshold_E_expression_at_A2`. Full numeric threshold is **N/A** until `u` and `h` are known. |
| **u** | Nonnegative unknown Cohere API-equivalent cost per original question, averaged over all 20 questions. Twenty Cohere attempts, 11194 input and 2216 output tokens, missing exact-model price. Summary L5 and its Cohere cost records; prices L5. It is not zero merely because the observed access was free. |
| **h** | Nonnegative unmeasured extra independent-check cost per original question. Explicit scenario parameter, not a trace-derived figure. JSON `parameters.h`; `td3/decision.md`, `td3/analysis.md`. No unmeasured improvement of error or abstention rates is assumed. |
| **0/20 errors** | Old quorum accepts no wrong value in this batch; abstentions remain in the denominator. Summary L5 `incorrect=0`; JSON `wilson_95.quorum_wrong`. This does not establish a zero population error rate. |
| **Wilson 95% upper 16.1%** | Wilson interval for `x=0,n=20,z=1.96`: upper `z²/(n+z²) = 0.16113012549493322`, rounded to 16.1%. JSON `wilson_95.quorum_wrong.upper`; count from summary L5. The interval is a classroom uncertainty calculation on related cases, not a production guarantee. |
| Adverse **32.63 + u+h USD/question** | Move only the old quorum's error rate to the Wilson upper: `0.001411263 + u+h + 0.16113012549493322 × 200 + (4/20) × 2 = 32.627436361986646 + u+h`, rounded to 32.63. Summary L5; JSON `upper_bound_sensitivity.quorum_error_upper_single_observed.Q_known_component_plus_u_h_usd`. |
| Adverse comparator **120B 10.00 USD/question** | Keep the 120B observed error rate `1/20`: `0.000401143 + (1/20) × 200 = 10.000401143`, rounded to 10.00. Summary L3; same sensitivity object's `S_cost_usd`. It is an unchecked measurement baseline, not an admissible unverified customer release. |
| Rate ceiling **0.0479949494 − (u+h)/200** | At E=200 and A=2, with S observed error 1/20 and Q abstention 4/20, solve `0.001411263+u+h+200p+0.40 < 10.000401143`. JSON `primary_conditional_comparison.quorum_error_rate_ceiling_expression_at_E200`; summary L3/L5 and related costs. |
| Rounded ceiling **4.80%** | `100 × 0.0479949494 = 4.79949494%`, rounded, **only for u=h=0**. Unknown nonnegative `u+h` lowers this ceiling. It is not a measured error rate. |

For a Wilson proportion interval, `centre = (p + z²/(2n))/(1+z²/n)` and `half_width = z × sqrt(p(1−p)/n + z²/(4n²))/(1+z²/n)`. The lower/upper endpoints are centre minus/plus half-width.

The selected adverse scenario shows why the observed economic advantage is not robust. Moving both configurations' error rates and the quorum's abstention rate to their respective upper limits gives another scenario (Q `33.059479806 + u+h`, S `47.227579846`), but those marginal endpoints do not form a simultaneous 95% confidence bound on the cost difference. Showing only that favourable comparison would hide the adverse case displayed on the slide.

The old quorum plus an independent check is therefore a **conditional operational candidate**, not a proved global cost optimum. Any fallback must preserve the required check. If the quorum abstains, or the check disagrees, abstain and use manual handling. The cost and effectiveness of the proposed added check remain unmeasured.

## Supplemental fully priced threshold

The six-configuration overview also permits an exact numeric threshold between two fully priced, unchecked measurement baselines. This is included in Pair C's analysis, not displayed on slide 3:

`20B: 0.000199081 + 0.15E = 120B: 0.000401143 + 0.05E`

So `E* = (0.000401143 − 0.000199081)/0.10 = 0.00202062 USD` per wrong answer. Below it 20B has the lower measured API-basis total; above it 120B does. Source: summary L2–L3 and associated token/price records; JSON `fully_priced_baseline_comparison`. Neither baseline is an admissible customer-facing release without the required independent check.

## Cross-checks for slides 1 and 2

Slide 1's matrix comes from `td1/model-question-comparison-en.csv` plus `td3/traces-day-model.csv`, scored against the independent reference. The correct counts in order 20B/120B/Cohere/Qwen/Dots/Ling are 17/19/13/14/13/18 out of 20. The day model is a supplied replay. Primary Dots and the additional Dots experiment remain separate.

Slide 2 can be reproduced without new calls:

```powershell
python td3/calcul-resultats-b.py --diagnostic-c19
```

C19: `kit-td1/traces-td1.csv:L767` records 120B=0; L895 records 20B=1990; `td3/traces-day-model.csv:L114` records Ling=0; `kit-td1/reference-td1.csv:L20` records reference=1990. The independent read-only diagnostic identifies C002, born 2001-09-24, and 1990 cents of omitted product-d September revenue. The faulty age predicates reduce to birthday exactly 2001-09-25; the correct completed-age interval is `(2000-09-25, 2001-09-25]`. The displayed equality describes their equivalent condition, not a verbatim copy of both SQL statements. The old panels abstain on C19; the new panel accepts the shared wrong zero. C02 remains a shared wrong answer, never an accepted wrong TD2 majority.
