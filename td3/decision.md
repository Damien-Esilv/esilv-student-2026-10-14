# TD 3 - Pair B: outcomes and decision

DIA7 — subgroup 5. The six baseline configurations use the retained TD1 batch and the supplied day-model replay. All figures below are rebuilt locally; no new model call is made.

## Reproduce

```powershell
python td3/calcul-couts-a.py
python td3/calcul-resultats-b.py --costs td3/configuration-comparison.csv --report td3/decision.md
python td3/calcul-resultats-b.py --case C19
python td3/calcul-resultats-b.py --diagnostic-c19
```

The report command rebuilds this file. `--case` prints decisions with trace paths and physical CSV start lines. `--diagnostic-c19` executes the two returned SQL queries, the reference and the customer delta in read-only SQLite.

## Evidence and counting rules

- [TD1 traces](../kit-td1/traces-td1.csv), with the [primary Dots batch](../td1/raw-traces/traces-E.csv) explicitly selected; last retained attempt per question/provider/model for decisions. Pair A counts every attempt in that batch, including Qwen retries and access refusals.
- [Independent reference](../kit-td1/reference-td1.csv): compared only after the vote. The vote never sees it.
- [Vote implementation](../kit-td1/skeleton-multi-llm-en.py), [fixed panels](../kit-td1/atelier-vote.py), [routing policy](../kit-td1/atelier-routage.py). An absent member stays in the fixed panel; zero is a valid returned value.
- [Day-model traces](traces-day-model.csv) are supplied replay evidence, not live calls made by the group. The day quorum mixes real TD1 observations and replay.
- Routing applies the required quorum. A first answer is reused if it belongs to the panel; an extra first model outside that panel remains a counted call. Only the automatic phase is evaluated; a human approval is not simulated.

## Outcomes

| Configuration | Nature | Correct | Wrong | Abstention |
|---|---|---:|---:|---:|
| GPT-OSS 20B alone | real | 17 | 3 | 0 |
| GPT-OSS 120B alone | real | 19 | 1 | 0 |
| Day model alone | replay | 18 | 2 | 0 |
| TD2 quorum: 120B / Cohere / Qwen | real | 16 | 0 | 4 |
| Day quorum: 120B / 20B / day model | real + replay | 19 | 1 | 0 |
| Routing / customer | real | 15 | 0 | 5 |

Each completed row classifies all twenty questions. Counts are observed outcomes, not population probabilities.

- **GPT-OSS 20B alone**: wrong: C02, C08, C11; abstention: none.
- **GPT-OSS 120B alone**: wrong: C19; abstention: none.
- **Day model alone**: wrong: C18, C19; abstention: none.
- **TD2 quorum: 120B / Cohere / Qwen**: wrong: none; abstention: C10, C15, C17, C19.
- **Day quorum: 120B / 20B / day model**: wrong: C19; abstention: none.
- **Routing / customer**: wrong: none; abstention: C08, C10, C15, C17, C19.

## Use case and economic comparison

