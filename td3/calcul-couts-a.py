#!/usr/bin/env python3
"""TD3 Pair A: reproducible costs and coverage, without any network call.

python td3/calcul-couts-a.py             # retained baseline
python td3/calcul-couts-a.py --modified  # second, counterfactual table

build_tables(modified=False) is a read-only API: rows (six configurations),
calls (one record per counted attempt) and outcomes (Pair B's evidence structure).
"""
from __future__ import annotations

import argparse
import csv
import importlib.util
import sys
from collections import Counter, defaultdict
from decimal import Decimal, InvalidOperation
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CASES = [f"C{i:02d}" for i in range(1, 21)]
DOTS = "dots-studio/dots-3-note-preview:free"
PRIMARY_DOTS = "td1/raw-traces/traces-E.csv"
G20 = ("groq", "openai/gpt-oss-20b")
G120 = ("groq", "openai/gpt-oss-120b")
DAY = ("openrouter", "inclusionai/ling-3.0-flash-sante:free")
COST_FIELDS = [
    "configuration", "case_id", "attempt_id", "model_id", "provider", "nature",
    "input_tokens", "output_tokens", "native_cost_usd_ex_tax", "paid_comparator",
    "input_usd_ex_tax_per_million", "output_usd_ex_tax_per_million", "price_date",
    "price_source_url", "calculated_api_equivalent_usd_ex_tax", "evidence", "missing_fields",
]
COMPARISON_FIELDS = [
    "configuration", "panel", "threshold", "nature", "attempts", "access_failures",
    "known_usage_attempts", "costed_attempts", "coverage", "input_tokens", "output_tokens",
    "api_equivalent_usd_ex_tax", "known_subtotal_usd_ex_tax",
    "api_equivalent_per_question_usd_ex_tax", "actual_spend_usd_ex_tax",
    "actual_spend_evidence", "correct", "incorrect", "abstentions", "price_date",
    "price_source", "trace_file", "limitations",
]


