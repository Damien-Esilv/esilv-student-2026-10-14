#!/usr/bin/env python3
"""Pair B: reproduce outcomes from retained TD1 traces, without network calls.

The vote never receives the reference. Missing day data remain pending, not
twenty abstentions. Costs are read from Pair A's table, never from the simulator.
"""
import argparse
import csv
import importlib.util
import json
import sqlite3
from decimal import Decimal
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
CASES = [f"C{i:02d}" for i in range(1, 21)]
DEFAULT_USE_CASE = "customer"
DEFAULT_ERROR_COST = Decimal("200")
DEFAULT_ABSTENTION_COST = Decimal("2")
DEFAULT_COST_ORIGIN = (
    "Lecture 3, slide 31, 'Three use cases, three error costs' "
    "([source PDF](../docs/lectures/cm3-2026-12-11.pdf#page=31)). "
    "The group adopts the customer-facing example as educational assumptions; "
    "these are not measured business losses"
)
USE_CASE_LABELS = {
    "internal": "Internal dashboard",
    "customer": "Revenue figure displayed to a business customer (online shop)",
    "payout": "Amount paid to a partner",
}


def load_module(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


def read_csv(path):
    path = path.resolve()
    with path.open(encoding="utf-8-sig", newline="") as handle:
        reader = csv.DictReader(handle)
        _ = reader.fieldnames
        rows = []
        while True:
            start_line = reader.line_num + 1
            try:
                row = next(reader)
            except StopIteration:
                return rows
            rows.append(dict(row, source_file=path.relative_to(ROOT).as_posix(),
                             source_line=start_line))


def value_of(row):
    if row and row.get("verdict") in {"correct", "incorrect", "executed"}:
        value = row.get("value")
        if value not in (None, ""):
            return int(value)
    return None


def build(use_case=None, day_path=None):
    kit_path = str(ROOT / "kit-td1")
    if kit_path not in sys.path:
        sys.path.insert(0, kit_path)
    workshop = load_module("td3_workshop", ROOT / "kit-td1/atelier-vote.py")
    routing = load_module("td3_routing", ROOT / "kit-td1/atelier-routage.py")
    vote = workshop.load_vote()
    refs = {r["case_id"]: int(r["revenue_cents"])
            for r in read_csv(ROOT / "kit-td1/reference-td1.csv")}
    if set(refs) != set(CASES):
        raise ValueError("The reference must contain exactly C01-C20.")
    # Pin the primary Dots batch: CSV concatenation order must not select a rerun.
    rows = [r for r in read_csv(ROOT / "kit-td1/traces-td1.csv")
            if r["model_requested"] != "dots-studio/dots-3-note-preview:free"]
    rows += read_csv(ROOT / "td1/raw-traces/traces-E.csv")
    selected = {}
    for row in rows:
        if row["nature"] == "real":
            selected[(row["case_id"], row["provider"], row["model_requested"])] = row
    day_panel = None
    if day_path and day_path.exists():
        day_rows = read_csv(day_path)
        models = {(r["provider"], r["model_requested"]) for r in day_rows}
        if len(models) != 1 or len(day_rows) != 20 or {r["case_id"] for r in day_rows} != set(CASES):
            raise ValueError("Day file must have exactly one model and one row per C01-C20.")
        day_panel = list(models)
        if day_panel[0] in workshop.PANEL_5:
            raise ValueError("Day model must be additional to the five TD1 routes.")
        for row in day_rows:
            selected[(row["case_id"], row["provider"], row["model_requested"])] = row

    g20 = ("groq", "openai/gpt-oss-20b")
    g120 = ("groq", "openai/gpt-oss-120b")

    def decide(case, panel, threshold=None):
        evidence, proposals = [], []
        for provider, model in panel:
            row = selected.get((case, provider, model))
            v = value_of(row)
            proposals.append(dict(provider=provider, model_requested=model,
                                  value=v, verdict="executed" if v is not None else "error"))
            if row:
                evidence.append(dict(file=row["source_file"], line=row["source_line"],
                                     case=case, provider=provider, model=model,
                                     attempt=row.get("attempts"), value=v))
        if threshold is None:
            decision = {"value": proposals[0]["value"]}
        else:
            decision = vote(proposals, threshold)
        v = decision["value"]
        status = "abstention" if v is None else "correct" if v == refs[case] else "incorrect"
        return dict(case=case, value=v, reference=refs[case], status=status,
                    decision=decision, evidence=evidence)

    def configuration(label, panel=None, threshold=None, nature="real", pending=None, outcomes=None):
        if pending:
            return dict(label=label, nature=nature, pending=pending, correct=None,
                        incorrect=None, abstentions=None, cases=[])
        if outcomes is None:
            outcomes = [decide(case, panel, threshold) for case in CASES]
        counts = {s: sum(r["status"] == s for r in outcomes)
                  for s in ("correct", "incorrect", "abstention")}
        if sum(counts.values()) != 20:
            raise ValueError("Every complete configuration must classify twenty questions.")
        return dict(label=label, nature=nature, pending=None, correct=counts["correct"],
                    incorrect=counts["incorrect"], abstentions=counts["abstention"], cases=outcomes)

    result = {
        "gpt20b-alone": configuration("GPT-OSS 20B alone", [g20]),
        "gpt120b-alone": configuration("GPT-OSS 120B alone", [g120]),
        "day-model-alone": configuration("Day model alone", day_panel, nature="replay",
                                           pending=None if day_panel else "Day-model traces missing"),
        "quorum-td2-2of3": configuration("TD2 quorum: 120B / Cohere / Qwen", workshop.PANEL_3, 2),
        "quorum-day-2of3": configuration("Day quorum: 120B / 20B / day model",
            [g120, g20] + (day_panel or []), 2, nature="real + replay",
            pending=None if day_panel else "Day-model traces missing"),
    }
    route_map = {
        routing.COHERE: ("openrouter", routing.COHERE),
        routing.DOTS: ("openrouter", routing.DOTS),
        routing.QWEN: ("groq", routing.QWEN),
        routing.GPT120: g120, routing.GPT20: g20,
    }
    route_scenarios = {}
    family_of = {case: family for family, ids in routing.FAMILY_CASES.items() for case in ids}
    for usage in ("internal", "customer", "payout"):
        outcomes = []
        for case in CASES:
            family = family_of[case]
            request = dict(family=family, use_case=usage, difficulty=routing.FAMILY_LEVEL[family],
                           high_impact=usage == "payout", can_wait=True,
                           deadline_minutes=120, budget=0.30)
            choice = routing.choose(request, routing.RESOURCES)
            first = route_map.get(choice["resource"])
            if choice["action"] != "run" or first is None:
                raise ValueError("Routing uses unavailable/non-TD1 evidence; cannot invent an outcome.")
            checks = choice["checks"]
            panel, k = ([first], None)
            if "quorum 2-of-3" in checks:
                panel, k = workshop.PANEL_3, 2
            elif "quorum 3-of-5" in checks:
                panel, k = workshop.PANEL_5, 3
            outcome = decide(case, panel, k)
            # Payout reference checks can reject a wrong value, never replace it.
            if usage == "payout" and outcome["status"] == "incorrect":
                outcome.update(value=None, status="abstention")
            called = list(dict.fromkeys([first] + list(panel)))
            outcome["routing"] = choice
            outcome["called_routes"] = [dict(provider=p, model=m) for p, m in called]
            outcome["initial_value"] = value_of(selected.get((case, *first)))
            outcome["human_review"] = "not evidenced" if usage == "payout" else "not required"
            outcomes.append(outcome)
        route_scenarios[usage] = configuration("Routing / " + usage, outcomes=outcomes)
    result["routing-td2"] = (route_scenarios[use_case] if use_case else
        configuration("TD2 routing (usage not yet selected)", pending="Group must choose the use case"))
    matrix = {}
    for provider, model in workshop.PANEL_5 + (day_panel or []):
        matrix[provider + ":" + model] = configuration(model, [(provider, model)],
            nature="replay" if day_panel and (provider, model) == day_panel[0] else "real")
    return dict(configurations=result, routing_scenarios=route_scenarios, models=matrix,
                use_case=use_case, day_data_present=bool(day_panel))


def amount(value):
    if value in (None, "", "N/A"):
        return None
    result = Decimal(str(value))
    if not result.is_finite() or result < 0:
        raise ValueError("Costs must be nonnegative finite USD amounts.")
    return result


def add_costs(data, path, error_cost, abstention_cost):
    costs = {}
    if path:
        costs = {r["configuration"]: r for r in read_csv(path)}
    for key, config in data["configurations"].items():
        row = costs.get(key, {})
        total = amount(row.get("api_equivalent_usd_ex_tax"))
        api = total / 20 if total is not None else amount(row.get("api_equivalent_per_question_usd_ex_tax"))
        spend = amount(row.get("actual_spend_usd_ex_tax"))
        spend = spend / 20 if spend is not None else None
        penalty = None
        if not config["pending"] and error_cost is not None and abstention_cost is not None:
            penalty = (config["incorrect"] * error_cost + config["abstentions"] * abstention_cost) / 20
        config["api_equivalent_per_question"] = api
        config["actual_spend_per_question"] = spend
        config["error_and_abstention_cost_per_question"] = penalty
        config["total_api_basis_per_question"] = api + penalty if api is not None and penalty is not None else None
    data["error_cost_usd"] = error_cost
    data["abstention_cost_usd"] = abstention_cost


def display(value):
    return "N/A" if value is None else str(value)


def diagnostic_c19():
    """Re-execute the returned SQL and isolate the omitted customer, read-only."""
    sources = [ROOT / "kit-td1/traces-td1.csv", ROOT / "td3/traces-day-model.csv"]
    models = {"openai/gpt-oss-120b", "inclusionai/ling-3.0-flash-sante:free"}
    selected = {}
    for path in sources:
        for row in read_csv(path):
            if row["case_id"] == "C19" and row["model_requested"] in models:
                selected[row["model_requested"]] = row
    reference = next(r for r in read_csv(ROOT / "kit-td1/reference-td1.csv") if r["case_id"] == "C19")
    delta_sql = """SELECT c.customer_id, c.birth_date,
       SUM(o.quantity_product * p.price) AS revenue_cents
FROM orders AS o
JOIN customers AS c ON c.customer_id = o.customer_id
JOIN product AS p ON p.product_id = o.product_id
WHERE o.date >= '2026-09-01 00:00:00' AND o.date < '2026-10-01 00:00:00'
  AND p.product_id = 'd'
  AND c.birth_date > '2000-09-25' AND c.birth_date <= '2001-09-25'
  AND c.birth_date <> '2001-09-25'
GROUP BY c.customer_id, c.birth_date
ORDER BY c.customer_id;"""
    with sqlite3.connect((ROOT / "kit-td1/data/boutique.sqlite").as_uri() + "?mode=ro", uri=True) as db:
        db.execute("PRAGMA query_only=ON")
        faulty = []
        for model, row in selected.items():
            faulty.append(dict(model=model, sql=row["sql"], value=db.execute(row["sql"]).fetchone()[0],
                               source=row["source_file"], line=row["source_line"]))
        correct = db.execute(reference["sql"]).fetchone()[0]
        delta = [dict(customer_id=r[0], birth_date=r[1], revenue_cents=r[2])
                 for r in db.execute(delta_sql)]
    if len(faulty) != 2 or correct != int(reference["revenue_cents"]):
        raise ValueError("C19 diagnostic evidence is incomplete or disagrees with the reference")
    if any(correct - f["value"] != sum(r["revenue_cents"] for r in delta) for f in faulty):
        raise ValueError("The customer delta does not explain both faulty queries")
    return dict(reference=correct, reference_sql=reference["sql"], faulty=faulty,
                delta_sql=delta_sql, omitted_customers=delta)


def make_report(data, cost_file, origin):
    lines = [
        "# TD 3 - Pair B: outcomes and decision", "",
        "DIA7 — subgroup 5. The six baseline configurations use the retained TD1 batch and the supplied day-model replay. All figures below are rebuilt locally; no new model call is made.", "",
        "## Reproduce", "", "```powershell",
        "python td3/calcul-couts-a.py",
        "python td3/calcul-resultats-b.py --costs td3/configuration-comparison.csv --report td3/decision.md",
        "python td3/calcul-resultats-b.py --case C19",
        "python td3/calcul-resultats-b.py --diagnostic-c19", "```", "",
        "The report command rebuilds this file. `--case` prints decisions with trace paths and physical CSV start lines. `--diagnostic-c19` executes the two returned SQL queries, the reference and the customer delta in read-only SQLite.", "",
        "## Evidence and counting rules", "",
        "- [TD1 traces](../kit-td1/traces-td1.csv), with the [primary Dots batch](../td1/raw-traces/traces-E.csv) explicitly selected; last retained attempt per question/provider/model for decisions. Pair A counts every attempt in that batch, including Qwen retries and access refusals.",
        "- [Independent reference](../kit-td1/reference-td1.csv): compared only after the vote. The vote never sees it.",
        "- [Vote implementation](../kit-td1/skeleton-multi-llm-en.py), [fixed panels](../kit-td1/atelier-vote.py), [routing policy](../kit-td1/atelier-routage.py). An absent member stays in the fixed panel; zero is a valid returned value.",
        "- [Day-model traces](traces-day-model.csv) are supplied replay evidence, not live calls made by the group. The day quorum mixes real TD1 observations and replay.",
        "- Routing applies the required quorum. A first answer is reused if it belongs to the panel; an extra first model outside that panel remains a counted call. Only the automatic phase is evaluated; a human approval is not simulated.", "",
        "## Outcomes", "",
        "| Configuration | Nature | Correct | Wrong | Abstention |",
        "|---|---|---:|---:|---:|",
    ]
    for c in data["configurations"].values():
        lines.append(f"| {c['label']} | {c['nature']} | {display(c['correct'])} | {display(c['incorrect'])} | {display(c['abstentions'])} |")
    lines += ["", "Each completed row classifies all twenty questions. Counts are observed outcomes, not population probabilities.", ""]
    for c in data["configurations"].values():
        if not c["pending"]:
            wrong = ", ".join(r["case"] for r in c["cases"] if r["status"] == "incorrect") or "none"
            absent = ", ".join(r["case"] for r in c["cases"] if r["status"] == "abstention") or "none"
            lines.append(f"- **{c['label']}**: wrong: {wrong}; abstention: {absent}.")
    lines += ["", "## Use case and economic comparison", "",
        f"**Use case:** {USE_CASE_LABELS[data['use_case']]}. **E = {data['error_cost_usd']} USD per wrong answer; A = {data['abstention_cost_usd']} USD per abstention.**",
        f"Origin: {origin}.", "",
        "The customer example gives an error a larger consequence than a delayed/manual answer. These are explicit educational assumptions, not invoices or estimated losses from a real business. They stay unchanged in the modified case.", "",
        "`Total/question = call cost/question + (wrong/20) × E + (abstentions/20) × A`.",
        "API-equivalent cost uses the dated paid-route prices. Actual spend is a separate measure; it is never added to API equivalent. A missing call cost makes the complete API-basis total N/A, even when the consequence terms are known.", "",
        "| Configuration | Error + abstention loss / question (USD) | API equivalent / question (USD) | Actual spend / question (USD) | Total on API basis / question (USD) |",
        "|---|---:|---:|---:|---:|---:|"]
    for c in data["configurations"].values():
        lines.append(f"| {c['label']} | {display(c['error_and_abstention_cost_per_question'])} | {display(c['api_equivalent_per_question'])} | {display(c['actual_spend_per_question'])} | {display(c['total_api_basis_per_question'])} |")
    lines += ["", "The source is [Pair A's configuration table](configuration-comparison.csv). Full API costs are unknown for the exact Cohere, Dots and day-model paid equivalents. A priced subtotal is not their full cost.", "",
        "## Decision and required check", ""]
    if data["use_case"] == "customer" and data["error_cost_usd"] == DEFAULT_ERROR_COST and data["abstention_cost_usd"] == DEFAULT_ABSTENTION_COST:
        lines += [
        "**Retain the TD2 2-of-3 panel as a conditional baseline, with an independent deterministic check before a customer figure is released.** If the quorum is absent or the check disagrees, abstain and send the request for manual handling. Apply the same check to any fallback. On this test bench the reference SQL/CSV can perform that check; a deployment needs its own trusted calculation.", "",
        "This is an operational recommendation, not a proved cheapest configuration. The measured panel has 0 wrong answers and 4 abstentions; routing has 0 and 5, while 120B alone has 1 wrong answer. At E = 200 and A = 2 their consequence terms are respectively 0.40, 0.50 and 10 USD/question. An unchecked single-model figure is not a suitable final customer route.", "",
        "Let **u** be the unknown Cohere API-equivalent cost per question in the old quorum, and **h** the incremental cost of the proposed deterministic check. The observed-outcome comparison is:", "",
        "- 120B alone: `0.000401143 + E/20`.",
        "- Old quorum plus proposed check: `0.001411263 + u + h + 4A/20`.",
        "- At A = 2: `E* = 8.0202024 + 20(u+h)`; 8.02 USD is only the lower-bound threshold obtained with u = h = 0.",
        "- At E = 200 the old quorum is cheaper than that unchecked comparator only if `u+h < 9.59898988 USD/question`. This is not a comparison of two validated deployment policies.", "",
        "The extra check is proposed, not a seventh measured configuration. Its implementation cost, extra abstentions and effectiveness beyond this batch have not been measured. [Pair C's analysis](analysis.md) keeps those limitations and tests sampling uncertainty. Even 0/20 observed errors has a Wilson 95% upper limit of about 16.1%; the advantage does not survive every uncertainty scenario."]
    else:
        lines.append("This is an alternative scenario calculation. The published customer recommendation and its tipping point must not be copied to this scenario without recomputation and a matching required-check policy.")
    lines += ["", "## Accepted wrong consensus: C19", "",
        "In the new 2-of-3 panel, GPT-120B and Ling return **0**; GPT-20B returns **1990**. The panel accepts 0 with two votes, while the independent reference is **1990 cents excluding VAT**. This demonstrates that two matching outputs can share a SQL mistake.", "",
        "Both wrong queries restrict birth date to exactly `2001-09-25`. Completed age 25 on `2026-09-25` requires `birth_date > '2000-09-25' AND birth_date <= '2001-09-25'`. The equality excludes C002, born `2001-09-24`; the missing September product-D revenue is exactly **1990 cents**.", "",
        "The diagnostic command above prints the complete faulty queries and reference query with their values. Its delta query is:", "", "```sql", diagnostic_c19()["delta_sql"], "```", "",
        "Observed delta: `C002 | 2001-09-24 | 1990`. Sources: [120B trace](../kit-td1/traces-td1.csv), C19, physical line 767; [day trace](traces-day-model.csv), C19, line 114; [reference](../kit-td1/reference-td1.csv), C19, line 20. The analysed evidence is the returned SQL, not the models' private reasoning.", "",
        "C02 remains the TD2 example of a shared wrong answer (20B and Cohere both 0, reference 590320), but both TD2 panels reject that wrong value. It is not labelled an accepted wrong majority; see [TD2 report](../reports/td2.md).", "",
        "## Integration and limits", "",
        "The [three slides](slides-b.pptx) contain the six-model matrix, C19 with quorum outcomes, and the economic comparison with uncertainty. [Slide 3 sources](slide3-sources.md) connect each displayed number to its calculation. The [modified-case decision](modified-case.md) preserves this baseline and the same E/A assumptions.", "",
        "Only twenty, related course questions are evaluated. The day model is replayed. Known references validate this benchmark, not arbitrary future requests. No zero-error guarantee, complete ranking of N/A costs, unmeasured human review, or actual deployment performance is inferred.", "",
        "Technical cross-review and any unconfirmed human sign-off are recorded explicitly in [review-A.md](review-A.md), [review-B.md](review-B.md), and [review-C.md](review-C.md).",
    ]
    return "\n".join(lines) + "\n"


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--use-case", choices=["internal","customer","payout"], default=DEFAULT_USE_CASE)
    parser.add_argument("--error-cost")
    parser.add_argument("--abstention-cost")
    parser.add_argument("--cost-origin")
    parser.add_argument("--costs", type=Path, default=ROOT/"td3/configuration-comparison.csv")
    parser.add_argument("--day-traces", type=Path, default=ROOT/"td3/traces-day-model.csv")
    parser.add_argument("--case", choices=CASES)
    parser.add_argument("--diagnostic-c19", action="store_true")
    parser.add_argument("--report", type=Path)
    args=parser.parse_args()
    if args.diagnostic_c19:
        print(json.dumps(diagnostic_c19(), indent=2))
        return
    e=amount(args.error_cost if args.error_cost is not None else DEFAULT_ERROR_COST)
    a=amount(args.abstention_cost if args.abstention_cost is not None else DEFAULT_ABSTENTION_COST)
    if (args.use_case != DEFAULT_USE_CASE or e != DEFAULT_ERROR_COST or a != DEFAULT_ABSTENTION_COST) and not args.cost_origin:
        parser.error("--cost-origin must explain a changed use case or error/abstention cost.")
    origin=args.cost_origin or DEFAULT_COST_ORIGIN
    data=build(args.use_case,args.day_traces)
    add_costs(data,args.costs,e,a)
    data["cost_origin"] = origin
    if args.report:
        args.report.write_text(make_report(data,str(args.costs) if args.costs else None,origin),
                               encoding="utf-8",newline="\n")
        print("Written:",args.report)
    else:
        if args.case:
            for c in list(data["configurations"].values())+list(data["routing_scenarios"].values())+list(data["models"].values()):
                c["cases"]=[r for r in c["cases"] if r["case"]==args.case]
        print(json.dumps(data,ensure_ascii=True,indent=2,default=str))


if __name__=="__main__":
    main()
