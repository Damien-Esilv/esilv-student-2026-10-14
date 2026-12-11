# TD 3 - Pair C: tipping point, uncertainty and limits

Every figure below is printed by [calcul-analyse-c.py](calcul-analyse-c.py). The script makes no network call. It reads Pair A's [configuration-comparison.csv](configuration-comparison.csv) and [cost-calculation.csv](cost-calculation.csv), which use the Groq Developer prices of **2026-12-02** in [day-prices.csv](day-prices.csv):

```powershell
python td3/calcul-analyse-c.py
```

**Scope.** The group works with the five TD1 models: GPT-OSS 20B, GPT-OSS 120B, Qwen, Cohere and Dots. The two day-model lines of Pair A's table (`day-model-alone` and `quorum-day-2of3`) are replayed. They are left out of this analysis.

**Use case, set by Pair B in [decision.md](decision.md):** a revenue figure shown to a business customer. An error costs E = **200 USD** and an abstention costs A = **2 USD**. Both are example values from Lecture 3, slide 31.

## 1. The configurations compared

| Configuration | Correct | Wrong | No answer | API equivalent per question (USD) | Error + abstention loss per question (USD) |
|---|---:|---:|---:|---:|---:|
| GPT-OSS 20B alone | 17 of 20 | 3 of 20 | 0 of 20 | 0.00019908 | 30.00 |
| GPT-OSS 120B alone | 19 of 20 | 1 of 20 (C19) | 0 of 20 | 0.00040114 | 10.00 |
| TD2 2-of-3 quorum: 120B / Cohere / Qwen | 16 of 20 | 0 of 20 | 4 of 20 | N/A, coverage 39/59; priced subtotal 0.00141126 | 0.40 |
| TD2 routing, customer use | 15 of 20 | 0 of 20 | 5 of 20 | N/A, coverage 49/79; priced subtotal 0.00153273 | 0.50 |

The quorum and the routing call Cohere, and the routing also calls Dots. Neither model has a documented paid route for the exact same model, so the full call cost of these two lines is N/A. The priced subtotal covers only the Groq calls. Real spend is 0 USD on every line, based on the Groq Free plan and `cost_native = 0` for OpenRouter. It is kept separate and is never added to the API equivalent.

## 2. The tipping point

### The formula of the lecture

Total cost per question (Lecture 3, slide 32):

```
total = cost of the calls per question + (wrong answers / 20) x E + (no answer / 20) x A
```

The tipping point (slide 33) is the value of one number for which two configurations have the same total. Write total(A) = total(B), then solve for the number that moves; the other numbers stay fixed.

| Configuration | Cost of the calls / question | + (wrong / 20) x E | + (no answer / 20) x A | Total at E = 200, A = 2 |
|---|---:|---:|---:|---:|
| A: GPT-OSS 120B alone | 0.00040114 | 1/20 x E | 0/20 x 2 = 0 | 0.00040114 + 10 + 0 = **10.0004 USD** |
| B: TD2 2-of-3 quorum | 0.00141126 (priced part; Cohere N/A) | 0/20 x E = 0 | 4/20 x 2 = 0.40 | 0.00141126 + 0 + 0.40 = **0.4014 USD** (priced part) |

### Our answer, in the form of the lecture

Configurations: A is `openai/gpt-oss-120b` alone, B is the 2-of-3 quorum of `openai/gpt-oss-120b`, `cohere/north-mini-code:free` and `qwen/qwen3.8-27b` (TD2 panel). The number that moves is the cost of an error, E. An abstention costs 2 USD.

Per question, B costs 0.00141126 - 0.00040114 = 0.00101012 USD more in calls (120B and Qwen, retries included, Groq prices of 2026-12-02; Cohere has no paid price). B avoids 1 wrong answer out of 20 (C19). B adds 4 questions with no answer out of 20 (C10, C15, C17, C19).

Equal total costs:

```
total(A) = total(B)
0.00040114 + 1/20 x E + 0/20 x 2 = 0.00141126 + 0/20 x E + 4/20 x 2
1/20 x E = 0.00101012 + 4/20 x 2
1/20 x E = 0.40101012
       E = 20 x 0.40101012 = 8.02 USD
```

