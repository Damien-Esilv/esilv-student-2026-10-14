# TD 2 — Step 3: Routing Rule and Simulator (Pair C)

## 1. Exact TD 1 Accuracy Rates by Question Family

Sources: [model-question-comparison-en.csv](../../td1/model-question-comparison-en.csv) and [questions-td1.json](../../kit-td1/questions-td1.json) (20-question batch `C01`–`C20`).

| Family | TD 1 Cells | `cohere/north-mini-code:free` | `dots-studio/dots-3-note-preview:free` | `openai/gpt-oss-120b` | `openai/gpt-oss-20b` | `qwen/qwen3.8-27b` |
|---|---|---|---|---|---|---|
| **F1** (period) | `C01, C04, C05, C06, C07, C20` | **6/6** (100%) | **6/6** (100%) | **6/6** (100%) | **6/6** (100%) | **5/6** (83%, `C20` HTTP 429) |
| **F2** (completed age at a date) | `C02, C08, C09, C11` | **1/4** (25%, err. `C02, C08, C11`) | **2/4** (50%, err. `C08, C09`) | **4/4** (100%) | **1/4** (25%, err. `C02, C08, C11`) | **3/4** (75%, err. `C09`) |
| **F2b** (age at order) | `C10` | **0/1** (0%, `sql_invalid`) | **0/1** (0%, err. `C10`) | **1/1** (100%) | **1/1** (100%) | **0/1** (0%, `sql_invalid`) |
| **F3** (product list) | `C03, C12, C13, C14` | **4/4** (100%) | **4/4** (100%) | **4/4** (100%) | **4/4** (100%) | **4/4** (100%) |
| **Combinations** | `C15, C16, C17, C18, C19` | **2/5** (40%, err. `C15, C17, C19`) | **1/5** (20%, err. `C15-C18`) | **4/5** (80%, err. `C19`) | **5/5** (100%) | **2/5** (40%, err. `C15, C17, C19`) |

---

## 2. Sub-group One-Page Routing Rule

The rule uses the request's `family` (`F1`, `F2`, `F2b`, `F3`, `Combinations`) and `use_case` (`internal`, `customer`, `payout`). `high_impact=True` always requires payout checks. A missing/unknown family or an unknown usage causes abstention. Levels are eligibility filters, not a global accuracy ranking.

The aliases **120B**, **20B** and **Qwen** below mean their Groq routes; **Cohere** and **Dots** mean their free OpenRouter routes. The observed rates and question identifiers are in the preceding table. All these primary routes have simulated cash cost zero; the written order breaks equal-cost ties.

| Family | First model (TD 1 evidence) | Internal dashboard | Customer figure | Payout | Other eligible free routes, in order |
|---|---|---|---|---|---|
| F1 | Cohere, 6/6: C01,C04-C07,C20 | none if the selected route is 100%; otherwise 2/3 | 2/3 | 3/5 + reference + review | Dots, 120B, 20B, Qwen |
| F2 | 120B, 4/4: C02,C08,C09,C11 | 2/3 | 3/5 | 3/5 + reference + review | none |
| F2b | 120B, 1/1: C10 | 2/3 | 3/5 | 3/5 + reference + review | 20B |
| F3 | Cohere, 4/4: C03,C12-C14 | none if the selected route is 100%; otherwise 2/3 | 2/3 | 3/5 + reference + review | Dots, Qwen, 120B, 20B |
| Combinations | 20B, 5/5: C15-C19 | 2/3 | 3/5 | 3/5 + reference + review | none |

All quorum checks also require read-only SQL execution. The 2/3 panel is 120B/Cohere/Qwen; 3/5 adds 20B/Dots. Unavailable members stay in the declared denominator. If the required quorum abstains, no answer is issued. An initial response can be reused only when its model is in that panel; other checking calls must also be counted in TD 3.

