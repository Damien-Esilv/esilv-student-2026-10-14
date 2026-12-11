# TD3 - Modified case: GPT-120B withdrawn

**DIA7 — subgroup 5.** The fact in [modified-case-en.md](modified-case-en.md) is applied to every route to `openai/gpt-oss-120b`. Each question sent to it becomes one pre-answer HTTP 404 refusal, counted as an attempt with zero tokens and zero cost. The panel sizes and thresholds stay fixed. No provider is called.

## 1. New table and reproduction

```powershell
python td3/calcul-cas-modifie.py --report td3/modified-case.md
python td3/calcul-cas-modifie.py --json
```

The first command rebuilds the [second configuration table](modified-case-table.csv), [its attempt-level evidence](modified-case-cost-calculation.csv), and this report. The second prints every outcome, call plan and economic component without writing files. The [baseline table](configuration-comparison.csv) and [initial decision](decision.md) are preserved separately.

| Configuration | Correct / wrong / abstention | Scenario attempts | Refusals | Cost coverage | API total (USD) | Known API subtotal (USD) | Actual spend (USD) |
|---|---|---:|---:|---|---:|---:|---:|
| gpt20b-alone | 17 / 3 / 0 | 20 | 0 | 20/20 | 0.00398162 | 0.00398162 | N/A |
| gpt120b-alone | 0 / 0 / 20 | 20 | 20 | 0/0 | 0 | 0 | 0 |
| day-model-alone | 18 / 2 / 0 | 20 | 0 | 0/20 | N/A | N/A | 0 |
| quorum-td2-2of3 | 11 / 0 / 9 | 65 | 26 | 19/39 | N/A | 0.0202024 | N/A |
| quorum-day-2of3 | 15 / 0 / 5 | 60 | 20 | 20/40 | N/A | 0.00398162 | N/A |
| routing-td2 | 11 / 0 / 9 | 89 | 26 | 29/59 | N/A | 0.02263182 | N/A |

Coverage is costed / known-usage attempts. 0/0 is undefined, not 100%. The 89 routing calls include **four policy-prescribed Claude fallbacks without observed responses or usage**; they are not claimed as live calls. Their costs remain N/A. Reported token totals sum the known counters and are incomplete for these four calls.

## 2. New decision with unchanged assumptions

**Customer-facing revenue figure; E = 200 USD/error; A = 2 USD/abstention.** These remain the adopted Lecture 3 educational assumptions, not measured business losses. `Total/question = API calls/question + (wrong/20)*200 + (abstention/20)*2`.

| Configuration | Consequence terms (USD/question) | Full API cost/question | Total/question on API basis |
|---|---:|---:|---:|
| gpt20b-alone | (3/20)*200 + (0/20)*2 = 30 | 0.000199081 | 30.000199081 |
| gpt120b-alone | (0/20)*200 + (20/20)*2 = 2 | 0 | 2 |
| day-model-alone | (2/20)*200 + (0/20)*2 = 20 | N/A | N/A |
| quorum-td2-2of3 | (0/20)*200 + (9/20)*2 = 0.9 | N/A | N/A |
| quorum-day-2of3 | (0/20)*200 + (5/20)*2 = 0.5 | N/A | N/A |
| routing-td2 | (0/20)*200 + (9/20)*2 = 0.9 | N/A | N/A |

**Provisional recommendation: the fixed day-model 2-of-3 panel, with an independent deterministic check before releasing a customer figure.** With 120B absent, both remaining members (20B and Ling) must agree; 120B is neither removed from n nor replaced by an alias. Disagreement or a failed check produces abstention/manual handling. Its observed 15 correct / 0 wrong / 5 abstentions is preferable on consequence loss to the old panel’s 11 / 0 / 9, but the complete economic ranking remains conditional.

Let **u** be the old panel’s unchanged, unknown Cohere API cost/question; **v** the unknown day-model API cost/question; and **h_old**, **h_new** the costs of the respective additional independent checks. These are parameters, not measured prices.

- Old fixed panel: `0.00101012 + u + 0.9 + h_old` USD/question.
- Day fixed panel: `0.000199081 + v + 0.5 + h_new` USD/question.
- Choose the day panel on this observed-outcome cost criterion only if `v - u + h_new - h_old < 0.400811039` USD/question.

- Against the all-abstention 120B line (2 USD/question), the day candidate is cheaper only if `v + h_new < 1.499800919` USD/question, with the observed outcome frequencies held fixed.

Until the missing costs and control effectiveness are measured, this is a candidate with better observed answer coverage, not a proved cheapest deployment. Neither the 20B-only line nor the now-refusing 120B-only line is an unchecked customer solution. The day-model row alone also retains two wrong values.

## 3. Difference explained for all six lines

| Configuration | Baseline correct / wrong / abstention | Modified | Explanation |
|---|---|---|---|
| gpt20b-alone | 17 / 3 / 0 | 17 / 3 / 0 | No 120B call: answers, calls and API cost are unchanged. |
| gpt120b-alone | 19 / 1 / 0 | 0 / 0 / 20 | All 20 answers become zero-cost 404 refusals: 20 abstentions; zero revenue is never substituted for missing output. |
| day-model-alone | 18 / 2 / 0 | 18 / 2 / 0 | No 120B call: the same supplied replay and its missing exact-model paid comparator remain. |
| quorum-td2-2of3 | 16 / 0 / 4 | 11 / 0 / 9 | 20 zero-cost refusals replace 120B answers; Cohere and Qwen must agree to reach k=2. Five additional abstentions; six existing Qwen 429 refusals retained. |
| quorum-day-2of3 | 19 / 1 / 0 | 15 / 0 / 5 | 120B cannot vote; only 20B/day agreements reach k=2. C19 changes from accepted wrong zero to abstention. C02, C08, C11, C18 and C19 abstain. |
| routing-td2 | 15 / 0 / 5 | 11 / 0 / 9 | The unchanged choose() uses Claude on F2 after the refused primary, and 20B on F2b. Fixed checking panels are still applied; first/fallback answers already in a panel are counted once. Four extra unmeasured Claude calls and four additional abstentions. |

The recommendation therefore moves from the old quorum to the day quorum **conditionally**. Two useful cost differences must be distinguished:

1. Keeping the old quorum costs **+0.499598857 USD/question** on the observed batch: +0.50 consequence loss (five more abstentions) minus 0.000401143 of removed 120B calls. The unchanged Cohere component cancels. This comparison assumes the same additional check cost; it does not fill either full cost with zero.
2. Switching from the initial recommended old quorum to the modified day quorum changes cost by **0.098787818 + v - u + h_new - h_old USD/question**. The complete numerical change is **N/A** until those unknowns are resolved; the known consequence part rises from 0.40 to 0.50 USD/question.

This counterfactual reuses retained observations and replay. It does not measure a new live run. In the four F2 cases (C02,C08,C09,C11), Claude has no trace, but its answer is outside the fixed 3-of-5 panel: that panel lacks three matching votes and abstains regardless of the unknown Claude value. No success, cost or independent vote is invented for it.

All totals use the same twenty-question denominator, same use case and same price evidence. The extra deterministic control is a proposal, not a measured seventh configuration. Zero observed errors remains compatible with nonzero risk; see [the uncertainty analysis](analysis.md). Actual spend remains separate from API-equivalent cost.
