#!/usr/bin/env python3
"""TD 2 routing simulator for reuse in TD 3.

No API calls. Availability and cash/allocation amounts are simulated, not TD 3
prices. The simulator names required checks; it does not execute those checks.
TD 1 evidence is specific to the retained twenty-question batch.
"""
import argparse
import json

FAMILY_CASES = {
    "F1": ("C01", "C04", "C05", "C06", "C07", "C20"),
    "F2": ("C02", "C08", "C09", "C11"),
    "F2b": ("C10",),
    "F3": ("C03", "C12", "C13", "C14"),
    "Combinations": ("C15", "C16", "C17", "C18", "C19"),
}
FAMILY_LEVEL = {"F1": 1, "F2": 2, "F2b": 2, "F3": 1, "Combinations": 3}
COHERE = "cohere/north-mini-code:free"
DOTS = "dots-studio/dots-3-note-preview:free"
QWEN = "qwen/qwen3.8-27b"
GPT120 = "openai/gpt-oss-120b#groq"
GPT20 = "openai/gpt-oss-20b#groq"
CLAUDE = "claude-sonnet-5#claude"
PAID120 = "openai/gpt-oss-120b#openrouter"

# Correct cells, in FAMILY_CASES order; failures and unavailable cells stay in n.
# Source: td1/model-question-comparison-en.csv, the primary TD 1 batch.
CORRECT = {
    COHERE: dict(zip(FAMILY_CASES, (6, 1, 0, 4, 2))),
    DOTS: dict(zip(FAMILY_CASES, (6, 2, 0, 4, 1))),
    QWEN: dict(zip(FAMILY_CASES, (5, 3, 0, 4, 2))),
    GPT120: dict(zip(FAMILY_CASES, (6, 4, 1, 4, 4))),
    GPT20: dict(zip(FAMILY_CASES, (6, 1, 1, 4, 5))),
}

RESOURCES = [
    {"id": COHERE, "level": 1, "access": "free", "available": True,
     "cash": 0.0, "allocation": 0.0, "reset_minutes": None},
    {"id": DOTS, "level": 1, "access": "free", "available": True,
     "cash": 0.0, "allocation": 0.0, "reset_minutes": None},
    {"id": QWEN, "level": 1, "access": "free", "available": True,
     "cash": 0.0, "allocation": 0.0, "reset_minutes": None},
    {"id": GPT120, "level": 2, "access": "free", "available": True,
     "cash": 0.0, "allocation": 0.0, "reset_minutes": None},
    {"id": GPT20, "level": 3, "access": "free", "available": True,
     "cash": 0.0, "allocation": 0.0, "reset_minutes": None},
    {"id": CLAUDE, "level": 3, "access": "subscription", "available": True,
     "cash": 0.0, "allocation": 0.04, "reset_minutes": None},
    {"id": PAID120, "level": 3, "access": "tokens", "available": True,
     "cash": 0.30, "allocation": 0.30, "reset_minutes": None},
]

# Level alone is insufficient: GPT20 gets 5/5 on combinations but only 1/4 on F2.
# Order breaks equal-cost ties; all other free routes are excluded for that family.
FAMILY_ROUTES = {
    "F1": (COHERE, DOTS, GPT120, GPT20, QWEN, CLAUDE, PAID120),
    "F2": (GPT120, CLAUDE, PAID120),
    "F2b": (GPT120, GPT20, CLAUDE, PAID120),
    "F3": (COHERE, DOTS, QWEN, GPT120, GPT20, CLAUDE, PAID120),
    "Combinations": (GPT20, CLAUDE, PAID120),
}


def evidence(resource, family):
    cells = ",".join(FAMILY_CASES[family])
    counts = CORRECT.get(resource["id"])
    if counts is not None:
        return f"TD1 {family}: {counts[family]}/{len(FAMILY_CASES[family])} ({cells})"
    if resource["id"] == PAID120:
        return (f"simulated paid route, not tested in TD1; same model on Groq: "
                f"{CORRECT[GPT120][family]}/{len(FAMILY_CASES[family])} ({cells}); "
                "paying does not establish better accuracy")
    return f"simulation-only fallback, no TD1 result for this model; {family} ({cells})"


