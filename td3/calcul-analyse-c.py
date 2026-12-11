#!/usr/bin/env python3
"""Pair C: tipping points and 95 % Wilson intervals, from Pair A's tables.

No network call. Reads td3/configuration-comparison.csv and td3/cost-calculation.csv
(Pair A, prices of 2026-12-02 in td3/day-prices.csv) and prints every figure used in
td3/analysis.md.

Usage, from the repository root:
    python td3/calcul-analyse-c.py
"""
import csv
import math
from collections import defaultdict
from pathlib import Path

HERE = Path(__file__).resolve().parent
N = 20          # questions in the batch
E = 200.0       # USD per error, customer-facing figure (Lecture 3, slide 31)
A = 2.0         # USD per abstention (Lecture 3, slide 31)
Z = 1.96


def read(name):
    with open(HERE / name, encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f))


def wilson(k, n=N, z=Z):
    p = k / n
    centre = (p + z * z / (2 * n)) / (1 + z * z / n)
    half = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / (1 + z * z / n)
    return max(0.0, centre - half), min(1.0, centre + half)


def known_calls_per_question(conf):
    """Known API-equivalent per question: the full cost when coverage is complete,
    otherwise Pair A's known subtotal (priced calls only) divided by 20."""
    full = conf["api_equivalent_per_question_usd_ex_tax"]
    if full not in ("", "N/A"):
        return float(full), True
    return float(conf["known_subtotal_usd_ex_tax"]) / N, False


def unpriced_tokens(cost_rows, configuration):
    """Input/output tokens of the calls that have no dated paid price, per model."""
    out = defaultdict(lambda: [0, 0, 0])
    for r in cost_rows:
        if r["configuration"] != configuration:
            continue
        if r["calculated_api_equivalent_usd_ex_tax"] in ("", "N/A"):
            o = out[r["model_id"]]
            o[0] += 1
            o[1] += int(r["input_tokens"] or 0)
            o[2] += int(r["output_tokens"] or 0)
    return dict(out)


