# Technical verification of Part C

**Reviewer (B → C):** Ilias Hormatallah. **Part C authors:** Benoit Payet and Maximilien Studer. This review assignment was confirmed by Ilias Hormatallah on 11 December 2026.

**Verification method:** automated recalculation from the CSV totals using Decimal arithmetic and a separate Wilson-interval calculation, without importing the C calculator.

**Collective validation:** confirmed by a subgroup member on 11 December 2026 for DIA7, subgroup 5. The team is identified in the [README roster](../README.md#team-members).

**Validation of findings:** Group approval of the TD3 work was confirmed by Ilias Hormatallah on 11 December 2026; the numerical findings below have been technically verified. The technical findings have been addressed and their fixes checked. This records the reported group approval; it does not certify that each named reviewer personally executed the computational checks. The execution method is documented separately above.

**Version checked:** pre-review checkpoint `658308e6d035fe6f9c64b9fb9d5fcbb70d34dba5`. The subsequent review commit records these findings. This is a technical completion review, not a claim that a classroom review or push occurred at 15:30.

**Post-review checkpoint:** `363789abf61ca0cd32751fcacb4d09c3bd3dee8e`, containing the technical review records and completed corrections. Collective validation was subsequently recorded at `b05809c013a08788459748d86b205cce040a0d72`.

## Recomputed items

Sources: [analysis.md](analysis.md), [calcul-analyse-c.py](calcul-analyse-c.py), [configuration-comparison.csv](configuration-comparison.csv), and [cost-calculation.csv](cost-calculation.csv). Published reproduction command:

```powershell
python td3/calcul-analyse-c.py
```

The independent check read the CSV totals directly and used Decimal arithmetic for costs. It did not import the C calculator. Wilson intervals were obtained independently as the two roots of `n(p_hat-p)^2 <= z^2 p(1-p)`, with n = 20 and z = 1.96.

| Item | Independent result | Finding |
|---|---|---|
| 120B calls/question | 0.00802286 / 20 = 0.000401143 USD | Matches C |
| 20B calls/question | 0.00398162 / 20 = 0.000199081 USD | Matches C |
| Old quorum known subtotal/question | 0.02822526 / 20 = 0.001411263 USD | A partial cost, not the complete quorum cost |
| Main threshold at A = 2 | (0.001411263 − 0.000401143 + 0.2×2) / 0.05 = 8.0202024; add 20u+20h | Matches conditional equation |
| Fully priced 20B/120B threshold | (0.000401143 − 0.000199081)/(0.15−0.05) = 0.00202062 USD | Matches; unchecked baselines are not final customer routes |
| Equality at the 20B/120B threshold | 0.000199081 + 0.15×0.00202062 = 0.000401143 + 0.05×0.00202062 = 0.000502174 USD/question | Equal totals; 20B is cheaper below the threshold and 120B above it |
| Q observed advantage at E = 200 | u+h < 10.000401143 − 0.401411263 = 9.59898988 USD/question | Conditional only |
| Wilson, 0/20 errors | [0, 0.161130125495] | Matches, no zero-error guarantee |
| Wilson, 1/20 errors | [0.008881219433, 0.236135893513] | Matches |
| Wilson, 4/20 abstentions | [0.080656353271, 0.416021722026] | Matches |
| Wilson, 5/20 abstentions | [0.111860052789, 0.468705009958] | Matches |
| Adverse scenario | Q = 32.627436361987+u+h; S = 10.000401143 USD/question | The advantage fails even with u=h=0 |
| Both-error-upper scenario | Q = 33.059479806038+u+h; S = 47.227579845513 USD/question | A separate sensitivity scenario, not a joint confidence guarantee |

The exact `0.00202062` threshold compares 20B alone with 120B alone. It is distinct from the operational candidate's conditional threshold `8.0202024 + 20u + 20h`; the latter has no complete numerical value until the missing costs are known. Both checks use the same twenty-question denominator and preserve the documented limits.

## Findings and corrections

The earlier baseline at `31d5aaae27ccfa79a8548646be4b9d3e8448884a` used the incomplete quorum subtotal to present a single 8.02 USD threshold and an apparently robust favourable comparison. The completed C version explicitly carries u and h, keeps complete costs N/A and includes the adverse scenario. The independent calculations above confirm those corrections.

The observed frequencies refer to the quorum before the proposed additional deterministic check. C correctly says that the check's cost and effectiveness remain unmeasured; the review does not certify production performance or the cheapest admissible deployment.

**Conclusion for Part C:** no further numerical correction was identified. The tipping points, Wilson intervals and adverse scenario match the separate recalculation. Collective approval is recorded above. The limitations and conditional interpretation remain necessary parts of the result; missing measurements are not replaced with zero.
