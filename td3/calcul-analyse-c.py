#!/usr/bin/env python3
"""Reproduce Pair C figures as JSON, without network calls or file writes.
Run: python td3/calcul-analyse-c.py
Optional u/h values are labelled hypotheses, not measured prices or check results.
"""
import argparse
import csv
import json
import math
from collections import Counter, defaultdict
from decimal import Decimal
from pathlib import Path

HERE = Path(__file__).resolve().parent
N, Z = 20, 1.96
E, A = Decimal("200"), Decimal("2")
NA = "N/A"
SINGLE, SMALL = "gpt120b-alone", "gpt20b-alone"
QUORUM, ROUTING = "quorum-td2-2of3", "routing-td2"


def read_csv(name):
    """Keep physical CSV line numbers, including multiline quoted records."""
    with (HERE / name).open(encoding="utf-8-sig", newline="") as stream:
        reader = csv.DictReader(stream)
        _ = reader.fieldnames
        previous = reader.line_num
        result = []
        for row in reader:
            row["_source"] = f"td3/{name}:L{previous + 1}"
            previous = reader.line_num
            result.append(row)
    return result


def wilson(count, n=N, z=Z):
    p = count / n
    centre = (p + z * z / (2 * n)) / (1 + z * z / n)
    half = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / (1 + z * z / n)
    return {"count": count, "n": n, "observed_rate": p,
            "lower": max(0.0, centre - half), "upper": min(1.0, centre + half)}


def known_calls(row):
    """Return the known part and completeness; never relabel a subtotal."""
    full = row["api_equivalent_usd_ex_tax"]
    if full not in ("", NA):
        return Decimal(full) / N, True
    subtotal = row["known_subtotal_usd_ex_tax"]
    return (Decimal(subtotal) / N if subtotal not in ("", NA) else None), False


def attempt_key(row):
    return tuple(row[k] for k in ("attempt_id", "model_id", "provider", "case_id",
                                  "input_tokens", "output_tokens"))


