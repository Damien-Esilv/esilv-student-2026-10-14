#!/usr/bin/env python3
"""Pair B: reproduce outcomes from retained TD1 traces, without network calls.

The vote never receives the reference. Missing day data remain pending, not
twenty abstentions. Costs are read from Pair A's table, never from the simulator.
"""
import argparse
import csv
import importlib.util
import json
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
    rows = read_csv(ROOT / "kit-td1/traces-td1.csv")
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
        api = amount(row.get("api_equivalent_per_question_usd_ex_tax"))
        if api is None:
            total = amount(row.get("api_equivalent_usd_ex_tax"))
            api = total / 20 if total is not None else None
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


def make_report(data, cost_file, origin):
    lines = [
        "# TD 3 - Pair B: outcomes and decision",
        "",
        "**Status: preparation in progress. This is not a final recommendation.**",
        "The use case and its error/abstention costs have been selected. "
        "Day-model data, dated prices, Pair A's cost table and Pair C's analysis "
        "must be available before finalisation.",
        "",
        "## Reproduce the results",
        "",
        "From the repository root:",
        "",
        "```powershell",
        "python td3/calcul-resultats-b.py",
        "python td3/calcul-resultats-b.py --case C02",
        "python td3/calcul-resultats-b.py --report td3/decision.md",
        "```",
        "",
        "The first command prints all outcomes and source lines as JSON. "
        "The second prints the evidence for one question. The third rebuilds this report.",
        "By default these commands use the group's chosen scenario: customer-facing figure, "
        "200 USD per error and 2 USD per abstention, sourced to Lecture 3, slide 31.",
        "Optional inputs: `--use-case internal|customer|payout`, `--error-cost USD`, "
        "`--abstention-cost USD`, `--cost-origin TEXT`, `--costs td3/configuration-comparison.csv`. "
        "Changing the scenario or these amounts requires an explicit `--cost-origin`. "
        "The simulator's fictional prices are not input costs.",
        "",
        "## Sources and counting rule",
        "",
        "- [Retained traces](../kit-td1/traces-td1.csv): last real CSV row per provider/model/question, "
        "as in Pair A's workshop. This keeps the primary Dots batch and Qwen's retries.",
        "- [Independent references](../kit-td1/reference-td1.csv), compared only after the decision.",
        "- [Pair A's vote](../kit-td1/skeleton-multi-llm-en.py) and [workshop panels](../kit-td1/atelier-vote.py).",
        "- [Routing policy implementation](../kit-td1/atelier-routage.py). Required quorum checks are applied; "
        "the first model's answer alone is not the final routing outcome.",
        "- The optional `td3/traces-day-model.csv` is read as replay evidence without changing the original file. "
        "A missing day file is pending evidence, not twenty abstentions.",
        "",
        "## Configuration outcomes on the twenty questions",
        "",
        "| ID for Pair A | Configuration | Nature | Correct | Incorrect | No answer |",
        "|---|---|---|---:|---:|---:|",
    ]
    for key, c in data["configurations"].items():
        counts = ["N/A" if c[name] is None else f"{c[name]} of 20"
                  for name in ("correct", "incorrect", "abstentions")]
        lines.append(f"| {key} | {c['label']} | {c['nature']} | {' | '.join(counts)} |")
    lines += ["", "Every completed row sums to 20. These are the six required configurations. "
              "Pending rows have no computed outcome.",
              "", "### Routing for the selected use case", "",
              "| Usage | Correct | Incorrect | No answer | Scope |",
              "|---|---:|---:|---:|---|"]
    for usage,c in data["routing_scenarios"].items():
        if data["use_case"] and usage != data["use_case"]:
            continue
        scope = "Automatic phase only; human review is not evidenced" if usage == "payout" else "Required quorum applied"
        lines.append(f"| {usage} | {c['correct']} of 20 | {c['incorrect']} of 20 | "
                     f"{c['abstentions']} of 20 | {scope} |")
    lines += ["", "Routing reuses an initial answer if its model belongs to the checking panel. "
              "An extra initial model outside that panel is still a call to count for Pair A. "
              "The baseline uses the simulator's declared available primary routes; an unavailable "
              "quorum member remains in its denominator.",
              "", "### Exact cases to verify", ""]
    for key in ("gpt20b-alone","gpt120b-alone","quorum-td2-2of3","routing-td2"):
        c=data["configurations"][key]
        if c["pending"]:
            continue
        wrong=", ".join(r["case"] for r in c["cases"] if r["status"]=="incorrect") or "none"
        absent=", ".join(r["case"] for r in c["cases"] if r["status"]=="abstention") or "none"
        lines.append(f"- **{c['label']}**: wrong answers: {wrong}; no answer: {absent}.")
    lines += ["", "## Use case and economic decision", "",
              f"- Selected use case: **{USE_CASE_LABELS.get(data['use_case'], 'not yet selected by the group')}**.",
              f"- Cost of an error, E: **{display(data['error_cost_usd'])} USD**.",
              f"- Cost of an abstention, A: **{display(data['abstention_cost_usd'])} USD**.",
              f"- Origin of the assumptions: {origin or 'not yet supplied; the course example is not an imposed value'}.",
              f"- Pair A's cost input: {cost_file or 'not supplied'}.",
              "",
              ("For the customer scenario, a wrong revenue figure can trigger a complaint, "
               "a refund or a loss of trust. " if data['use_case'] == 'customer' else "")
              + "An abstention requires manual handling or delays the answer. "
              "These costs describe the consequences of the outcome, separately from the model-call prices. "
              "Keep the same scenario and amounts for the modified case.",
              "",
              "**Formula:** total cost per question = API-equivalent call cost per question "
              "+ (wrong answers / 20) x E + (no answer / 20) x A.",
              "Actual spend is displayed separately. It is never added to API equivalent. "
              "When the call cost is missing, the total is N/A even if the error/abstention component is known.",
              "",
              "| Configuration | Error/abstention component | API equivalent/question (USD) | "
              "Actual spend/question (USD) | Total on API basis/question (USD) |",
              "|---|---|---:|---:|---:|"]
    for c in data["configurations"].values():
        term="pending" if c["pending"] else f"({c['incorrect']}/20) x E + ({c['abstentions']}/20) x A"
        if c["error_and_abstention_cost_per_question"] is not None:
            term += f" = {c['error_and_abstention_cost_per_question']} USD"
        lines.append(f"| {c['label']} | {term} | {display(c['api_equivalent_per_question'])} | "
                     f"{display(c['actual_spend_per_question'])} | {display(c['total_api_basis_per_question'])} |")
    lines += ["", "**Recommendation: pending.** No configuration is declared optimal without the "
              "new model and the call costs. For a customer figure or payout, the unchecked "
              "single-model baselines are comparisons, not admissible final choices: a quorum or deterministic "
              "check is needed, including on fallback. A payout also requires the review named in the policy.",
              "",
              "Pair A can use the IDs in the first table in its `configuration` column. Supported cost columns: "
              "`api_equivalent_per_question_usd_ex_tax` (or `api_equivalent_usd_ex_tax`, divided by 20), "
              "and `actual_spend_usd_ex_tax` (divided by 20). Pair A must retain the dated prices and evidence.",
              "",
              "## Three slides",
              "",
              "The [three-slide draft](slides-b.pptx) presents: (1) the five-model matrix with the day-model "
              "column pending and failure causes; (2) quorum outcomes and C02; (3) the decision inputs still "
              "needed. Add the day model and dated prices, then Pair A's costs and Pair C's tipping point, "
              "95% interval and limits before presenting it as final.",
              "",
              "**C02:** 20B and Cohere both return 0; the reference is 590320 cents. "
              "The 2/3 and 3/5 panels return 590320 with two and three votes. This is a shared wrong answer "
              "outvoted by both panels, not an observed wrong majority. "
              "See [the TD2 analysis](../reports/td2.md) and [the executed SQL diagnostic](../td2/B-consensus/diagnostic-c02.sql).",
              "",
              "## Work that needs other inputs",
              "",
              "- Receive the four day files: `day-prices.csv`, `traces-day-model.csv`, its JSONL copy "
              "and `modified-case-en.md`, as provided by the instructor.",
              "- Receive Pair A's cost table and Pair C's analysis. The use case, E, A and their origin are already fixed.",
              "- For slide 2, check the completed day-model panels for an accepted wrong consensus. "
              "C02 shows a shared wrong answer, but neither TD2 quorum accepts it; "
              "it must not be presented as the accepted wrong-consensus case requested by the brief.",
              "- Cross-review Pair C's tipping point and write `review-B.md` only after a real recalculation, "
              "with reviewers, findings and any fixes.",
              "- For the modified case, keep the same use case, E and A; compare at least three new totals "
              "from Pair A's second table and explain the decision change.",
              "- Add the completed B contribution to `reports/td3.md` and the final slide evidence.",
              "",
              "## Limits",
              "",
              "These are observations on this retained twenty-question batch, not a population error rate. "
              "Questions are not independent or sampled from real traffic. SQL references exist only on this "
              "test bench. The new model is replayed, and no new provider call is made by this script. "
              "Zero observed quorum errors does not guarantee correctness on new questions.",
    ]
    return "\n".join(lines)+"\n"


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--use-case", choices=["internal","customer","payout"], default=DEFAULT_USE_CASE)
    parser.add_argument("--error-cost")
    parser.add_argument("--abstention-cost")
    parser.add_argument("--cost-origin")
    parser.add_argument("--costs", type=Path)
    parser.add_argument("--day-traces", type=Path, default=ROOT/"td3/traces-day-model.csv")
    parser.add_argument("--case", choices=CASES)
    parser.add_argument("--report", type=Path)
    args=parser.parse_args()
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