def load_module(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


def read_csv_with_lines(path):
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
            rows.append(dict(row, _file=path.relative_to(ROOT).as_posix(), _line=line_no))


def load_prices(path):
    return {(r["provider"], r["model_id"]): r for r in read_csv_with_lines(path)}


def load_attempts():
    """Each CSV record is one call, not its cumulative 'attempts' counter.

    Exclude both merged Dots experiments, then read ALL attempts from its
    explicit primary source. Decisions use the final attempt, costs every one.
    """
    by_key = defaultdict(list)
    sources = (
        ("kit-td1/traces-td1.csv", lambda r: r["nature"] == "real" and r["model_requested"] != DOTS),
        (PRIMARY_DOTS, lambda r: r["nature"] == "real" and r["model_requested"] == DOTS),
        ("td3/traces-day-model.csv", lambda r: r["nature"] == "replay"),
    )
    for path, keep in sources:
        for row in read_csv_with_lines(ROOT / path):
            if keep(row):
                by_key[(row["case_id"], row["provider"], row["model_requested"])].append(row)
    return by_key


def fmt_dec(value):
    if value is None:
        return "N/A"
    return f"{value:.8f}".rstrip("0").rstrip(".") or "0"


def decimal_or_none(value):
    if value in (None, "", "N/A"):
        return None
    try:
        number = Decimal(str(value))
    except InvalidOperation as exc:
        raise ValueError(f"Invalid cost or price: {value!r}") from exc
    if not number.is_finite() or number < 0:
        raise ValueError("Costs and prices must be finite and nonnegative.")
    return number


def usage(row):
    values = (row.get("tokens_prompt"), row.get("tokens_completion"))
    if any(v in (None, "", "N/A") for v in values):
        return None
    numbers = tuple(int(v) for v in values)
    if any(n < 0 for n in numbers):
        raise ValueError("Token counters must be nonnegative integers.")
    return numbers


def proven_refusal(row):
    # A generic HTTP 500/network failure is NOT proof of zero consumption.
    return (str(row.get("http_status", "")).strip() in {"401", "402", "403", "404", "429"}
            and all(row.get(k) in (None, "") for k in
                    ("sql", "value", "tokens_prompt", "tokens_completion")))


def price_attempt(row, price=None):
    """Keep unknown API cost, native spend and access failure distinct."""
    price = price or {}
    status = str(row.get("http_status") or "").strip()
    unmeasured = row.get("_unmeasured", False)
    counters = usage(row)
    refusal = proven_refusal(row)
    reasons, missing = [], []
    if refusal:
        api = Decimal(0)
        reasons.append(f"HTTP {status}: proved refusal before answer; zero tokens/cost")
    elif counters is None:
        api = None
        missing.extend(["tokens_prompt", "tokens_completion"])
        reasons.append("policy-prescribed fallback, not measured or sent by this replay" if unmeasured else
                       "usage unknown; neither HTTP 200 nor an unproved error establishes zero consumption")
    else:
        ip = decimal_or_none(price.get("input_usd_per_million"))
        op = decimal_or_none(price.get("output_usd_per_million"))
        if ip is None or op is None:
            api = None
            missing.append("paid_route_price")
        else:
            # Completion already includes reasoning tokens; do not add them again.
            api = (counters[0] * ip + counters[1] * op) / Decimal(1_000_000)
    native = decimal_or_none(row.get("cost_native"))
    if native is not None:
        reasons.append("zero charge specified by the withdrawal scenario, not a live invoice"
                       if row.get("nature") == "counterfactual" and refusal else "cost_native reported by source")
    elif refusal:
        native = Decimal(0)
        reasons.append("proved refusal: native cost 0")
    else:
        missing.append("native_cost_evidence")
        reasons.append("native spend unknown; the group's historical Free-plan assertion is not account billing evidence"
                       if row.get("provider") == "groq" else "native spend unknown")
    return dict(api=api, native=native, usage=counters,
                costed=counters is not None and api is not None,
                failure=not unmeasured and status != "200", refusal=refusal,
                unmeasured=unmeasured, reasons=reasons, missing=missing)


def configuration_metadata(data, workshop):
    return [
        ("gpt20b-alone", G20[1], "1", "real", {c: [G20] for c in CASES}),
        ("gpt120b-alone", G120[1], "1", "real", {c: [G120] for c in CASES}),
        ("day-model-alone", DAY[1], "1", "replay", {c: [DAY] for c in CASES}),
        ("quorum-td2-2of3", "; ".join(m for _, m in workshop.PANEL_3), "2 of 3", "real",
         {c: list(workshop.PANEL_3) for c in CASES}),
        ("quorum-day-2of3", "; ".join(m for _, m in [G120, G20, DAY]), "2 of 3", "real + replay",
         {c: [G120, G20, DAY] for c in CASES}),
        ("routing-td2", "TD2 routing rule (customer): 2-of-3 on F1/F3, 3-of-5 on F2/F2b/Combinations",
         "2 of 3 / 3 of 5", "real",
         {r["case"]: [(c["provider"], c["model"]) for c in r["called_routes"]]
          for r in data["configurations"]["routing-td2"]["cases"]}),
    ]


def build_tables(modified=False):
    """Compute without writing. Both tables retain identical columns."""
    b_mod = load_module("td3_pair_b_for_costs", ROOT / "td3/calcul-resultats-b.py")
    data = b_mod.build(use_case="customer", day_path=ROOT / "td3/traces-day-model.csv")
    workshop = load_module("td3_workshop_a", ROOT / "kit-td1/atelier-vote.py")
    attempts_map = load_attempts()
    if modified:
        engine = load_module("td3_modified_engine", ROOT / "td3/calcul-cas-modifie.py")
        data, attempts_map = engine.build(data, attempts_map, b_mod, workshop)
    prices = load_prices(ROOT / "td3/day-prices.csv")
    cost_rows, comparison = [], []
    for cfg, panel, threshold, nature, calls_by_case in configuration_metadata(data, workshop):
        assessed, unpriced, dates, urls, sources, native_proofs = [], set(), set(), set(), set(), set()
        config_calls = []
        refusals = Counter()
        for case in CASES:
            for provider, model in calls_by_case[case]:
                rows = attempts_map.get((case, provider, model), [])
                if not rows:
                    raise ValueError(f"Missing call evidence for {cfg} {case} {provider}:{model}")
                price = prices.get((provider, model), {})
                for row in rows:
                    result = price_attempt(row, price)
                    assessed.append(result)
                    sources.add(row["_file"])
                    if result["refusal"]:
                        refusals[row["http_status"]] += 1
                    if result["usage"] is not None and result["api"] is None:
                        unpriced.add(model)
                    if result["costed"]:
                        dates.add(price["price_date"])
                        urls.add(price["price_source"])
                    native_proofs.update(reason for reason in result["reasons"]
                                         if "native" in reason or "withdrawal scenario" in reason)
                    item = dict(configuration=cfg, case_id=case,
                        attempt_id=f"{row['_file']}:{row['_line']}:{case}:{provider}:{model}",
                        model_id=model, provider=provider, nature=row["nature"],
                        input_tokens=result["usage"][0] if result["usage"] is not None else "",
                        output_tokens=result["usage"][1] if result["usage"] is not None else "",
                        native_cost_usd_ex_tax=fmt_dec(result["native"]),
                        paid_comparator=price.get("paid_route", "N/A"),
                        input_usd_ex_tax_per_million=price.get("input_usd_per_million", "N/A"),
                        output_usd_ex_tax_per_million=price.get("output_usd_per_million", "N/A"),
                        price_date=price.get("price_date", "N/A"),
                        price_source_url=price.get("price_source", "N/A"),
                        calculated_api_equivalent_usd_ex_tax=fmt_dec(result["api"]),
                        evidence=f"{row['_file']}:L{row['_line']}; " + "; ".join(
                            [row.get("_evidence", "")] + result["reasons"]).strip("; "),
                        missing_fields=",".join(result["missing"]))
                    config_calls.append(item)
        cost_rows.extend(config_calls)
        known = sum(r["usage"] is not None for r in assessed)
        costed = sum(r["costed"] for r in assessed)
        failures = sum(r["failure"] for r in assessed)
        unmeasured = sum(r["unmeasured"] for r in assessed)
        incomplete = any(r["api"] is None for r in assessed)
        subtotal = sum((r["api"] for r in assessed if r["api"] is not None), Decimal(0))
        actual = (None if any(r["native"] is None for r in assessed) else
                  sum((r["native"] for r in assessed), Decimal(0)))
        limits = []
        if unpriced:
            limits.append("No documented paid route for: " + ", ".join(sorted(unpriced)) +
                          "; known subtotal is not the full cost.")
        if refusals:
            limits.append("Proved zero-cost refusals: " + ", ".join(
                f"HTTP {s}: {n}" for s, n in sorted(refusals.items())) + ".")
        if known == 0:
            limits.append("Coverage 0/0 is undefined; every call is a proved zero-cost refusal." if not incomplete else
                          "Coverage 0/0 is undefined; usage is unknown.")
        if unmeasured:
            limits.append(f"{len(assessed)} scenario calls include {unmeasured} policy-prescribed Claude fallbacks without measured usage, price or spend; not observed sent calls. Required fixed panels still abstain on these four F2 cases.")
            limits.append("Input/output totals sum known counters only; unmeasured fallback tokens are not included.")
        if "replay" in nature:
            limits.append("Day-model lines are replayed (not live consumption of the day).")
        if modified:
            nature = "counterfactual from " + nature
            limits.append("Withdrawal is a scenario from modified-case-en.md; no live provider call.")
        if incomplete and not unpriced and not unmeasured:
            limits.append("Unproved usage/cost remains N/A; unknown is not zero.")
        if actual is None:
            limits.append("Real spend is N/A where native costs or account-specific billing evidence are absent; free-plan documentation alone is not proof of this account's spend.")
        limits.append("20-question test bench; excludes human review labor.")
        outcomes = data["configurations"][cfg]
        comparison.append(dict(
            configuration=cfg, panel=panel, threshold=threshold, nature=nature,
            attempts=len(assessed), access_failures=failures, known_usage_attempts=known,
            costed_attempts=costed, coverage=f"{costed}/{known}",
            input_tokens=sum(r["usage"][0] for r in assessed if r["usage"] is not None),
            output_tokens=sum(r["usage"][1] for r in assessed if r["usage"] is not None),
            api_equivalent_usd_ex_tax=fmt_dec(None if incomplete else subtotal),
            known_subtotal_usd_ex_tax=fmt_dec(subtotal if costed or not incomplete else None),
            api_equivalent_per_question_usd_ex_tax=fmt_dec(None if incomplete else subtotal / len(CASES)),
            actual_spend_usd_ex_tax=fmt_dec(actual),
            actual_spend_evidence="; ".join(sorted(native_proofs)) +
                ("; incomplete native-cost evidence, full real spend N/A" if actual is None else ""),
            correct=outcomes["correct"], incorrect=outcomes["incorrect"], abstentions=outcomes["abstentions"],
            price_date="; ".join(sorted(dates)) or "N/A", price_source="; ".join(sorted(urls)) or "N/A",
            trace_file="; ".join(sorted(sources)), limitations=" ".join(limits)))
    return {"rows": comparison, "calls": cost_rows, "outcomes": data}


def write_tables(tables, modified=False):
    names = ("modified-case-cost-calculation.csv", "modified-case-table.csv") if modified else (
        "cost-calculation.csv", "configuration-comparison.csv")
    for name, fields, rows in zip(names, (COST_FIELDS, COMPARISON_FIELDS), (tables["calls"], tables["rows"])):
        with (ROOT / "td3" / name).open("w", encoding="utf-8", newline="") as handle:
            writer = csv.DictWriter(handle, fieldnames=fields, lineterminator="\n")
            writer.writeheader()
            writer.writerows(rows)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--modified", action="store_true")
    args = parser.parse_args()
    tables = build_tables(modified=args.modified)
    write_tables(tables, modified=args.modified)
    for row in tables["rows"]:
        print(f"{row['configuration']:20} attempts={row['attempts']} failures={row['access_failures']} "
              f"coverage={row['coverage']} API={row['api_equivalent_usd_ex_tax']} "
              f"subtotal={row['known_subtotal_usd_ex_tax']} spend={row['actual_spend_usd_ex_tax']} "
              f"right/wrong/none={row['correct']}/{row['incorrect']}/{row['abstentions']}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