def required_checks(resource, family, use_case):
    if use_case == "payout":
        return "quorum 3-of-5 + independent reference check and human review"
    if use_case == "customer":
        if family in ("F1", "F3"):
            return "quorum 2-of-3 + read-only SQL execution"
        return "quorum 3-of-5 + read-only SQL execution"
    counts = CORRECT.get(resource["id"], {})
    if family in ("F1", "F3") and counts.get(family) == len(FAMILY_CASES[family]):
        return "none"
    return "quorum 2-of-3 + read-only SQL execution"


def choose(request, resources):
    """Select a route for an explicit family and usage; checks follow selection.

    Available included capacity, then wait within deadline, then authorised paid
    capacity, otherwise abstain. A refill announcement must be rechecked on waking.
    A run decision does not certify an answer: a required quorum may still abstain.
    """
    family = request.get("family")
    use_case = request.get("use_case", "internal")
    if request.get("high_impact", False):
        use_case = "payout"
    if family not in FAMILY_ROUTES or use_case not in ("internal", "customer", "payout"):
        return {"action": "abstain", "resource": None, "cash": 0, "checks": "none",
                "reason": "unknown or missing family/use case; no answer is issued"}

    priority = FAMILY_ROUTES[family]
    difficulty = max(request.get("difficulty", FAMILY_LEVEL[family]), FAMILY_LEVEL[family])
    eligible = [r for r in resources if r["id"] in priority and r["level"] >= difficulty]

    def rank(r):
        return (r["allocation"], priority.index(r["id"]), r["level"], r["id"])

    def decision(action, chosen, reason):
        result = {"action": action, "resource": chosen["id"],
                  "cash": chosen["cash"] if action == "run" else 0,
                  "checks": required_checks(chosen, family, use_case),
                  "reason": f"{reason}; use={use_case}; {evidence(chosen, family)}"}
        if action == "defer":
            result["wake_in_minutes"] = chosen["reset_minutes"]
        return result

    included = [r for r in eligible if r["available"] and r["cash"] == 0]
    if included:
        return decision("run", min(included, key=rank), "eligible included capacity")
    waiting = [r for r in eligible if not r["available"] and r["cash"] == 0
               and r["reset_minutes"] is not None
               and 0 < r["reset_minutes"] <= request["deadline_minutes"]]
    if waiting and request["can_wait"]:
        chosen = min(waiting, key=lambda r: (r["reset_minutes"], rank(r)))
        return decision("defer", chosen, "recheck availability at wake-up")
    paid = [r for r in eligible if r["available"] and 0 < r["cash"] <= request["budget"]]
    if paid:
        chosen = min(paid, key=lambda r: (r["cash"], rank(r)))
        return decision("run", chosen, "available route within authorised budget")
    return {"action": "abstain", "resource": None, "cash": 0, "checks": "none",
            "reason": (f"no eligible resource within deadline and budget; {family} "
                       f"({','.join(FAMILY_CASES[family])}); no answer is issued")}


def scenarios():
    base = {"family": "F1", "use_case": "internal", "difficulty": 1,
            "high_impact": False, "can_wait": True, "deadline_minutes": 120, "budget": 0.30}
    complex_request = {**base, "family": "Combinations", "difficulty": 3}
    # Exhaust both free and subscription capacity to exercise defer/pay/abstain.
    exhausted = [dict(r, available=False, reset_minutes=60) if r["cash"] == 0 else dict(r)
                 for r in RESOURCES]
    return [
        ("simple", base, RESOURCES),
        ("complex", complex_request, RESOURCES),
        ("deferrable", complex_request, exhausted),
        ("urgent", {**complex_request, "can_wait": False, "deadline_minutes": 5}, exhausted),
        ("budget exhausted", {**complex_request, "can_wait": False, "budget": 0}, exhausted),
        ("high impact", {**complex_request, "use_case": "payout", "high_impact": True}, RESOURCES),
        ("unknown capability", {**complex_request, "difficulty": 4}, RESOURCES),
    ]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--scenario", help="show only the named scenario")
    args = parser.parse_args()
    found = False
    for name, request, resources in scenarios():
        if args.scenario and name != args.scenario:
            continue
        found = True
        print(json.dumps({"scenario": name, "nature": "simulation", "request": request,
                          "result": choose(request, resources)}))
    if not found:
        parser.error("unknown scenario")


if __name__ == "__main__":
    main()
