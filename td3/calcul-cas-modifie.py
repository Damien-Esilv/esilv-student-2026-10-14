#!/usr/bin/env python3
"""Apply the instructor's withdrawal fact without provider/network calls.

python td3/calcul-cas-modifie.py        # write the two modified-case CSVs
python td3/calcul-cas-modifie.py --json # evidence, without writing any files

The initial refused call is shared with its fixed checking panel. All routes to
120B are then unavailable. The EXISTING choose() selects the fallback; a Claude
fallback is an unmeasured policy call, never an invented observed response.
"""
from __future__ import annotations

import argparse
import copy
import importlib.util
import json
import sys
from decimal import Decimal
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CASES = [f"C{i:02d}" for i in range(1, 21)]
WITHDRAWN = "openai/gpt-oss-120b"
FACT_FILE = "td3/modified-case-en.md"


def build(baseline, attempts, b_mod, workshop):
    """Return Pair B-shaped outcomes and the scenario's counted call evidence."""
    data = copy.deepcopy(baseline)
    attempts = copy.deepcopy(attempts)
    routing = b_mod.load_module("td3_routing_modified", ROOT / "kit-td1/atelier-routage.py")
    vote = workshop.load_vote()
    fact_lines = (ROOT / FACT_FILE).read_text(encoding="utf-8-sig").splitlines()
    fact_line = next(i for i, line in enumerate(fact_lines, 1) if "Each question sent" in line)
    policy_path = "kit-td1/atelier-routage.py"
    policy_lines = (ROOT / policy_path).read_text(encoding="utf-8-sig").splitlines()
    policy_line = next(i for i, line in enumerate(policy_lines, 1) if '"F2": (GPT120' in line)
    refs = {r["case"]: r["reference"] for r in data["configurations"]["gpt20b-alone"]["cases"]}
    g20, g120 = ("groq", "openai/gpt-oss-20b"), ("groq", WITHDRAWN)
    day = ("openrouter", "inclusionai/ling-3.0-flash-sante:free")

    def refused(case, provider, model):
        return dict(case_id=case, provider=provider, model_requested=model,
                    nature="counterfactual", verdict="error", value="", sql="",
                    http_status="404", error="withdrawn model, refusal before answer",
                    tokens_prompt="", tokens_completion="", cost_native="0", attempts="1",
                    _file=FACT_FILE, _line=fact_line,
                    _evidence="Scenario: one refused call per question; all 120B routes withdrawn; not a new provider trace")

    for (case, provider, model) in list(attempts):
        if model == WITHDRAWN:
            attempts[(case, provider, model)] = [refused(case, provider, model)]

    def decide(case, panel, threshold=None):
        proposals, evidence = [], []
        for provider, model in panel:
            rows = attempts.get((case, provider, model), [])
            row = rows[-1] if rows else None
            value = b_mod.value_of(row)
            proposals.append(dict(provider=provider, model_requested=model, value=value,
                                  verdict="executed" if value is not None else "error"))
            if row:
                evidence.append(dict(file=row["_file"], line=row["_line"], case=case,
                                     provider=provider, model=model, attempt=row.get("attempts"),
                                     value=value, nature=row["nature"], http_status=row.get("http_status"),
                                     note=row.get("_evidence", "retained trace, final attempt")))
        decision = {"value": proposals[0]["value"]} if threshold is None else vote(proposals, threshold)
        value = decision["value"]
        # The reference is consulted only AFTER the vote, never as an input.
        status = "abstention" if value is None else "correct" if value == refs[case] else "incorrect"
        return dict(case=case, value=value, reference=refs[case], status=status,
                    decision=decision, evidence=evidence)

    def configuration(label, cases):
        counts = {s: sum(r["status"] == s for r in cases) for s in ("correct", "incorrect", "abstention")}
        assert sum(counts.values()) == 20
        return dict(label=label, nature="counterfactual", pending=None, cases=cases,
                    correct=counts["correct"], incorrect=counts["incorrect"], abstentions=counts["abstention"])

    specs = [
        ("gpt20b-alone", [g20], None), ("gpt120b-alone", [g120], None),
        ("day-model-alone", [day], None), ("quorum-td2-2of3", workshop.PANEL_3, 2),
        ("quorum-day-2of3", [g120, g20, day], 2),
    ]
    for name, panel, threshold in specs:
        data["configurations"][name] = configuration(data["configurations"][name]["label"],
                                                   [decide(c, panel, threshold) for c in CASES])
    route_map = {
        routing.COHERE: ("openrouter", routing.COHERE),
        routing.DOTS: ("openrouter", routing.DOTS), routing.QWEN: ("groq", routing.QWEN),
        routing.GPT20: g20, routing.GPT120: g120,
        routing.PAID120: ("openrouter", WITHDRAWN),
        routing.CLAUDE: ("claude", routing.CLAUDE.split("#")[0]),
    }
    family_of = {case: family for family, ids in routing.FAMILY_CASES.items() for case in ids}
    unavailable = [dict(r, available=False, reset_minutes=None)
                   if route_map[r["id"]][1] == WITHDRAWN else dict(r) for r in routing.RESOURCES]
    outcomes = []
    for case in CASES:
        family = family_of[case]
        request = dict(family=family, use_case="customer", difficulty=routing.FAMILY_LEVEL[family],
                       high_impact=False, can_wait=True, deadline_minutes=120, budget=0.30)
        initial = routing.choose(request, routing.RESOURCES)
        first = route_map.get(initial["resource"])
        called = [first] if initial["action"] == "run" and first else []
        choice = routing.choose(request, unavailable) if first and first[1] == WITHDRAWN else initial
        fallback = route_map.get(choice["resource"])
        if choice["action"] == "run" and fallback:
            called.append(fallback)
            if (case, *fallback) not in attempts:
                attempts[(case, *fallback)] = [dict(
                    case_id=case, provider=fallback[0], model_requested=fallback[1],
                    nature="unmeasured policy scenario", verdict="unmeasured", value="", sql="",
                    http_status="", tokens_prompt="", tokens_completion="", cost_native="", attempts="1",
                    _file=policy_path, _line=policy_line, _unmeasured=True,
                    _evidence="Unchanged choose() prescribes this fallback after 120B withdrawal; no observed call, usage or answer")]
            checks = choice["checks"]
            panel, k = [fallback], None
            if "quorum 2-of-3" in checks:
                panel, k = workshop.PANEL_3, 2
            elif "quorum 3-of-5" in checks:
                panel, k = workshop.PANEL_5, 3
            called.extend(panel)
            outcome = decide(case, panel, k)
        else:
            outcome = dict(case=case, value=None, reference=refs[case], status="abstention",
                           decision={"value": None, "reason": "no run today"}, evidence=[])
        # One initial/refusal/fallback response is reused if already in the panel.
        called = list(dict.fromkeys(called))
        call_plan = [dict(provider=p, model=m,
                          kind="withdrawn refusal" if m == WITHDRAWN else
                               "unmeasured policy fallback" if attempts[(case, p, m)][-1].get("_unmeasured") else
                               "retained observed/replay attempts") for p, m in called]
        outcome.update(routing=choice, initial_routing=initial, called_routes=call_plan,
                       initial_value=None if first and first[1] == WITHDRAWN else
                           b_mod.value_of(attempts.get((case, *first), [{}])[-1]) if first else None,
                       human_review="not required")
        if any(c["kind"] == "unmeasured policy fallback" for c in call_plan):
            outcome["limitation"] = ("Claude has no measured response; fixed 3-of-5 checking panel "
                                     "has no value reaching k=3 and abstains, independently of Claude's unknown answer.")
            assert outcome["status"] == "abstention"
        outcomes.append(outcome)
    data["configurations"]["routing-td2"] = configuration("TD2 routing / customer after withdrawal", outcomes)
    data["routing_scenarios"] = {"customer": data["configurations"]["routing-td2"]}
    data["models"]["groq:" + WITHDRAWN] = data["configurations"]["gpt120b-alone"]
    data["scenario"] = dict(source=FACT_FILE, nature="counterfactual, no live calls",
                            withdrawn_model=WITHDRAWN, unchanged_use_case="customer",
                            unmeasured_fallback_cases=[r["case"] for r in outcomes if "limitation" in r])
    return data, attempts