**Use case:** Revenue figure displayed to a business customer (online shop). **E = 200 USD per wrong answer; A = 2 USD per abstention.**
Origin: Lecture 3, slide 31, 'Three use cases, three error costs' ([source PDF](../docs/lectures/cm3-2026-12-11.pdf#page=31)). The group adopts the customer-facing example as educational assumptions; these are not measured business losses.

The customer example gives an error a larger consequence than a delayed/manual answer. These are explicit educational assumptions, not invoices or estimated losses from a real business. They stay unchanged in the modified case.

`Total/question = call cost/question + (wrong/20) × E + (abstentions/20) × A`.
API-equivalent cost uses the dated paid-route prices. Actual spend is a separate measure; it is never added to API equivalent. A missing call cost makes the complete API-basis total N/A, even when the consequence terms are known.

| Configuration | Error + abstention loss / question (USD) | API equivalent / question (USD) | Actual spend / question (USD) | Total on API basis / question (USD) |
|---|---:|---:|---:|---:|---:|
| GPT-OSS 20B alone | 30 | 0.000199081 | N/A | 30.000199081 |
| GPT-OSS 120B alone | 10 | 0.000401143 | N/A | 10.000401143 |
| Day model alone | 20 | N/A | 0 | N/A |
| TD2 quorum: 120B / Cohere / Qwen | 0.4 | N/A | N/A | N/A |
| Day quorum: 120B / 20B / day model | 10 | N/A | N/A | N/A |
| Routing / customer | 0.5 | N/A | N/A | N/A |

The source is [Pair A's configuration table](configuration-comparison.csv). Full API costs are unknown for the exact Cohere, Dots and day-model paid equivalents. A priced subtotal is not their full cost.

## Decision and required check

**Retain the TD2 2-of-3 panel as a conditional baseline, with an independent deterministic check before a customer figure is released.** If the quorum is absent or the check disagrees, abstain and send the request for manual handling. Apply the same check to any fallback. On this test bench the reference SQL/CSV can perform that check; a deployment needs its own trusted calculation.

This is an operational recommendation, not a proved cheapest configuration. The measured panel has 0 wrong answers and 4 abstentions; routing has 0 and 5, while 120B alone has 1 wrong answer. At E = 200 and A = 2 their consequence terms are respectively 0.40, 0.50 and 10 USD/question. An unchecked single-model figure is not a suitable final customer route.

Let **u** be the unknown Cohere API-equivalent cost per question in the old quorum, and **h** the incremental cost of the proposed deterministic check. The observed-outcome comparison is:

- 120B alone: `0.000401143 + E/20`.
- Old quorum plus proposed check: `0.001411263 + u + h + 4A/20`.
- At A = 2: `E* = 8.0202024 + 20(u+h)`; 8.02 USD is only the lower-bound threshold obtained with u = h = 0.
- At E = 200 the old quorum is cheaper than that unchecked comparator only if `u+h < 9.59898988 USD/question`. This is not a comparison of two validated deployment policies.

The extra check is proposed, not a seventh measured configuration. Its implementation cost, extra abstentions and effectiveness beyond this batch have not been measured. [Pair C's analysis](analysis.md) keeps those limitations and tests sampling uncertainty. Even 0/20 observed errors has a Wilson 95% upper limit of about 16.1%; the advantage does not survive every uncertainty scenario.

## Accepted wrong consensus: C19

In the new 2-of-3 panel, GPT-120B and Ling return **0**; GPT-20B returns **1990**. The panel accepts 0 with two votes, while the independent reference is **1990 cents excluding VAT**. This demonstrates that two matching outputs can share a SQL mistake.

Both wrong queries restrict birth date to exactly `2001-09-25`. Completed age 25 on `2026-09-25` requires `birth_date > '2000-09-25' AND birth_date <= '2001-09-25'`. The equality excludes C002, born `2001-09-24`; the missing September product-D revenue is exactly **1990 cents**.

The diagnostic command above prints the complete faulty queries and reference query with their values. Its delta query is:

```sql
SELECT c.customer_id, c.birth_date,
       SUM(o.quantity_product * p.price) AS revenue_cents
FROM orders AS o
JOIN customers AS c ON c.customer_id = o.customer_id
JOIN product AS p ON p.product_id = o.product_id
WHERE o.date >= '2026-09-01 00:00:00' AND o.date < '2026-10-01 00:00:00'
  AND p.product_id = 'd'
  AND c.birth_date > '2000-09-25' AND c.birth_date <= '2001-09-25'
  AND c.birth_date <> '2001-09-25'
GROUP BY c.customer_id, c.birth_date
ORDER BY c.customer_id;
```

Observed delta: `C002 | 2001-09-24 | 1990`. Sources: [120B trace](../kit-td1/traces-td1.csv), C19, physical line 767; [day trace](traces-day-model.csv), C19, line 114; [reference](../kit-td1/reference-td1.csv), C19, line 20. The analysed evidence is the returned SQL, not the models' private reasoning.

C02 remains the TD2 example of a shared wrong answer (20B and Cohere both 0, reference 590320), but both TD2 panels reject that wrong value. It is not labelled an accepted wrong majority; see [TD2 report](../reports/td2.md).

## Integration and limits

The [three slides](slides-b.pptx) contain the six-model matrix, C19 with quorum outcomes, and the economic comparison with uncertainty. [Slide 3 sources](slide3-sources.md) connect each displayed number to its calculation. The [modified-case decision](modified-case.md) preserves this baseline and the same E/A assumptions.

Only twenty, related course questions are evaluated. The day model is replayed. Known references validate this benchmark, not arbitrary future requests. No zero-error guarantee, complete ranking of N/A costs, unmeasured human review, or actual deployment performance is inferred.

Technical cross-review and any unconfirmed human sign-off are recorded explicitly in [review-A.md](review-A.md), [review-B.md](review-B.md), and [review-C.md](review-C.md).