def main():
    confs = {r["configuration"]: r for r in read("configuration-comparison.csv")}
    costs = read("cost-calculation.csv")
    prices = {r["model_id"]: r for r in read("day-prices.csv")}

    print("== Configurations built from the five TD1 models (day-model rows left aside)")
    for key in ["gpt20b-alone", "gpt120b-alone", "quorum-td2-2of3", "routing-td2"]:
        c = confs[key]
        calls, complete = known_calls_per_question(c)
        loss = int(c["incorrect"]) / N * E + int(c["abstentions"]) / N * A
        tag = "complete" if complete else f"known subtotal, coverage {c['coverage']}"
        print(f"{key:18} correct {c['correct']:>2}  wrong {c['incorrect']:>2}  no answer {c['abstentions']:>2}"
              f"  calls/q {calls:.8f} ({tag})  error+abstention loss/q {loss:.2f}")

    # ---- Tipping point 1: 120B alone vs TD2 2-of-3 quorum, moving number E
    single, quorum = confs["gpt120b-alone"], confs["quorum-td2-2of3"]
    c1, _ = known_calls_per_question(single)
    c2, _ = known_calls_per_question(quorum)
    d_calls = c2 - c1
    d_wrong = int(single["incorrect"]) - int(quorum["incorrect"])      # errors avoided
    d_abst = int(quorum["abstentions"]) - int(single["abstentions"])   # abstentions added
    e_star = (d_calls + d_abst / N * A) / (d_wrong / N)
    print("\n== Tipping point 1: gpt-oss-120b alone vs TD2 2-of-3 quorum (120B / Cohere / Qwen)")
    print(f"extra calls per question (priced part) = {c2:.8f} - {c1:.8f} = {d_calls:.8f} USD")
    print(f"errors avoided {d_wrong}/20, abstentions added {d_abst}/20")
    print(f"{d_wrong}/20 x E = {d_calls:.8f} + {d_abst}/20 x {A:g}  ->  E* = {e_star:.4f} USD")

    # Sensitivity to the unpriced Cohere calls
    unpriced = unpriced_tokens(costs, "quorum-td2-2of3")
    print(f"unpriced calls in the quorum: {unpriced}")
    for label, pin, pout in [("Cohere priced like Qwen (dearest priced route)",
                              float(prices["qwen/qwen3.8-27b"]["input_usd_per_million"]),
                              float(prices["qwen/qwen3.8-27b"]["output_usd_per_million"])),
                             ("Cohere at 10 / 50 USD per million (methode-cout example)", 10.0, 50.0)]:
        extra = sum((i * pin + o * pout) / 1e6 for _, i, o in unpriced.values()) / N
        print(f"  {label}: +{extra:.8f} USD/q -> E* = {(d_calls + extra + d_abst / N * A) / (d_wrong / N):.4f} USD")
    cohere_max = d_wrong / N * E - d_abst / N * A - d_calls
    print(f"at E = {E:g}, the quorum stays cheaper while the unpriced calls cost < {cohere_max:.4f} USD per question")
    p_star = (d_calls + d_abst / N * A) / E
    print(f"other moving number, at E = {E:g}: 120B alone is cheaper only if its error rate < {p_star:.4%}"
          f" (1 wrong answer in {1 / p_star:,.0f}); measured 1/20 = 5 %")

    # ---- Tipping point 2: TD2 quorum vs routing, same wrong answers -> moving number A
    routing = confs["routing-td2"]
    c3, _ = known_calls_per_question(routing)
    print("\n== Comparison 2: TD2 2-of-3 quorum vs routing / customer")
    print(f"wrong answers {quorum['incorrect']} vs {routing['incorrect']}: E cancels out")
    print(f"abstentions {quorum['abstentions']} vs {routing['abstentions']}; priced calls/q {c2:.8f} vs {c3:.8f}"
          f" (routing - quorum = {c3 - c2:.8f})")
    print(f"unpriced calls in routing: {unpriced_tokens(costs, 'routing-td2')}")
    # quorum - routing = (c2 - c3) + (4 - 5)/20 x A  -> zero when A = (c2 - c3) / (1/20)
    a_star = (c2 - c3) / ((int(routing["abstentions"]) - int(quorum["abstentions"])) / N)
    print(f"equal totals when A = {a_star:.6f} USD (negative: no tipping point for A >= 0)")

    # ---- Tipping point 3: 120B alone vs routing, moving number E
    d_calls_r = c3 - c1
    e_star_r = (d_calls_r + int(routing["abstentions"]) / N * A) / (int(single["incorrect"]) / N)
    print(f"\n== 120B alone vs routing: 1/20 x E = {d_calls_r:.8f} + 5/20 x 2 -> E* = {e_star_r:.4f} USD (priced part)")

    # ---- Uncertainty
    print("\n== 95 % Wilson intervals (n = 20)")
    for label, k in [("120B alone, wrong", 1), ("TD2 quorum, wrong", 0), ("TD2 quorum, no answer", 4),
                     ("routing, no answer", 5)]:
        lo, hi = wilson(k)
        print(f"{label:24} {k}/20 = {k / N:.0%}  ->  {lo:.1%} to {hi:.1%}")

    q_hi = wilson(0)[1]
    s_hi = wilson(1)[1]
    a_hi = wilson(4)[1]
    print("\n== Decision read again at the upper bounds (E = 200, A = 2)")
    print(f"120B alone, observed 5 %:          {1 / N * E:.2f} USD/q of errors  (+ {c1:.6f} calls)")
    print(f"120B alone, upper bound {s_hi:.1%}:   {s_hi * E:.2f} USD/q of errors")
    print(f"quorum, upper bound {q_hi:.1%} wrong:  {q_hi * E:.2f} USD/q of errors + {4 / N * A:.2f} abstentions")
    print(f"quorum, upper bounds on both:      {q_hi * E:.2f} + {a_hi * A:.2f} = {q_hi * E + a_hi * A:.2f} USD/q")
    p_q_max = (1 / N * E + c1 - c2 - 4 / N * A) / E
    print(f"quorum stays cheaper than 120B at 5 % while its own error rate < {p_q_max:.2%}")


if __name__ == "__main__":
    main()
