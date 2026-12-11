# TD3 - Technical verification of Pair B's decision

**Reviewers (A → B):** Malo Gervaise and Damien Catau. **Part B author:** Ilias Hormatallah. This review assignment was confirmed by Ilias Hormatallah on 11 December 2026.

**Verification method:** automated recalculation using separate scripts and read-only SQL, without importing the production vote or Pair B functions.

**Collective validation:** confirmed by a subgroup member on 11 December 2026 for DIA7, subgroup 5. The team is identified in the [README roster](../README.md#team-members).

**Validation of findings:** Group approval of the TD3 work was confirmed by Ilias Hormatallah on 11 December 2026; the numerical findings below have been technically verified. The technical findings have been addressed and their fixes checked. This records the reported group approval; it does not certify that each named reviewer personally executed the computational checks. The execution method is documented separately above.

**Date:** 2026-12-11. **Pre-review source commit:** `658308e6d035fe6f9c64b9fb9d5fcbb70d34dba5`.

**Post-review checkpoint:** `363789abf61ca0cd32751fcacb4d09c3bd3dee8e`, containing the technical review records and completed corrections. Collective validation was subsequently recorded at `b05809c013a08788459748d86b205cce040a0d72`.

**Scope:** the accepted wrong consensus on C19, all six baseline and modified outcome counts, E = 200 / A = 2 consequence terms, unknown-cost propagation, the baseline economic decision and the modified-case economic comparison. Expected decisions below were recalculated directly from the raw CSVs with a separate frequency counter, without importing the production vote or Pair B functions. Group acceptance of these findings is recorded above, separately from this computational method.

## What was recomputed and found

### C19: an accepted wrong consensus

Read the retained final attempts directly, excluding the alternate Dots experiment and taking Dots from `td1/raw-traces/traces-E.csv`. Keep wrong but executed numeric values as votes; reject missing/error outputs, not the number zero. Count matching numbers independently before comparing the selected number with the reference.

| C19 evidence | Physical CSV start line | SQL result, cents excluding VAT |
|---|---:|---:|
| `kit-td1/traces-td1.csv`, GPT-120B | 767 | 0 |
| `kit-td1/traces-td1.csv`, GPT-20B | 895 | 1990 |
| `td3/traces-day-model.csv`, Ling | 114 | 0 |
| `kit-td1/reference-td1.csv` | 20 | 1990 |

All three returned SQL queries and the reference were executed independently against `kit-td1/data/boutique.sqlite` using `mode=ro` and `PRAGMA query_only=ON`. The baseline day panel accepts 0 with two votes, so it is wrong. After withdrawal the proposals are missing / 1990 / 0: the unchanged k = 2 panel abstains.

Both faulty birth-date predicates reduce to equality with 2001-09-25. This is not the complete-age-25 interval on 2026-09-25, which is `2000-09-25 < birth_date <= 2001-09-25`. An independently executed customer delta returns exactly `C002 | 2001-09-24 | 1990`. This explains the entire difference for both queries. Pair B's `--diagnostic-c19` output matched this independent execution.

**Finding:** the C19 explanation and accepted-wrong-consensus label in [decision.md](decision.md) are correct. C02 is correctly kept as the earlier shared-wrong-value example; it is not mislabelled as an accepted wrong TD2 majority.

### All six configurations and economic consequence terms

The following counts were recomputed from the retained raw values using a separate `collections.Counter`, fixed 2/3 and 3/5 thresholds and the family-to-panel rule. The counter never receives reference values. The modified check replaces every 120B proposal with no vote, without shrinking n or k. Reference comparison follows the decision.

| Configuration | Baseline correct/wrong/none | Baseline loss USD/question | Modified correct/wrong/none | Modified loss USD/question |
|---|---|---:|---|---:|
| 20B alone | 17/3/0 | 30 | 17/3/0 | 30 |
| 120B alone | 19/1/0 | 10 | 0/0/20 | 2 |
| Day model alone | 18/2/0 | 20 | 18/2/0 | 20 |
| Old 2-of-3 panel | 16/0/4 | 0.4 | 11/0/9 | 0.9 |
| Day 2-of-3 panel | 19/1/0 | 10 | 15/0/5 | 0.5 |
| Customer routing | 15/0/5 | 0.5 | 11/0/9 | 0.9 |

Every row sums to twenty. Each loss was independently evaluated with `Decimal`: `(wrong * 200 + none * 2) / 20`. These agree with both configuration CSVs, Pair B's JSON, [decision.md](decision.md), the modified engine's JSON and [modified-case.md](modified-case.md).

Baseline full API-basis totals are 30.000199081 for 20B and 10.000401143 for 120B; all four other totals remain N/A. Modified full totals are 30.000199081 for 20B and 2 for the all-abstaining 120B line; all four others remain N/A. Full table costs were divided by 20 before adding losses, rather than using the rounded per-question CSV display. A known subtotal was never substituted for a full cost. Actual spend was not added to API-equivalent cost.

For routing, the existing policy prescribes four unmeasured Claude fallbacks on F2 and 20B on F2b after refusal. The four F2 fixed 3-of-5 panels lack three matching values, so all four abstain regardless of Claude's unknown response. The report explicitly distinguishes 89 scenario calls from observed live calls, leaves those unknown costs as N/A, and does not invent a Claude response or successful check.

**Finding:** all twelve outcome rows, consequence terms and N/A totals agree. The baseline and modified recommendations are conditional candidates with a proposed deterministic check; neither report claims a measured cheapest deployment or measured effectiveness of that extra check.

### Baseline economic decision at E = 200 and A = 2

Checking C19 establishes a vote outcome. To also check Part B's economic decision, independently read the unrounded batch costs and outcome counts from [configuration-comparison.csv](configuration-comparison.csv), rows `gpt120b-alone` and `quorum-td2-2of3`:

```text
120B baseline:
T_S = 0.00802286 / 20 + (1/20)*200 + (0/20)*2
    = 10.000401143 USD/question

Old quorum with the proposed additional check:
T_Q = 0.02822526 / 20 + u + h + (0/20)*200 + (4/20)*2
    = 0.401411263 + u + h USD/question

T_Q < T_S if and only if u + h < 9.59898988 USD/question
```

Here `u` is the unknown Cohere API-equivalent cost per question and `h` is the unmeasured cost of the additional independent check. **Finding:** the arithmetic agrees with [decision.md](decision.md) and [analysis.md](analysis.md). It supports the conditional recommendation, not an unconditional ranking: neither unknown is replaced by zero. The 120B line is an unchecked measurement baseline, not an approved customer-facing route, and the effect of the proposed additional check remains unmeasured.

### Modified-case deltas and switching condition

Independently read `known_subtotal_usd_ex_tax` from the two CSVs and divide by 20:

```text
Baseline old-panel known calls/question = 0.02822526 / 20 = 0.001411263
Modified old-panel known calls/question = 0.0202024 / 20 = 0.00101012
Modified day-panel known calls/question = 0.00398162 / 20 = 0.000199081

Keeping old panel:
(0.00101012 + 0.9) - (0.001411263 + 0.4) = +0.499598857

Switching from baseline old panel to modified day panel:
(0.000199081 + 0.5) - (0.001411263 + 0.4) = +0.098787818
Full change = 0.098787818 + v - u + h_new - h_old

Modified day panel versus modified old panel:
(0.00101012 + 0.9) - (0.000199081 + 0.5) = 0.400811039
Day panel is cheaper iff v - u + h_new - h_old < 0.400811039
```

Here u and v are the unknown Cohere and day-model call costs/question; h_old and h_new are additional-check costs. The same-panel delta cancels u only because the same Cohere calls remain; it assumes the same check cost. The switch's complete numerical delta is N/A. These equations keep observed outcome frequencies fixed; they do not prove that the proposed checks leave abstentions unchanged on future traffic.

**Finding:** all three requested numbers, signs and inequality directions are exact. As a further sensitivity comparison, the modified all-abstention line costs 2 USD/question; the day-panel cost-only scenario beats it only if `v + h_new < 1.499800919`. This is a useful additional condition, not an established bound on those missing costs or an error in the reported old-versus-new comparison. The integrator added this comparison to the generator and report after the review; both additions were checked, including the computed threshold and its inequality direction.

## Findings and fixes

1. **No numerical correction to Pair B was needed:** C19, all outcome counts, consequences, full-cost N/A propagation and the three economic comparisons passed independent recalculation.
2. **Provenance-label issue fixed and rechecked:** at the reviewed commit, the withdrawn-120B row's `actual_spend_evidence` cell in `modified-case-table.csv` was empty. The attempt-level evidence correctly states that the scenario imposes a zero charge. The aggregation filter in `calcul-couts-a.py` accepted text containing `native` or `cost_native`, but the newer scenario label contained neither. The integrator extended the filter to retain `withdrawal scenario` and regenerated the CSV. Recheck confirmed the summary now says `zero charge specified by the withdrawal scenario, not a live invoice`, while the amount remains 0. This changes no numerical result. It is an evidence-format issue in A, found while checking B's inputs.
3. **Collective validation confirmed:** DIA7, subgroup 5 has approved the final TD3 work, as reported by a subgroup member. This closes the group-approval record; the distinction between collective acceptance and individual recalculation is stated above.

**Conclusion for Part B:** no further numerical correction was identified. The C19 diagnosis, the twelve configuration outcomes and the economic comparisons match the retained evidence. Missing full costs and unmeasured checks remain explicit, so the operational recommendation stays conditional.

SQL checks were read-only and did not call a model provider or modify source data.

## Reproduction and source identity

From the repository root, these read-only commands reproduce the production evidence that was compared with the independent calculations above:

```powershell
git rev-parse HEAD
python -B td3/calcul-resultats-b.py --costs td3/configuration-comparison.csv
python -B td3/calcul-resultats-b.py --case C19
python -B td3/calcul-resultats-b.py --diagnostic-c19
python -B td3/calcul-cas-modifie.py --json
```

The independent economic arithmetic can also be repeated without importing either production calculator:

```powershell
@'
import csv
from decimal import Decimal as D
from pathlib import Path
def read(name):
    with (Path('td3') / name).open(encoding='utf-8-sig', newline='') as f:
        return {r['configuration']: r for r in csv.DictReader(f)}
b = read('configuration-comparison.csv')
m = read('modified-case-table.csv')
def known(r): return D(r['known_subtotal_usd_ex_tax']) / 20
def loss(r): return (D(r['incorrect']) * 200 + D(r['abstentions']) * 2) / 20
q, n = 'quorum-td2-2of3', 'quorum-day-2of3'
print(known(m[q]) + loss(m[q]) - known(b[q]) - loss(b[q]))
print(known(m[n]) + loss(m[n]) - known(b[q]) - loss(b[q]))
print(known(m[q]) + loss(m[q]) - known(m[n]) - loss(m[n]))
'@ | python -B -
```

Expected output: `0.499598857`, `0.098787818`, `0.400811039`. The independent raw-value counter and read-only SQL check were also executed during this review; they are described above to distinguish them from merely rerunning Pair B's implementation.

SHA-256 identities at the reviewed checkpoint (these identify the reviewed version, not later fixes):

| Source | SHA-256 |
|---|---|
| `td3/calcul-resultats-b.py` | `0d490c7b1cbbb79edf5d469e6eab3692c36c423e7df271e8d4be6661a01e8403` |
| `td3/calcul-cas-modifie.py` | `c43d51dc67c3d33a9d7237036248fedc1eb585bd85cd6a6541f0ed44ba43a479` |
| `kit-td1/traces-td1.csv` | `ea229031ab282b318861b3d7c89aa521c7da97fd5485c235b7a7fae1c8b74767` |
| `td1/raw-traces/traces-E.csv` | `f72809b83be5dcd01ccb038ccc8a87a7e37023fa758c6281548a544a9b2ee355` |
| `td3/traces-day-model.csv` | `84528bbdc243a163351dab1d0261626e307815339a879c411c7b7461963c4add` |
| `kit-td1/reference-td1.csv` | `4bcff05a15aa16d0c969d97603b13c5f361f09635bff6edb5953b729db1b6a8c` |
| `kit-td1/data/boutique.sqlite` | `0077e235adc2ca647b484e3083c98a6d7cae3ef3655ce366a299caf13398fec2` |

The SQLite hash was unchanged after execution. HEAD remained the stated pre-review commit during the checks.