Under 8.02 USD per error, one model alone is cheaper. Above, the quorum is cheaper. Our use case is a figure shown to the customer, at 200 USD per error: it is far above the tipping point (25 times), so **we recommend the TD2 2-of-3 quorum**, followed by an exact-query check (Lecture 3, slide 36). The internal dashboard at 2 USD per error would fall below the tipping point, on the side of the single model.

Check, at E = 8.02: total(A) = 0.00040114 + 8.02 / 20 = 0.4014 USD, and total(B) = 0.00141126 + 0.40 = 0.4014 USD. The two totals are equal.

**The missing Cohere price does not change the side.** The 20 Cohere calls used 11,194 input and 2,216 output tokens.

| Assumption for the 20 Cohere calls | Extra per question (USD) | Tipping point E |
|---|---:|---:|
| Not priced (Groq calls only) | 0 | 8.02 USD |
| Priced like Qwen, the dearest route of our table (0.80 / 4.00 USD per million) | 0.00089096 | 8.04 USD |
| Priced at 10 / 50 USD per million, the "latest-generation" example of the cost method | 0.01113700 | 8.24 USD |

At E = 200 USD, the quorum stays cheaper as long as the unpriced calls cost less than **9.60 USD per question**. Seen from the other side, at E = 200 USD, 120B alone would be cheaper only if its error rate were below **0.20 %**, about 1 wrong answer in 499. We measured 1 in 20.

These figures are not the ones of the lecture example (2.36 USD). The lecture example uses 640 questions and the prices of 05/10/2026. Ours use our own twenty questions and the prices of 2026-12-02. Between those two dates, the 120B price went from 0.15 / 0.60 to 0.33 / 0.71 USD per million tokens.

### Second comparison: the quorum against our routing rule

The quorum and the routing both have **0 wrong answers out of 20**. The cost of an error therefore multiplies zero on both sides and cannot separate them. We choose the cost of an abstention, A, as the number that moves, because the abstentions are the only outcome where the two configurations differ (4 against 5; the routing adds C08).

```
quorum - routing = (0.00141126 - 0.00153273) + (4 - 5) / 20 x A = 0  ->  A = -0.0024 USD
```

There is no tipping point for a positive A. The routing makes every call the quorum makes (the same 120B, Cohere and Qwen calls), plus 10 calls to 20B and 10 calls to Dots, and it has one more abstention. **The quorum is cheaper whatever the abstention costs**, including the unpriced Dots calls. For completeness, 120B alone against the routing tips at E = 10.02 USD per error (priced calls only), which is also far below 200 USD.

## 3. The uncertainty

The decision rests on two frequencies: the wrong answers of 120B alone and the wrong answers of the quorum. Measured on twenty questions, neither is the true rate. 95 % Wilson intervals, n = 20, z = 1.96:

| Frequency used | Observed | Observed rate | 95 % interval |
|---|---:|---:|---|
| Wrong answers, 120B alone | 1 of 20 | 5 % | 0.9 % to 23.6 % |
| Wrong answers, TD2 quorum | 0 of 20 | 0 % | 0 % to 16.1 % |
| No answer, TD2 quorum | 4 of 20 | 20 % | 8.1 % to 41.6 % |
| No answer, routing | 5 of 20 | 25 % | 11.2 % to 46.9 % |

The first two lines are in the table of the lecture (slide 35). The formula of the lecture, Wilson interval with p the observed rate, n = 20 and z = 1.96:

```
centre     = (p + z*z / (2*n)) / (1 + z*z / n)
half-width = z * sqrt(p*(1-p)/n + z*z / (4*n*n)) / (1 + z*z / n)
interval   = centre - half-width  to  centre + half-width
```

With n = 20 and z = 1.96: z*z / (2*n) = 0.09604, 1 + z*z / n = 1.19208 and z*z / (4*n*n) = 0.002401.