**Fallback and timing:** select an available eligible zero-cash route first, by allocation then the family order above. If no eligible free route is available, the existing simulated Claude subscription can serve as an **untested fallback**, with checks. If no included capacity is available, wait only when the request allows it and the announced refill fits the deadline; recheck availability on waking. Otherwise use the simulated paid 120B route within budget, or abstain. Claude has no TD 1 result; the paid 120B route has not been tested either. The Groq model's results do not prove that paying improves accuracy.

**Checks follow the selected resource:** Qwen has 5/6 on F1, so it never receives `none` on F1; its 4/4 on F3 permits `none` only for an internal, low-stakes use. Customer/payout checks also apply to every fallback.

**Limits and costs:** these twenty questions support only a batch-specific policy, not a general error guarantee. `cash`/`allocation` are fictional simulator amounts, and `available` is a scenario assumption. TD 3 costs must use trace tokens and the dated prices of the day. The simulator describes checks; it does not execute them or measure their cost. The independent SQL reference exists only on this test bench.

---

## 3. Simulator Outputs (`kit-td1/atelier-routage.py`)

### Before Adaptation (`python3 atelier-routage.py`)
```json
{"scenario": "simple", "nature": "simulation", "request": {"difficulty": 1, "high_impact": false, "can_wait": true, "deadline_minutes": 120, "budget": 0.3}, "result": {"action": "run", "resource": "small-free", "cash": 0, "checks": "read-only execution and value check", "reason": "eligible included capacity"}}
{"scenario": "complex", "nature": "simulation", "request": {"difficulty": 3, "high_impact": false, "can_wait": true, "deadline_minutes": 120, "budget": 0.3}, "result": {"action": "run", "resource": "senior-subscription", "cash": 0, "checks": "read-only execution and value check", "reason": "eligible included capacity"}}
{"scenario": "deferrable", "nature": "simulation", "request": {"difficulty": 3, "high_impact": false, "can_wait": true, "deadline_minutes": 120, "budget": 0.3}, "result": {"action": "defer", "resource": "senior-subscription", "cash": 0, "checks": "read-only execution and value check", "reason": "recheck availability at wake-up", "wake_in_minutes": 60}}
{"scenario": "urgent", "nature": "simulation", "request": {"difficulty": 3, "high_impact": false, "can_wait": false, "deadline_minutes": 5, "budget": 0.3}, "result": {"action": "run", "resource": "senior-api", "cash": 0.3, "checks": "read-only execution and value check", "reason": "available route within the authorised budget"}}
{"scenario": "budget exhausted", "nature": "simulation", "request": {"difficulty": 3, "high_impact": false, "can_wait": false, "deadline_minutes": 120, "budget": 0}, "result": {"action": "abstain", "resource": null, "cash": 0, "checks": "read-only execution and value check", "reason": "no eligible resource within deadline and budget"}}
{"scenario": "high impact", "nature": "simulation", "request": {"difficulty": 3, "high_impact": true, "can_wait": true, "deadline_minutes": 120, "budget": 0.3}, "result": {"action": "run", "resource": "senior-subscription", "cash": 0, "checks": "source verification and human review", "reason": "eligible included capacity"}}
{"scenario": "unknown capability", "nature": "simulation", "request": {"difficulty": 4, "high_impact": false, "can_wait": true, "deadline_minutes": 120, "budget": 0.3}, "result": {"action": "abstain", "resource": null, "cash": 0, "checks": "read-only execution and value check", "reason": "no eligible resource within deadline and budget"}}
```

### After Adaptation

The seven scenarios below were run with the routing simulator. `family` and `use_case` are explicit. For `deferrable`, `urgent` and `budget exhausted`, all zero-cash routes (including 20B and the subscription) are simulated as unavailable with a 60-minute refill. This makes the waiting/paid/abstention branches observable.

Command from the repository root: `python kit-td1/atelier-routage.py`. No provider is called.

