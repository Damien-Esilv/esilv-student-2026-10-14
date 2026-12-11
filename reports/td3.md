# TD3 — Quantifying and deciding

**ESILV, DIA7 — subgroup 5.** The purpose is to compare observed reliability with the cost of calls, errors and abstentions, then reconsider the decision when a model becomes unavailable. We reuse the twenty TD1 questions, their independently checked references, TD2 voting/routing code, and the instructor's day files. No new provider batch was needed.

## Data and method

The day data comprise [dated prices](../td3/day-prices.csv), the [Ling replay CSV](../td3/traces-day-model.csv) and [JSONL](../td3/traces-day-model.jsonl), and the [withdrawal specification](../td3/modified-case-en.md). The Groq prices are dated **2026-12-02**; earlier kit tariffs are not substituted. The original files remain unchanged.

The five-model TD1 experiment contains 100 final cells. Costs retain the attempts behind those cells, including retries. The primary Dots batch is explicitly selected; its extra later batch is retained separately. The independent reference is consulted after a vote, never used to manufacture agreement.

We distinguish:

- **API equivalent:** token counters multiplied by the paid-route input/output prices. Groq reasoning tokens are already included in completion tokens, so they are not added a second time.
- **Actual spend:** an explicit native charge or established billing evidence. Missing native Groq amounts and a general Free-plan documentation link do not establish this account's spending; those aggregates remain N/A.
- **Known subtotal and coverage:** a complete API total is N/A when an exact-model paid comparator is missing. Coverage is costed attempts divided by attempts with known usage, not successful answers.
- **Outcome:** correct, wrong or abstention, over the same twenty questions. An HTTP refusal is not an answer of zero. A successful SQL result of zero is a value to check against the reference.

## Pair A: reconstruct calls and costs

[The calculator](../td3/calcul-couts-a.py) produces [attempt-level costs](../td3/cost-calculation.csv) and [the six-configuration table](../td3/configuration-comparison.csv).

| Configuration | Correct / wrong / abstention | Attempts | Refusals | Cost coverage | Complete API cost (USD, batch) |
|---|---|---:|---:|---|---:|
| GPT-20B alone | 17 / 3 / 0 | 20 | 0 | 20/20 | 0.00398162 |
| GPT-120B alone | 19 / 1 / 0 | 20 | 0 | 20/20 | 0.00802286 |
| Ling alone, supplied replay | 18 / 2 / 0 | 20 | 0 | 0/20 | N/A |
| Old 2-of-3 quorum | 16 / 0 / 4 | 65 | 6 | 39/59 | N/A |
| Day 2-of-3 quorum | 19 / 1 / 0 | 60 | 0 | 40/60 | N/A |
| TD2 routing, customer usage | 15 / 0 / 5 | 85 | 6 | 49/79 | N/A |

For example, 39/59 means that 39 known-usage attempts have an exact paid-route price; the other 20 do not. It does not mean twenty questions or token counters were lost. The old panel's known API subtotal is **0.02822526 USD**. Its six proven Qwen HTTP 429 refusals remain attempts with zero cost. The complete cost is still N/A because Cohere's exact paid equivalent is undocumented.

The [TD3 README](../td3/README.md) recomputes C01/120B by hand: `(638×0.33 + 101×0.71)/1,000,000 = 0.00028225 USD`. Every aggregate has per-attempt source pointers.

## Pair B: use case, observed outcomes and decision

The chosen use is **a revenue figure displayed to a business customer**. We adopt Lecture 3's educational assumptions **E = 200 USD per error** and **A = 2 USD per abstention**. They express more severe consequences for a wrong customer figure than for a delayed/manual answer; they are not measured losses from a real shop.

`Total/question = call cost/question + (wrong/20)×E + (abstention/20)×A`.

The six consequence terms are **30, 10, 20, 0.40, 10 and 0.50 USD/question**, in the table's order. Complete API-basis totals are **30.000199081** for 20B and **10.000401143** for 120B; the other four remain N/A. These are comparisons, not authorization to deliver unchecked customer figures.

[The decision report](../td3/decision.md) provisionally favours the old quorum plus an independent deterministic check. A missing quorum or failed check produces abstention/manual handling, including on fallback. This proposed additional control is not a seventh measured configuration; its cost and effect on errors/abstentions need measurement. The incomplete prices prevent a proved global cost ranking.

**C19 is an accepted wrong consensus.** The day panel receives 0 from 120B, 0 from Ling, and 1990 from 20B; it accepts 0. Both wrong SQL queries select only customers born on 25 September 2001 instead of the full completed-age window. The diagnostic isolates **C002, born 24 September 2001, 1990 cents**. Its commands, complete SQL and trace lines are in [decision.md](../td3/decision.md). This analyses returned SQL, not private reasoning. C02 remains the TD2 shared-error example; both old TD2 panels returned its correct reference, so it is not mislabelled a false majority.