| Count | p | centre | p*(1-p)/n | half-width | interval |
|---|---:|---:|---:|---:|---|
| 0 of 20 | 0 | (0 + 0.09604) / 1.19208 = 0.0806 | 0 | 1.96 x sqrt(0.002401) / 1.19208 = 0.0806 | 0 % to 16.1 % |
| 1 of 20 | 0.05 | (0.05 + 0.09604) / 1.19208 = 0.1225 | 0.002375 | 1.96 x sqrt(0.004776) / 1.19208 = 0.1136 | 0.9 % to 23.6 % |
| 4 of 20 | 0.20 | (0.20 + 0.09604) / 1.19208 = 0.2483 | 0.008 | 1.96 x sqrt(0.010401) / 1.19208 = 0.1677 | 8.1 % to 41.6 % |

The first two lines match the table of the lecture. Quick rule for 0 wrong answers out of 20: the true rate can reach about 3 / 20 = 15 %, close to 16.1 %.

**Decision read again at the upper bound (E = 200 USD, A = 2 USD):**

Same formula as section 2, total = cost of the calls + rate of wrong answers x E + rate of no answer x A, with the rates replaced by the upper bound of their interval:

| Reading | Quorum (calls: priced part 0.00141126) | 120B alone (calls: 0.00040114) | Recommendation holds? |
|---|---:|---:|---|
| Observed rates | 0.00141 + 0 x 200 + 0.20 x 2 = **0.40 USD** | 0.00040 + 0.05 x 200 + 0 = **10.00 USD** | yes |
| Quorum at its upper bound, 120B as observed | 0.00141 + 0.16114 x 200 + 0.20 x 2 = **32.63 USD** | 0.00040 + 0.05 x 200 + 0 = **10.00 USD** | **no** |
| Both at their upper bound, quorum abstentions too | 0.00141 + 0.16114 x 200 + 0.41602 x 2 = **33.06 USD** | 0.00040 + 0.23614 x 200 + 0 = **47.23 USD** | yes |

The quorum stays cheaper than 120B at 5 % as long as the quorum's own error rate stays below **4.80 %**. Twenty questions cannot show that: zero wrong answers out of 20 still allows a true rate of 16.1 %. **The measured frequencies alone do not prove the recommendation.** The two intervals overlap, and twenty questions cannot separate the two error rates.

The recommendation still holds, for three reasons:

1. **Margin.** At observed rates, 200 USD is 25 times the tipping point of 8.02 USD.
2. **Rule.** Our TD2 routing rule already requires a quorum for a customer figure. 120B alone is a baseline, not an admissible choice for this use case.
3. **Check.** The protection against the uncertainty is the check, not the twenty-question count. We keep the exact-query check behind the quorum, and a sample of delivered answers is checked every week against an independent query. The interval narrows as that sample grows.

## 4. The limits

What this work does not cover:

- **The twenty questions are not independent and are not drawn from real traffic.** They are five families written for the exercise, several of them variants of one another (for example C02, C08, C09 and C11 are all completed-age questions). A rate measured on them does not describe the questions real customers ask.
- **The reference values exist only on this test bench.** The verdicts compare each value with `reference-td1.csv`, computed on the kit's SQLite shop. In production no such reference exists for a new question; that is why the exact-query check and the weekly sample are needed.
- **The day-model lines are replayed.** The `inclusionai/ling-3.0-flash-sante:free` lines keep the counters of the pilot run. They are not consumption of the day, and the model has no paid route. We left them out of the tipping point.
- **Twenty questions give no general error rate, no permanent ranking of the models and no error bound guaranteed by a quorum.** 120B's 19 of 20 does not make it the best model in general. The quorum's 0 wrong answers out of 20 does not guarantee zero errors: two members can agree on the same wrong value, as 20B and Cohere did on C02, and as the day quorum did on C19.
- **The call cost of the quorum and of the routing is incomplete.** Cohere and Dots have no documented paid route, so these totals stay N/A. Section 2 bounds this gap; it does not remove it.
- **E and A are example values** from Lecture 3, slide 31, not measured business losses. Prices are those of 2026-12-02 and change. Human review labour, context cache and volume discounts are not counted.
- **The modified case** (withdrawal of `openai/gpt-oss-120b`) is not covered here: both configurations of the tipping point use that model.
