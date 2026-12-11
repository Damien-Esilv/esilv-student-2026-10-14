#!/usr/bin/env python3
"""Pair A (TD 3, Step 1): compute calls, tokens, coverage, API-equivalent cost,
and real spend for each configuration on the data of the day (no network calls).

Run from the repository root:
    python3 td3/calcul-couts-a.py
"""
from __future__ import annotations

import csv
import importlib.util
import sys
from collections import defaultdict
from decimal import Decimal
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CASES = [f"C{i:02d}" for i in range(1, 21)]


def load_module(name: str, path: Path):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


def read_csv_with_lines(path: Path) -> list[dict]:
    path = path.resolve()
    with path.open(encoding="utf-8-sig", newline="") as handle:
        reader = csv.DictReader(handle)
        _ = reader.fieldnames
        rows = []
        while True:
            line_no = reader.line_num + 1
            try:
                row = next(reader)
            except StopIteration:
                return rows
            row["_file"] = path.relative_to(ROOT).as_posix()
            row["_line"] = line_no
            rows.append(row)


def load_prices(path: Path) -> dict[tuple[str, str], dict]:
    prices = {}
    for row in read_csv_with_lines(path):
        prices[(row["provider"], row["model_id"])] = row
    return prices


def load_attempts() -> dict[tuple[str, str, str], list[dict]]:
    """Load all real attempts per (case_id, provider, model_requested).

    - Keeps Qwen's HTTP 429 retries (multiple attempts in the same batch).
    - For Dots, `traces-td1.csv` contains two separate 20-question runs; keep
      only the retained primary run (the later-listed `traces-E.csv` batch,
      matching Pair B's selection) so attempts are not double-counted.
    - Adds `td3/traces-day-model.csv` (`nature == 'replay'`).
    """
    td1_rows = read_csv_with_lines(ROOT / "kit-td1/traces-td1.csv")
    by_key: dict[tuple[str, str, str], list[dict]] = defaultdict(list)

    dots_batches: dict[tuple[str, str, str], list[dict]] = defaultdict(list)
    for row in td1_rows:
        if row["nature"] != "real":
            continue
        key = (row["case_id"], row["provider"], row["model_requested"])
        if row["model_requested"].startswith("dots-studio/"):
            dots_batches[key].append(row)
        else:
            by_key[key].append(row)

    for key, batch_rows in dots_batches.items():
        # Retain the last row (matching Pair B's `selected[key] = row` rule).
        by_key[key].append(batch_rows[-1])

    day_rows = read_csv_with_lines(ROOT / "td3/traces-day-model.csv")
    for row in day_rows:
        if row["nature"] == "replay":
            key = (row["case_id"], row["provider"], row["model_requested"])
            by_key[key].append(row)

    return by_key


def fmt_dec(val: Decimal | None) -> str:
    if val is None:
        return "N/A"
    s = f"{val:.8f}".rstrip("0").rstrip(".")
    return s if s else "0"