## Pair C: tipping points and uncertainty

[The analysis](../td3/analysis.md) and [its calculator](../td3/calcul-analyse-c.py) keep unknown prices explicit. For the old quorum, let `u` be the unknown Cohere API cost/question and `h` the extra proposed check cost/question. Against the 120B-only comparator, at A = 2:

`E* = 8.0202024 + 20u + 20h`.

The bare 8.02 USD value is a lower bound with u = h = 0, not a fully measured threshold. At E = 200 the observed-cost advantage requires `u+h < 9.59898988 USD/question`. A separate fully priced 20B/120B baseline comparison gives **E* = 0.00202062 USD**, without making either unchecked baseline a suitable customer policy.

Wilson 95% intervals with n = 20 give **0–16.1%** for 0 errors and **0.9–23.6%** for 1 error. At the old quorum's error upper bound while the single-model error frequency remains observed, the costs become **32.627436362 + u+h** versus **10.000401143 USD/question**: the advantage fails. A scenario putting both at their upper bounds is shown separately and is not a joint 95% guarantee.

The sample is small, related by question family and not drawn from real traffic. Observed zero errors, agreement between models and a complete JSON shape do not establish future correctness.

## Modified case: all routes to 120B are withdrawn

The [second table](../td3/modified-case-table.csv), [attempt evidence](../td3/modified-case-cost-calculation.csv), [calculator](../td3/calcul-cas-modifie.py) and [decision](../td3/modified-case.md) apply the supplied counterfactual. The baseline remains separately available.

| Configuration | Modified correct / wrong / abstention |
|---|---|
| 20B alone | 17 / 3 / 0 |
| 120B alone | 0 / 0 / 20 |
| Ling alone | 18 / 2 / 0 |
| Old 2-of-3 quorum | 11 / 0 / 9 |
| Day 2-of-3 quorum | 15 / 0 / 5 |
| Customer routing | 11 / 0 / 9 |

Every question sent to 120B contributes one zero-cost 404 refusal. We keep n and k unchanged, and do not replace the withdrawn model with another access route. The existing routing rule prescribes four Claude fallbacks without measured traces: these are labelled unmeasured scenario calls. Their answers, usage and costs are not invented. The fixed checking panels abstain on those four cases regardless of the unknown outside-panel answer.

The modified recommendation provisionally moves to the fixed day quorum with an independent check, conditional on its missing cost relative to the old quorum. Keeping the old quorum adds **0.499598857 USD/question** on observed outcomes, because five extra abstentions add 0.50 while removed 120B calls save 0.000401143; the unchanged unknown Cohere cost cancels. Switching policies has an incomplete total delta, shown symbolically in the modified decision rather than labelled zero.

## Checks, contributions and hand-in

The [three slides](../td3/slides-b.pptx) present the required matrix, wrong consensus and economic comparison. [Slide 3 sources](../td3/slide3-sources.md) links each displayed figure to commands, trace rows and dated prices. Full rebuilding instructions are in [td3/README.md](../td3/README.md).

The confirmed TD3 assignments are: Malo Gervaise and Damien Catau for A (calls and costs), Ilias Hormatallah for B (decisions, SQL and slides), and Benoit Payet and Maximilien Studer for C (thresholds and uncertainty). Integration preserves both baseline and modified evidence. The full team roster and review cycle are in [README.md](../README.md).

Technical verification is documented in [review-A.md](../td3/review-A.md), [review-B.md](../td3/review-B.md), and [review-C.md](../td3/review-C.md), with reproducible computational checks, findings and completed fixes. Ilias Hormatallah confirmed the review cycle: Malo Gervaise and Damien Catau reviewed B; Ilias Hormatallah reviewed C; Benoit Payet and Maximilien Studer reviewed A. He also confirmed the group's approval of the TD3 work on 11 December 2026; the numerical findings have been technically verified. Review A includes both the C19 vote and the conditional economic decision; review B checks the exact 20B/120B threshold and distinguishes it from the conditional quorum threshold; review C checks the C01 call cost against tokens and dated prices. Each review retains the pre-review and post-review commits and records group acceptance separately from the execution method of the computational checks. [The model-evaluation prompt record](../docs/prompts.md) documents the prompts sent to the evaluated models.

The earlier baseline is retained at commit `31d5aaae27ccfa79a8548646be4b9d3e8448884a`; no current correction is presented as a historical 15:30 push. Before hand-in, push the final version and put the public repository URL, full submitted commit hash and report link at that hash in Moodle. This repository does not certify that Moodle submission has occurred.
