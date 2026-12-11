# TD3 - Technical verification of Part A

**Reviewers (C → A):** Benoit Payet and Maximilien Studer. **Part A authors:** Malo Gervaise and Damien Catau. This review assignment was confirmed by Ilias Hormatallah on 11 December 2026.

**Verification method:** automated recalculation from original trace rows and dated prices, using separate scripts without calling or importing A's calculation functions.

**Collective validation:** confirmed by a subgroup member on 11 December 2026 for DIA7, subgroup 5. The team is identified in the [README roster](../README.md#team-members).

**Validation of findings:** Group approval of the TD3 work was confirmed by Ilias Hormatallah on 11 December 2026; the numerical findings below have been technically verified. The technical findings have been addressed and their fixes checked. This records the reported group approval; it does not certify that each named reviewer personally executed the computational checks. The execution method is documented separately above.

**Date and group:** 2026-12-11, DIA7, subgroup 5.

**Version:** pre-review checkpoint `658308e6d035fe6f9c64b9fb9d5fcbb70d34dba5`. The working-tree addition of the explicit withdrawal-scenario zero-cost provenance was also checked. The exact CSV hashes below identify the bytes reviewed; this is not a claim that a historical classroom checkpoint was pushed.

**Post-review checkpoint:** `363789abf61ca0cd32751fcacb4d09c3bd3dee8e`, containing the technical review records and completed corrections. Collective validation was subsequently recorded at `b05809c013a08788459748d86b205cce040a0d72`.

## What was recomputed

The review independently read the original trace CSVs and dated price rows with Python's `csv` and `decimal` standard-library modules. It did **not** call or import A's calculation functions to obtain the independent costs. It rebuilt the six baseline panels and the six modified panels, retained each relevant attempt, applied the stated fixed voting thresholds, and compared the results with both exported summary tables and both per-attempt tables.

Sources were `kit-td1/traces-td1.csv`, the explicitly selected primary Dots batch `td1/raw-traces/traces-E.csv`, `td3/traces-day-model.csv`, and `td3/day-prices.csv`. For routing, F1/F3 use the fixed 2-of-3 panel; F2/F2b/Combinations use the fixed 3-of-5 panel. The modified case replaces each 120B call with one prescribed HTTP 404 refusal and retains the four unmeasured Claude fallback calls on C02, C08, C09 and C11. No provider was called and no result for Claude was invented.

**Result:** all **270 baseline per-configuration attempt records and 274 modified records** matched the independently selected source rows, counters, prices, calculated API costs and native-cost conventions. These are configuration-level records: a source attempt reused in two configurations is counted in each configuration, not described as two new live calls.

## 1. One call, recomputed from its trace

- Model and case: `groq:openai/gpt-oss-120b`, C01.
- Original trace: `kit-td1/traces-td1.csv:L663`.
- Input: 638 tokens; completion: 101 tokens. Completion is used once; reasoning is not added again.
- Price: `td3/day-prices.csv:L2`, dated 2026-12-02, input 0.33 and output 0.71 USD per million tokens, with the Groq model-price source recorded in that row.

```text
(638 * 0.33 + 101 * 0.71) / 1,000,000
= (210.54 + 71.71) / 1,000,000
= 0.00021054 + 0.00007171
= 0.00028225 USD, excluding tax
```

This agrees with A's README and its per-attempt table. The empty original `cost_native` field does **not** prove free access, so native spend remains N/A for this call.

## 2. Baseline table: independent results

Token sums include answered attempts even if their SQL or value is wrong. Coverage is priced attempts / attempts with known usage, not accuracy. API totals below cover twenty questions.

| Configuration | Attempts / refusals | Coverage | Input / output tokens | Full API cost (USD) | Known subtotal (USD) | Native spend |
|---|---:|---:|---:|---:|---:|---:|
| 20B alone | 20 / 0 | 20/20 | 12814 / 5009 | 0.00398162 | 0.00398162 | N/A |
| 120B alone | 20 / 0 | 20/20 | 12814 / 5344 | 0.00802286 | 0.00802286 | N/A |
| Day model alone | 20 / 0 | 0/20 | 12958 / 2527 | N/A | N/A | 0 |
| Old quorum | 65 / 6 | 39/59 | 35976 / 10217 | N/A | 0.02822526 | N/A |
| Day quorum | 60 / 0 | 40/60 | 38586 / 12880 | N/A | 0.01200448 | N/A |
| Routing | 85 / 6 | 49/79 | 48344 / 16587 | N/A | 0.03065468 | N/A |

All six rows agree with `configuration-comparison.csv:L2-L7`. Full known API costs per question use division by 20; the displayed CSV values are rounded to eight decimals. Incomplete API totals and their per-question values remain N/A. A line with no priced answered call, such as the day model, is not presented as a zero-cost API estimate.

The independently recomputed correct / wrong / abstained counts were respectively **17/3/0, 19/1/0, 18/2/0, 16/0/4, 19/1/0, 15/0/5**. Every row sums to twenty. Reference values were consulted after the value counts used for voting.

## 3. Modified case and unknown fallbacks

| Configuration | Scenario attempts / refusals | Coverage | Known input / output tokens | Full API cost (USD) | Known subtotal (USD) | Correct / wrong / abstained |
|---|---:|---:|---:|---:|---:|---:|
| 20B alone | 20 / 0 | 20/20 | 12814 / 5009 | 0.00398162 | 0.00398162 | 17 / 3 / 0 |
| 120B alone | 20 / 20 | 0/0 | 0 / 0 | 0 | 0 | 0 / 0 / 20 |
| Day model alone | 20 / 0 | 0/20 | 12958 / 2527 | N/A | N/A | 18 / 2 / 0 |
| Old quorum | 65 / 26 | 19/39 | 23162 / 4873 | N/A | 0.02020240 | 11 / 0 / 9 |
| Day quorum | 60 / 20 | 20/40 | 25772 / 7536 | N/A | 0.00398162 | 15 / 0 / 5 |
| Routing | 89 / 26 | 29/59 | 35530 / 11243 | N/A | 0.02263182 | 11 / 0 / 9 |

All six rows agree with `modified-case-table.csv:L2-L7`. The withdrawn model's zero API/native costs follow the **specified counterfactual refusal**, not a new invoice or live measurement. The modified table now says so explicitly. Its coverage 0/0 is undefined; it is not 100%.

The four Claude entries in `modified-case-cost-calculation.csv` cite `kit-td1/atelier-routage.py:L58`. They have no observed response or token counters, API and native spend remain N/A, and they are labelled `unmeasured policy scenario`. They increase the routing scenario call count from 85 to 89, but not known-usage or priced-attempt counts. Consequently, 35530/11243 are sums of **known** counters, not a complete token estimate for all 89 calls.

The fixed five-member checking panel lacks three equal values on those four F2 cases even without using Claude. Claude is outside that panel, so its unknown answer cannot be counted as an independent sixth vote or used to change the abstention verdict. This is consistent with the unchanged policy and the report's stated limit.

## 4. Refusal and missing-data boundary checks

After the independent recalculation, A's `price_attempt` helper was tested separately with synthetic boundary inputs. These tests checked the implementation's treatment of unknowns; they were not used as the independent cost source.

| Input, with no SQL, value or counters | API cost | Native cost | Usage / priced attempt |
|---|---:|---:|---|
| HTTP 429, refused before answer | 0 | 0 | Unknown counters; not in known-usage or priced counts |
| HTTP 404, refused before answer | 0 | 0 | Unknown counters; not in known-usage or priced counts |
| HTTP 500 | N/A | N/A | Unknown; zero consumption is not established |
| HTTP 200 without counters or native cost | N/A | N/A | Unknown; success alone does not establish zero consumption |
| Missing HTTP status and counters | N/A | N/A | Unknown; not silently free |

All five assertions passed. The six recorded HTTP 429 refusals in the old quorum and routing remain in attempts. Their source rows have no answer or usage counters. The supplied OpenRouter native zeros remain zeros; an undocumented exact-model paid route still gives an API equivalent of N/A. A generic Groq Free-plan page is correctly insufficient to infer this account's native spending.

## 5. Findings and fixes

| Finding | Status / fix |
|---|---|
| C01 hand calculation, all twelve summary rows and all 544 attempt records | No numerical mismatch found; no arithmetic fix requested. |
| API equivalence versus actual spend | Verified that the finalized baseline keeps five native totals N/A and the day replay at native zero. The earlier unproved all-zero assumption is not retained. |
| Zero spending on the withdrawn-only scenario lacked explicit summary provenance at the checkpoint | The working-tree change now states `zero charge specified by the withdrawal scenario, not a live invoice`; reviewed and accepted as a provenance clarification, not a new measured charge. |
| Four Claude fallback calls lack measurements | Correctly preserved as unknowns. No fix is to replace them with zero, a guessed price or a fabricated response. |
| Slide 3 routing map omitted the direct primary-Dots source path | Reported to the slide author; `td1/raw-traces/traces-E.csv` is now named explicitly and the exclusion of merged/additional Dots records is clear. Correction verified. |
| Full API totals remain unavailable for four configurations | This is an evidence limitation, not an arithmetic defect. The decision must stay conditional; a known subtotal cannot establish a full economic ranking. |
| Collective validation | DIA7, subgroup 5 approval confirmed through a subgroup member; the team roster and scope of this collective acceptance are recorded above. |

The summary-provenance fixes were integrated separately from the computational checks and recorded in the subsequent review commit.

**Conclusion for Part A:** no numerical mismatch was found across the twelve summary rows and 544 per-configuration attempt records. The withdrawal-cost provenance and primary-Dots source-link corrections were checked. Collective approval is recorded above; unknown prices, native spending and fallback measurements retain their stated limits.

## 6. Commands and exact source version

Commands were run from the repository root. The independent all-row check used `@' ... '@ | python -` with only `csv`, `decimal`, `pathlib`, `collections` and `hashlib`: it rebuilt the selections from source traces, multiplied tokens by dated prices, checked per-attempt source identifiers and native conventions, and asserted all summary fields. It did not import `calcul-couts-a.py` or use its generated totals as expected values.

This short independent hand-calculation command reproduces the required call directly:

```powershell
@'
import csv
from decimal import Decimal as D
with open('kit-td1/traces-td1.csv', encoding='utf-8-sig', newline='') as f:
    t = next(r for r in csv.DictReader(f)
             if r['case_id'] == 'C01'
             and r['model_requested'] == 'openai/gpt-oss-120b'
             and r['nature'] == 'real')
with open('td3/day-prices.csv', encoding='utf-8-sig', newline='') as f:
    p = next(r for r in csv.DictReader(f)
             if r['provider'] == 'groq'
             and r['model_id'] == 'openai/gpt-oss-120b')
value = (D(t['tokens_prompt'])*D(p['input_usd_per_million'])
         + D(t['tokens_completion'])*D(p['output_usd_per_million'])) / 1000000
assert value == D('0.00028225')
print(value)
'@ | python -

git rev-parse HEAD
Get-FileHash -Algorithm SHA256 td3/configuration-comparison.csv,td3/cost-calculation.csv,td3/modified-case-table.csv,td3/modified-case-cost-calculation.csv | Format-List Path,Hash
```

SHA-256 values of the reviewed CSV files:

| File | SHA-256 |
|---|---|
| `configuration-comparison.csv` | `54522b577b3c5e32a15cacae78e25268dcee8064d81d66697f66b93718bc1212` |
| `cost-calculation.csv` | `caf0562fdb708fe00c44237ec956c6dbdee5952111aac5a53b17b440c81db4d6` |
| `modified-case-table.csv` | `77e54a52a2cfd024fde6f1d661bf7f56965a7144f8ae4dc4834cb9c8339f97fc` |
| `modified-case-cost-calculation.csv` | `60df75d3476f9cb4d5d9326756f4d4de003b21f5d6d7b915fce80ed67ef11305` |

## 7. Slide 3 figure-to-source links

The following links in `slide3-sources.md` were checked independently against the source records and Decimal arithmetic, without importing C's calculator. This checks the evidence map; visual validation of the final PPTX is performed separately by its author.

| Figure and map line | Source chain checked | Independent finding |
|---|---|---|
| 120B API **0.000401**, map L48 | Summary L3 -> cost rows L22-L41 -> retained trace counters and `day-prices.csv:L2` | `(12814*0.33 + 5344*0.71)/1,000,000/20 = 0.000401143`; rounding is correct. All twenty cost records have the correct configuration. |
| Old quorum coverage **39/59**, map L59 | Summary L5 -> cost rows L62-L126 -> original traces, including six Qwen refusals | 65 attempts, 59 with usage, 39 priced; the six zero-cost refusals are not included in the known-usage denominator. |
| Conditional threshold **8.0202024 + 20(u+h)**, map L83 | Summary L3/L5 and their exact batch costs, with error counts 1/20 versus 0/20 and abstentions 0/20 versus 4/20 | `(0.02822526/20 - 0.00802286/20 + 0.4)/0.05 = 8.0202024`; unknown costs add `(u+h)/0.05 = 20(u+h)`. The full numeric threshold remains N/A. |
| Wilson upper **16.1%**, map L87 | Old quorum `incorrect=0`, denominator 20 in summary L5 | Independently solve the zero-count Wilson bound: `1.96^2/(20+1.96^2) = 0.161130125494933226`; rounding is correct. |
| Adverse **32.63 + u+h**, map L88 | The same upper bound, old quorum known API component and observed 4/20 abstentions | `0.001411263 + 200*0.161130125494933226 + 0.4 = 32.627436361986645`; plus the unknown u+h. Comparator is `10.000401143`. This scenario removes the economic advantage even at u=h=0. |

One provenance correction was requested from the slide author and verified after application: the routing input-map row now names `td1/raw-traces/traces-E.csv` explicitly for the primary Dots calls and states that merged/additional Dots records are excluded. No displayed numeric change was needed.