def economics(rows):
    result = {}
    for r in rows:
        loss = (Decimal(r['incorrect']) * 200 + Decimal(r['abstentions']) * 2) / 20
        full = None if r['api_equivalent_usd_ex_tax'] == 'N/A' else Decimal(str(r['api_equivalent_usd_ex_tax'])) / 20
        known = None if r['known_subtotal_usd_ex_tax'] == 'N/A' else Decimal(str(r['known_subtotal_usd_ex_tax'])) / 20
        result[r['configuration']] = dict(loss_per_question=loss, known_api_per_question=known,
            full_api_per_question=full, total_per_question=None if full is None else full + loss)
    return result


def make_report(tables, baseline):
    now, before = economics(tables['rows']), economics(baseline['rows'])
    old, new = 'quorum-td2-2of3', 'quorum-day-2of3'
    known_delta_same = (now[old]['known_api_per_question'] + now[old]['loss_per_question']
                        - before[old]['known_api_per_question'] - before[old]['loss_per_question'])
    known_delta_switch = (now[new]['known_api_per_question'] + now[new]['loss_per_question']
                          - before[old]['known_api_per_question'] - before[old]['loss_per_question'])
    switch_ceiling = (now[old]['known_api_per_question'] + now[old]['loss_per_question']
                      - now[new]['known_api_per_question'] - now[new]['loss_per_question'])
    show = lambda v: 'N/A' if v is None else str(v)
    lines = ['# TD3 - Modified case: GPT-120B withdrawn', '',
        '**DIA7 — subgroup 5.** The fact in [modified-case-en.md](modified-case-en.md) is applied to every route to `openai/gpt-oss-120b`. Each question sent to it becomes one pre-answer HTTP 404 refusal, counted as an attempt with zero tokens and zero cost. The panel sizes and thresholds stay fixed. No provider is called.', '',
        '## 1. New table and reproduction', '', '```powershell',
        'python td3/calcul-cas-modifie.py --report td3/modified-case.md',
        'python td3/calcul-cas-modifie.py --json', '```', '',
        'The first command rebuilds the [second configuration table](modified-case-table.csv), [its attempt-level evidence](modified-case-cost-calculation.csv), and this report. The second prints every outcome, call plan and economic component without writing files. The [baseline table](configuration-comparison.csv) and [initial decision](decision.md) are preserved separately.', '',
        '| Configuration | Correct / wrong / abstention | Scenario attempts | Refusals | Cost coverage | API total (USD) | Known API subtotal (USD) | Actual spend (USD) |',
        '|---|---|---:|---:|---|---:|---:|---:|']
    for r in tables['rows']:
        lines.append(f"| {r['configuration']} | {r['correct']} / {r['incorrect']} / {r['abstentions']} | {r['attempts']} | {r['access_failures']} | {r['coverage']} | {r['api_equivalent_usd_ex_tax']} | {r['known_subtotal_usd_ex_tax']} | {r['actual_spend_usd_ex_tax']} |")
    lines += ['', 'Coverage is costed / known-usage attempts. 0/0 is undefined, not 100%. The 89 routing calls include **four policy-prescribed Claude fallbacks without observed responses or usage**; they are not claimed as live calls. Their costs remain N/A. Reported token totals sum the known counters and are incomplete for these four calls.', '',
        '## 2. New decision with unchanged assumptions', '',
        '**Customer-facing revenue figure; E = 200 USD/error; A = 2 USD/abstention.** These remain the adopted Lecture 3 educational assumptions, not measured business losses. `Total/question = API calls/question + (wrong/20)*200 + (abstention/20)*2`.', '',
        '| Configuration | Consequence terms (USD/question) | Full API cost/question | Total/question on API basis |',
        '|---|---:|---:|---:|']
    for r in tables['rows']:
        e=now[r['configuration']]
        lines.append(f"| {r['configuration']} | ({r['incorrect']}/20)*200 + ({r['abstentions']}/20)*2 = {e['loss_per_question']} | {show(e['full_api_per_question'])} | {show(e['total_per_question'])} |")
    lines += ['',
        '**Provisional recommendation: the fixed day-model 2-of-3 panel, with an independent deterministic check before releasing a customer figure.** With 120B absent, both remaining members (20B and Ling) must agree; 120B is neither removed from n nor replaced by an alias. Disagreement or a failed check produces abstention/manual handling. Its observed 15 correct / 0 wrong / 5 abstentions is preferable on consequence loss to the old panel’s 11 / 0 / 9, but the complete economic ranking remains conditional.', '',
        'Let **u** be the old panel’s unchanged, unknown Cohere API cost/question; **v** the unknown day-model API cost/question; and **h_old**, **h_new** the costs of the respective additional independent checks. These are parameters, not measured prices.', '',
        f"- Old fixed panel: `{now[old]['known_api_per_question']} + u + {now[old]['loss_per_question']} + h_old` USD/question.",
        f"- Day fixed panel: `{now[new]['known_api_per_question']} + v + {now[new]['loss_per_question']} + h_new` USD/question.",
        f"- Choose the day panel on this observed-outcome cost criterion only if `v - u + h_new - h_old < {switch_ceiling}` USD/question.", '',
        f"- Against the all-abstention 120B line (2 USD/question), the day candidate is cheaper only if `v + h_new < {Decimal(2) - now[new]['known_api_per_question'] - now[new]['loss_per_question']}` USD/question, with the observed outcome frequencies held fixed.", '',
        'Until the missing costs and control effectiveness are measured, this is a candidate with better observed answer coverage, not a proved cheapest deployment. Neither the 20B-only line nor the now-refusing 120B-only line is an unchecked customer solution. The day-model row alone also retains two wrong values.', '',
        '## 3. Difference explained for all six lines', '',
        '| Configuration | Baseline correct / wrong / abstention | Modified | Explanation |',
        '|---|---|---|---|']
    explanations = {
        'gpt20b-alone': 'No 120B call: answers, calls and API cost are unchanged.',
        'gpt120b-alone': 'All 20 answers become zero-cost 404 refusals: 20 abstentions; zero revenue is never substituted for missing output.',
        'day-model-alone': 'No 120B call: the same supplied replay and its missing exact-model paid comparator remain.',
        old: '20 zero-cost refusals replace 120B answers; Cohere and Qwen must agree to reach k=2. Five additional abstentions; six existing Qwen 429 refusals retained.',
        new: '120B cannot vote; only 20B/day agreements reach k=2. C19 changes from accepted wrong zero to abstention. C02, C08, C11, C18 and C19 abstain.',
        'routing-td2': 'The unchanged choose() uses Claude on F2 after the refused primary, and 20B on F2b. Fixed checking panels are still applied; first/fallback answers already in a panel are counted once. Four extra unmeasured Claude calls and four additional abstentions.'}
    by_id={r['configuration']:r for r in baseline['rows']}
    for r in tables['rows']:
        b=by_id[r['configuration']]
        lines.append(f"| {r['configuration']} | {b['correct']} / {b['incorrect']} / {b['abstentions']} | {r['correct']} / {r['incorrect']} / {r['abstentions']} | {explanations[r['configuration']]} |")
    lines += ['',
        'The recommendation therefore moves from the old quorum to the day quorum **conditionally**. Two useful cost differences must be distinguished:', '',
        f"1. Keeping the old quorum costs **+{known_delta_same} USD/question** on the observed batch: +0.50 consequence loss (five more abstentions) minus 0.000401143 of removed 120B calls. The unchanged Cohere component cancels. This comparison assumes the same additional check cost; it does not fill either full cost with zero.",
        f"2. Switching from the initial recommended old quorum to the modified day quorum changes cost by **{known_delta_switch} + v - u + h_new - h_old USD/question**. The complete numerical change is **N/A** until those unknowns are resolved; the known consequence part rises from 0.40 to 0.50 USD/question.", '',
        'This counterfactual reuses retained observations and replay. It does not measure a new live run. In the four F2 cases (C02,C08,C09,C11), Claude has no trace, but its answer is outside the fixed 3-of-5 panel: that panel lacks three matching votes and abstains regardless of the unknown Claude value. No success, cost or independent vote is invented for it.', '',
        'All totals use the same twenty-question denominator, same use case and same price evidence. The extra deterministic control is a proposal, not a measured seventh configuration. Zero observed errors remains compatible with nonzero risk; see [the uncertainty analysis](analysis.md). Actual spend remains separate from API-equivalent cost.', '']
    return '\n'.join(lines)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--json", action="store_true", help="print all evidence without writing CSV files")
    parser.add_argument("--report", type=Path, help="also rebuild the modified-case decision report")
    args = parser.parse_args()
    spec = importlib.util.spec_from_file_location("td3_costs_modified_cli", ROOT / "td3/calcul-couts-a.py")
    costs = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = costs
    spec.loader.exec_module(costs)
    tables = costs.build_tables(modified=True)
    tables['economics'] = economics(tables['rows'])
    if args.json:
        print(json.dumps(tables, ensure_ascii=True, indent=2, default=str))
    else:
        costs.write_tables(tables, modified=True)
        if args.report:
            args.report.write_text(make_report(tables, costs.build_tables(modified=False)), encoding='utf-8', newline='\n')
        for row in tables["rows"]:
            print(f"{row['configuration']}: {row['correct']}/{row['incorrect']}/{row['abstentions']}; "
                  f"attempts={row['attempts']}; failures={row['access_failures']}; "
                  f"coverage={row['coverage']}; API={row['api_equivalent_usd_ex_tax']}; "
                  f"known subtotal={row['known_subtotal_usd_ex_tax']}; spend={row['actual_spend_usd_ex_tax']}")


if __name__ == "__main__":
    main()