def build_analysis(u=None, h=None, scenario_source=None):
    configs = {row["configuration"]: row for row in read_csv("configuration-comparison.csv")}
    attempts = read_csv("cost-calculation.csv")
    prices = read_csv("day-prices.csv")
    grouped = defaultdict(list)
    for row in attempts:
        grouped[row["configuration"]].append(row)

    overview, evidence = {}, {}
    for key, row in configs.items():
        correct, wrong, absent = (int(row[k]) for k in ("correct", "incorrect", "abstentions"))
        if correct + wrong + absent != N:
            raise ValueError(f"{key}: outcomes must sum to {N}")
        known, complete = known_calls(row)
        loss = Decimal(wrong) / N * E + Decimal(absent) / N * A
        overview[key] = {
            "correct": correct, "incorrect": wrong, "abstentions": absent,
            "nature": row["nature"], "coverage": row["coverage"],
            "known_api_call_component_per_question_usd": float(known) if known is not None else NA,
            "api_call_total_per_question_usd": float(known) if complete else NA,
            "error_and_abstention_component_usd": float(loss),
            "api_basis_total_per_question_usd": float(known + loss) if complete else NA,
            "actual_spend_total_usd": row["actual_spend_usd_ex_tax"],
            "actual_spend_evidence": row["actual_spend_evidence"],
            "source": row["_source"],
        }
        used = grouped[key]
        if len(used) != int(row["attempts"]):
            raise ValueError(f"{key}: attempt rows do not match Pair A's summary")
        subtotal = sum((Decimal(r["calculated_api_equivalent_usd_ex_tax"])
                        for r in used if r["calculated_api_equivalent_usd_ex_tax"] not in ("", NA)), Decimal(0))
        if known is not None and abs(subtotal / N - known) > Decimal("0.000000001"):
            raise ValueError(f"{key}: priced attempt subtotal does not match the summary")
        models = {r["model_id"] for r in used}
        evidence[key] = {
            "summary": row["_source"],
            "cost_rows": [r["_source"] for r in used],
            "trace_rows": list(dict.fromkeys(r["evidence"] for r in used)),
            "prices": [{k: p[k] for k in ("model_id", "price_date", "price_source", "status", "_source")}
                       for p in prices if p["model_id"] in models],
        }

    cs, s_complete = known_calls(configs[SINGLE])
    cm, m_complete = known_calls(configs[SMALL])
    cq, q_complete = known_calls(configs[QUORUM])
    cr, _ = known_calls(configs[ROUTING])
    if not s_complete or not m_complete or cq is None or cr is None:
        raise ValueError("This comparison needs priced 20B/120B and known quorum/routing subtotals")
    unknown_models = {r["model_id"] for r in grouped[QUORUM]
                      if r["calculated_api_equivalent_usd_ex_tax"] in ("", NA)}
    if q_complete or unknown_models != {"cohere/north-mini-code:free"}:
        raise ValueError("Parameter u changed meaning: update the equations before reusing them")

    sw = Decimal(configs[SINGLE]["incorrect"]) / N
    qw = Decimal(configs[QUORUM]["incorrect"]) / N
    sa = Decimal(configs[SINGLE]["abstentions"]) / N
    qa = Decimal(configs[QUORUM]["abstentions"]) / N
    dw = sw - qw
    if dw <= 0:
        raise ValueError("The stated direction requires fewer observed errors for the quorum")
    difference = cq - cs + (qa - sa) * A
    floor = difference / dw
    budget = dw * E - difference
    q_ceiling = (cs + sw * E + sa * A - cq - qa * A) / E
    s_threshold = difference / E
    unpriced = [r for r in grouped[QUORUM] if r["model_id"] in unknown_models]
    parameters = {
        "u": "Unknown Cohere API-equivalent call cost averaged over all 20 questions; nonnegative, not measured",
        "h": "Additional proposed independent-check cost averaged over all 20 questions; nonnegative, not measured",
        "scope": "h represents only a hypothetical operating cost; no improvement in error or abstention rates is assumed",
    }
    primary = {
        "configuration_S": SINGLE, "configuration_Q": QUORUM,
        "baseline_warning": "S is an unchecked measurement baseline, not an admissible final customer configuration without a required check",
        "T_S": f"{cs} + ({sw})*E + ({sa})*A",
        "T_Q_as_traced": f"{cq} + u + ({qw})*E + ({qa})*A",
        "T_Q_with_proposed_check_cost": f"{cq} + u + h + ({qw})*E + ({qa})*A",
        "threshold_E_expression_at_A2": f"{floor} + {1 / dw}*u + {1 / dw}*h",
        "threshold_lower_bound_E_usd": float(floor),
        "threshold_full_value_E_usd": NA,
        "side_condition": "Q is cheaper above its full conditional threshold; S is cheaper below it. The lower-bound threshold alone cannot decide the side while u or h is unknown",
        "u_plus_h_must_be_less_than_at_E200_usd": float(budget),
        "quorum_error_rate_ceiling_expression_at_E200": f"{q_ceiling} - (u+h)/200",
        "single_error_rate_threshold_expression_at_E200": f"{s_threshold} + (u+h)/200",
        "unknown_cohere_calls": len(unpriced),
        "unknown_cohere_input_tokens": sum(int(r["input_tokens"] or 0) for r in unpriced),
        "unknown_cohere_output_tokens": sum(int(r["output_tokens"] or 0) for r in unpriced),
        "sources": [configs[SINGLE]["_source"], configs[QUORUM]["_source"],
                    "evidence.gpt120b-alone", "evidence.quorum-td2-2of3"],
    }
    if u is not None and h is not None:
        primary["supplied_scenario_only"] = {
            "origin": scenario_source, "u": float(u), "h": float(h),
            "threshold_E_usd": float(floor + (u + h) / dw),
            "Q_cost_at_observed_rates_usd": float(cq + u + h + qw * E + qa * A),
            "not_a_measurement": True,
        }

    # Supplementary numeric threshold using two fully priced baselines.
    mw = Decimal(configs[SMALL]["incorrect"]) / N
    ma = Decimal(configs[SMALL]["abstentions"]) / N
    priced_threshold = (cs - cm + (sa - ma) * A) / (mw - sw)
    priced_pair = {
        "configurations": [SMALL, SINGLE], "moving_quantity": "E", "A": float(A),
        "equation": f"{cm} + {mw}*E + {ma}*A = {cs} + {sw}*E + {sa}*A",
        "threshold_E_usd": float(priced_threshold),
        "below": "20B has the lower measured API-basis total",
        "above": "120B has the lower measured API-basis total",
        "customer_warning": "Both are unchecked baselines. This exact threshold is not a recommendation to deliver an unchecked customer figure",
        "sources": [configs[SMALL]["_source"], configs[SINGLE]["_source"]],
    }

    # Verify call inclusion before cancelling a shared unknown price.
    q_counter = Counter(attempt_key(r) for r in grouped[QUORUM])
    r_counter = Counter(attempt_key(r) for r in grouped[ROUTING])
    missing, extras = q_counter - r_counter, r_counter - q_counter
    extra_models = Counter()
    for key, count in extras.items():
        extra_models[key[1]] += count
    same_errors = configs[QUORUM]["incorrect"] == configs[ROUTING]["incorrect"]
    extra_abs = (Decimal(configs[ROUTING]["abstentions"]) - Decimal(configs[QUORUM]["abstentions"])) / N
    dominance = not missing and same_errors and cr >= cq and extra_abs >= 0
    routing_comparison = {
        "quorum_attempts": sum(q_counter.values()), "routing_attempts": sum(r_counter.values()),
        "routing_contains_every_quorum_attempt": not missing,
        "extra_attempts_by_model": dict(extra_models),
        "known_extra_calls_per_question_usd": float(cr - cq),
        "extra_abstention_frequency": float(extra_abs),
        "routing_minus_quorum_expression": f"{cr - cq} + v + {extra_abs}*A",
        "v_definition": "Nonnegative unknown cost per question of the additional Dots calls; identical Cohere calls cancel",
        "raw_quorum_not_more_expensive_for_A_nonnegative": dominance,
        "scope": "Dominance concerns traced configurations. It extends to extra checks only if Q's additional check cost is no greater than routing's",
        "sources": ["evidence.quorum-td2-2of3", "evidence.routing-td2"],
    }

    intervals = {
        "single_wrong": wilson(int(configs[SINGLE]["incorrect"])),
        "quorum_wrong": wilson(int(configs[QUORUM]["incorrect"])),
        "quorum_abstention": wilson(int(configs[QUORUM]["abstentions"])),
        "routing_abstention": wilson(int(configs[ROUTING]["abstentions"])),
    }
    qhi, shi = intervals["quorum_wrong"]["upper"], intervals["single_wrong"]["upper"]
    ahi = intervals["quorum_abstention"]["upper"]
    q_adverse = float(cq) + qhi * float(E) + float(qa * A)
    q_both = float(cq) + qhi * float(E) + ahi * float(A)
    s_observed = float(cs + sw * E + sa * A)
    s_upper = float(cs) + shi * float(E) + float(sa * A)
    sensitivity = {
        "quorum_error_upper_single_observed": {
            "Q_known_component_plus_u_h_usd": q_adverse, "Q_complete_cost_usd": NA,
            "S_cost_usd": s_observed,
            "conclusion": "The observed advantage fails in this adverse scenario, even when u=h=0",
        },
        "both_error_uppers_and_quorum_abstention_upper": {
            "Q_known_component_plus_u_h_usd": q_both, "Q_complete_cost_usd": NA,
            "S_cost_usd": s_upper,
            "Q_cheaper_only_if_u_plus_h_below_usd": s_upper - q_both,
            "conclusion": "An alternative scenario, not a simultaneous 95% confidence bound on the cost difference and not proof of robustness",
        },
        "control_warning": "Error frequencies describe existing votes before the proposed extra check; its effectiveness has not been measured",
    }
    return {
        "schema_version": 1, "use_case": "Revenue figure displayed to a business customer",
        "N": N, "E_usd": float(E), "A_usd": float(A),
        "assumption_origin": "Lecture 3, slide 31; adopted classroom examples",
        "cost_basis": "API equivalent; actual spend stays separate and is never added",
        "parameters": parameters, "configurations": overview,
        "primary_conditional_comparison": primary,
        "fully_priced_baseline_comparison": priced_pair,
        "quorum_vs_routing": routing_comparison,
        "wilson_95": intervals, "upper_bound_sensitivity": sensitivity,
        "decision_scope": "The old quorum plus an independent check is an operational candidate, not a proven global cost optimum. The adverse scenario invalidates a claim of robust economic superiority",
        "day_model_scope": "Day-model rows remain in the six-configuration overview. C's focal comparisons use the existing TD2 panel; a replay is not a new independent live observation. B must still compare the day configurations",
        "evidence": evidence,
    }


def nonnegative_decimal(text):
    try:
        value = Decimal(text)
        if not value.is_finite() or value < 0:
            raise ValueError
    except Exception as error:
        raise argparse.ArgumentTypeError("Expected a finite nonnegative decimal") from error
    return value


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--json", action="store_true", help="JSON is the default output")
    parser.add_argument("--cohere-cost-per-question", type=nonnegative_decimal, default=None)
    parser.add_argument("--check-cost-per-question", type=nonnegative_decimal, default=None)
    parser.add_argument("--scenario-source", help="Required origin for optional hypothetical u and h")
    args = parser.parse_args()
    if args.cohere_cost_per_question is not None or args.check_cost_per_question is not None:
        if args.cohere_cost_per_question is None or args.check_cost_per_question is None or not args.scenario_source:
            parser.error("Supply both hypothetical u/h costs and --scenario-source, or leave all three unset")
    result = build_analysis(args.cohere_cost_per_question, args.check_cost_per_question, args.scenario_source)
    print(json.dumps(result, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