def main() -> int:
    b_mod = load_module("td3_pair_b", ROOT / "td3/calcul-resultats-b.py")
    data = b_mod.build(use_case="customer", day_path=ROOT / "td3/traces-day-model.csv")
    prices = load_prices(ROOT / "td3/day-prices.csv")
    attempts_map = load_attempts()

    workshop = load_module("td3_workshop_a", ROOT / "kit-td1/atelier-vote.py")
    routing = load_module("td3_routing_a", ROOT / "kit-td1/atelier-routage.py")

    # Build per-configuration list of (case_id, (provider, model)) calls
    g20 = ("groq", "openai/gpt-oss-20b")
    g120 = ("groq", "openai/gpt-oss-120b")
    day_m = ("openrouter", "inclusionai/ling-3.0-flash-sante:free")

    configs_meta = [
        ("gpt20b-alone", "openai/gpt-oss-20b", "1", "real",
         {c: [g20] for c in CASES},
         "Groq Free plan (https://console.groq.com/docs/billing-faqs, 2026-10-05)"),
        ("gpt120b-alone", "openai/gpt-oss-120b", "1", "real",
         {c: [g120] for c in CASES},
         "Groq Free plan (https://console.groq.com/docs/billing-faqs, 2026-10-05)"),
        ("day-model-alone", "inclusionai/ling-3.0-flash-sante:free", "1", "replay",
         {c: [day_m] for c in CASES},
         "cost_native=0 in td3/traces-day-model.csv (replay)"),
        ("quorum-td2-2of3", "openai/gpt-oss-120b; cohere/north-mini-code:free; qwen/qwen3.8-27b", "2 of 3", "real",
         {c: list(workshop.PANEL_3) for c in CASES},
         "Groq Free plan (2026-10-05) + cost_native=0 for Cohere; HTTP 429 retries cost 0"),
        ("quorum-day-2of3", "openai/gpt-oss-120b; openai/gpt-oss-20b; inclusionai/ling-3.0-flash-sante:free", "2 of 3", "real + replay",
         {c: [g120, g20, day_m] for c in CASES},
         "Groq Free plan (2026-10-05) + cost_native=0 in td3/traces-day-model.csv (replay)"),
        ("routing-td2", "TD2 routing rule (customer): 2-of-3 on F1/F3, 3-of-5 on F2/F2b/Combinations", "2 of 3 / 3 of 5", "real",
         {item["case"]: [(r["provider"], r["model"]) for r in item["called_routes"]]
          for item in data["configurations"]["routing-td2"]["cases"]},
         "Groq Free plan (2026-10-05) + cost_native=0 for OpenRouter free routes; HTTP 429 retries cost 0"),
    ]

    cost_rows = []
    comp_rows = []

    for cfg_id, panel_desc, threshold, nature, calls_by_case, spend_ev in configs_meta:
        cfg_outcomes = data["configurations"][cfg_id]
        attempts_total = 0
        access_failures = 0
        known_usage = 0
        costed_attempts = 0
        unpriced_models = set()
        in_tok_total = 0
        out_tok_total = 0
        subtotal = Decimal("0")
        used_price_dates = set()
        used_price_sources = set()
        used_trace_files = set()
        missing_network_cost = False

        for case_id in CASES:
            for provider, model in calls_by_case[case_id]:
                rows = attempts_map.get((case_id, provider, model), [])
                if not rows:
                    raise ValueError(f"Missing trace rows for {cfg_id} {case_id} {provider}:{model}")
                for row in rows:
                    attempts_total += 1
                    used_trace_files.add(row["_file"])
                    http_status = (row.get("http_status") or "").strip()
                    tp = (row.get("tokens_prompt") or "").strip()
                    tc = (row.get("tokens_completion") or "").strip()
                    p_info = prices.get((provider, model))
                    if p_info is None:
                        raise ValueError(f"Missing price entry for {provider}:{model}")

                    if http_status != "200" or tp == "" or tc == "":
                        access_failures += 1
                        if http_status == "":
                            missing_network_cost = True
                        cost_rows.append({
                            "configuration": cfg_id,
                            "case_id": case_id,
                            "attempt_id": f"{row['_file']}:{row['_line']}",
                            "model_id": model,
                            "provider": provider,
                            "nature": row["nature"],
                            "input_tokens": "",
                            "output_tokens": "",
                            "native_cost_usd_ex_tax": row.get("cost_native", ""),
                            "paid_comparator": p_info["paid_route"],
                            "input_usd_ex_tax_per_million": p_info["input_usd_per_million"],
                            "output_usd_ex_tax_per_million": p_info["output_usd_per_million"],
                            "price_date": p_info["price_date"],
                            "price_source_url": p_info["price_source"],
                            "calculated_api_equivalent_usd_ex_tax": "0" if http_status else "N/A",
                            "evidence": f"HTTP {http_status} refusal before answer (0 cost)" if http_status else "network error without status",
                            "missing_fields": "tokens_prompt,tokens_completion",
                        })
                        continue

                    known_usage += 1
                    in_tok = int(tp)
                    # Groq tokens_completion already includes reasoning tokens; count once.
                    out_tok = int(tc)
                    in_tok_total += in_tok
                    out_tok_total += out_tok

                    in_p = p_info["input_usd_per_million"]
                    out_p = p_info["output_usd_per_million"]
                    if in_p != "N/A" and out_p != "N/A":
                        costed_attempts += 1
                        call_cost = (Decimal(in_tok) * Decimal(in_p) + Decimal(out_tok) * Decimal(out_p)) / Decimal("1000000")
                        subtotal += call_cost
                        used_price_dates.add(p_info["price_date"])
                        used_price_sources.add(p_info["price_source"])
                        calc_str = fmt_dec(call_cost)
                        missing_f = ""
                    else:
                        unpriced_models.add(model)
                        calc_str = "N/A"
                        missing_f = "paid_route_price"

                    cost_rows.append({
                        "configuration": cfg_id,
                        "case_id": case_id,
                        "attempt_id": f"{row['_file']}:{row['_line']}",
                        "model_id": model,
                        "provider": provider,
                        "nature": row["nature"],
                        "input_tokens": in_tok,
                        "output_tokens": out_tok,
                        "native_cost_usd_ex_tax": row.get("cost_native", ""),
                        "paid_comparator": p_info["paid_route"],
                        "input_usd_ex_tax_per_million": in_p,
                        "output_usd_ex_tax_per_million": out_p,
                        "price_date": p_info["price_date"],
                        "price_source_url": p_info["price_source"],
                        "calculated_api_equivalent_usd_ex_tax": calc_str,
                        "evidence": f"{row['_file']}:L{row['_line']}",
                        "missing_fields": missing_f,
                    })

        complete_api = (costed_attempts == known_usage) and not missing_network_cost
        api_total_str = fmt_dec(subtotal) if complete_api else "N/A"
        api_per_q_str = fmt_dec(subtotal / Decimal("20")) if complete_api else "N/A"
        subtotal_str = fmt_dec(subtotal) if costed_attempts > 0 else "N/A"
        coverage_str = f"{costed_attempts}/{known_usage}"

        limits = []
        if unpriced_models:
            limits.append(f"No documented paid route for: {', '.join(sorted(unpriced_models))}; subtotal covers Groq calls only.")
        if access_failures:
            limits.append(f"{access_failures} refused HTTP 429 attempt(s) cost 0 and carry no tokens.")
        if "replay" in nature:
            limits.append("Day-model lines are replayed (not live consumption of the day).")
        limits.append("20-question test bench; excludes human review labor.")

        comp_rows.append({
            "configuration": cfg_id,
            "panel": panel_desc,
            "threshold": threshold,
            "nature": nature,
            "attempts": attempts_total,
            "access_failures": access_failures,
            "known_usage_attempts": known_usage,
            "costed_attempts": costed_attempts,
            "coverage": coverage_str,
            "input_tokens": in_tok_total,
            "output_tokens": out_tok_total,
            "api_equivalent_usd_ex_tax": api_total_str,
            "known_subtotal_usd_ex_tax": subtotal_str,
            "api_equivalent_per_question_usd_ex_tax": api_per_q_str,
            "actual_spend_usd_ex_tax": "0",
            "actual_spend_evidence": spend_ev,
            "correct": cfg_outcomes["correct"],
            "incorrect": cfg_outcomes["incorrect"],
            "abstentions": cfg_outcomes["abstentions"],
            "price_date": "; ".join(sorted(used_price_dates)) if used_price_dates else "N/A",
            "price_source": "; ".join(sorted(used_price_sources)) if used_price_sources else "N/A",
            "trace_file": "; ".join(sorted(used_trace_files)),
            "limitations": " ".join(limits),
        })

    cost_fields = [
        "configuration", "case_id", "attempt_id", "model_id", "provider", "nature",
        "input_tokens", "output_tokens", "native_cost_usd_ex_tax", "paid_comparator",
        "input_usd_ex_tax_per_million", "output_usd_ex_tax_per_million",
        "price_date", "price_source_url", "calculated_api_equivalent_usd_ex_tax",
        "evidence", "missing_fields",
    ]
    with (ROOT / "td3/cost-calculation.csv").open("w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=cost_fields)
        w.writeheader()
        w.writerows(cost_rows)

    comp_fields = [
        "configuration", "panel", "threshold", "nature", "attempts", "access_failures",
        "known_usage_attempts", "costed_attempts", "coverage", "input_tokens", "output_tokens",
        "api_equivalent_usd_ex_tax", "known_subtotal_usd_ex_tax",
        "api_equivalent_per_question_usd_ex_tax", "actual_spend_usd_ex_tax",
        "actual_spend_evidence", "correct", "incorrect", "abstentions",
        "price_date", "price_source", "trace_file", "limitations",
    ]
    with (ROOT / "td3/configuration-comparison.csv").open("w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=comp_fields)
        w.writeheader()
        w.writerows(comp_rows)

    for r in comp_rows:
        print(f"{r['configuration']:16} | att={r['attempts']:3} fail={r['access_failures']} cov={r['coverage']:7} | "
              f"in={r['input_tokens']:6} out={r['output_tokens']:5} | api={r['api_equivalent_usd_ex_tax']:>10} "
              f"(sub={r['known_subtotal_usd_ex_tax']:>10}) spend={r['actual_spend_usd_ex_tax']} | "
              f"ok={r['correct']:2} err={r['incorrect']} abs={r['abstentions']}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