```json
{"scenario": "simple", "nature": "simulation", "request": {"family": "F1", "use_case": "internal", "difficulty": 1, "high_impact": false, "can_wait": true, "deadline_minutes": 120, "budget": 0.3}, "result": {"action": "run", "resource": "cohere/north-mini-code:free", "cash": 0.0, "checks": "none", "reason": "eligible included capacity; use=internal; TD1 F1: 6/6 (C01,C04,C05,C06,C07,C20)"}}
{"scenario": "complex", "nature": "simulation", "request": {"family": "Combinations", "use_case": "internal", "difficulty": 3, "high_impact": false, "can_wait": true, "deadline_minutes": 120, "budget": 0.3}, "result": {"action": "run", "resource": "openai/gpt-oss-20b#groq", "cash": 0.0, "checks": "quorum 2-of-3 + read-only SQL execution", "reason": "eligible included capacity; use=internal; TD1 Combinations: 5/5 (C15,C16,C17,C18,C19)"}}
{"scenario": "deferrable", "nature": "simulation", "request": {"family": "Combinations", "use_case": "internal", "difficulty": 3, "high_impact": false, "can_wait": true, "deadline_minutes": 120, "budget": 0.3}, "result": {"action": "defer", "resource": "openai/gpt-oss-20b#groq", "cash": 0, "checks": "quorum 2-of-3 + read-only SQL execution", "reason": "recheck availability at wake-up; use=internal; TD1 Combinations: 5/5 (C15,C16,C17,C18,C19)", "wake_in_minutes": 60}}
{"scenario": "urgent", "nature": "simulation", "request": {"family": "Combinations", "use_case": "internal", "difficulty": 3, "high_impact": false, "can_wait": false, "deadline_minutes": 5, "budget": 0.3}, "result": {"action": "run", "resource": "openai/gpt-oss-120b#openrouter", "cash": 0.3, "checks": "quorum 2-of-3 + read-only SQL execution", "reason": "available route within authorised budget; use=internal; simulated paid route, not tested in TD1; same model on Groq: 4/5 (C15,C16,C17,C18,C19); paying does not establish better accuracy"}}
{"scenario": "budget exhausted", "nature": "simulation", "request": {"family": "Combinations", "use_case": "internal", "difficulty": 3, "high_impact": false, "can_wait": false, "deadline_minutes": 120, "budget": 0}, "result": {"action": "abstain", "resource": null, "cash": 0, "checks": "none", "reason": "no eligible resource within deadline and budget; Combinations (C15,C16,C17,C18,C19); no answer is issued"}}
{"scenario": "high impact", "nature": "simulation", "request": {"family": "Combinations", "use_case": "payout", "difficulty": 3, "high_impact": true, "can_wait": true, "deadline_minutes": 120, "budget": 0.3}, "result": {"action": "run", "resource": "openai/gpt-oss-20b#groq", "cash": 0.0, "checks": "quorum 3-of-5 + independent reference check and human review", "reason": "eligible included capacity; use=payout; TD1 Combinations: 5/5 (C15,C16,C17,C18,C19)"}}
{"scenario": "unknown capability", "nature": "simulation", "request": {"family": "Combinations", "use_case": "internal", "difficulty": 4, "high_impact": false, "can_wait": true, "deadline_minutes": 120, "budget": 0.3}, "result": {"action": "abstain", "resource": null, "cash": 0, "checks": "none", "reason": "no eligible resource within deadline and budget; Combinations (C15,C16,C17,C18,C19); no answer is issued"}}
```

---

## 4. Priority Order Analysis in `choose`

1. **Available included capacity before waiting.** The function checks eligible, available resources with `cash == 0` before it checks refill times. Within that set it minimises `allocation`, then the explicit family order. An available subscription therefore wins over waiting for an exhausted free route, but an available eligible free route wins when its allocation is lower. The family filter prevents 20B's 5/5 on combinations from making it a first choice on F2, where it has 1/4.
2. **Waiting, paid route, abstention.** When no included resource is available, a deferrable request waits only if its refill is within the deadline. The earliest refill is chosen, with allocation and family order breaking ties, and availability must be checked again on waking. An urgent request instead uses an eligible available paid route within budget, or abstains.
3. **When the first priority should be reversed.** A nonurgent request can be deferred to preserve scarce subscription quota for urgent/high-stakes work, provided a suitable free route can refill before the deadline. This is an operational alternative, not the policy implemented by the current function.
