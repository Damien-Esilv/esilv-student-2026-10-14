# TD 2 Report — The Quorum and the Routing Rule

## Step 1 — The *k*-of-*n* Vote (Pair A)

### 1.1 Completed Method (`kit-td1/skeleton-multi-llm-en.py`)

```python
def vote_k_sur_n(self, traces_question: list, k: int):
        """TD 2 contract. `traces_question` holds the proposals of the panel for one
        question, as built by `atelier-vote.py`. Each proposal carries `provider`,
        `model_requested`, `value` (integer cents or None) and `verdict`
        (`executed` or `error`). No reference is passed in: the vote decides
        first, the comparison with your reference comes after.

          1. Only executed proposals that carry a value vote. An error or an
             unavailable member stays in n and casts no vote.
          2. k is a strict majority: n // 2 < k <= n, otherwise raise ValueError.
          3. Two proposals with the same (provider, model_requested) are refused
             with a ValueError: a duplicate is not a second vote.
          4. If a value reaches k votes, return
             {"consensus": True, "value": v, "votes": count, "models": [...]}
             where models lists "provider:model_requested" of the agreeing
             members.
          5. Otherwise return {"consensus": False, "value": None,
             "votes": largest count, "models": []}. Never invent a value.

        Seen in lecture 2: models trained on close data are wrong together, so a
        consensus is not a proof of correctness. Keep the panel to distinct model
        families, and look in your traces for a case where several models agree
        on a wrong value.
        """
        n = len(traces_question)
        if not (isinstance(k, int) and (n // 2) < k <= n):
            raise ValueError(f"k must be a strict majority: {n // 2} < k <= {n}, got {k}")

        seen_models = set()
        for item in traces_question:
            provider = getattr(item, "provider", None) if not isinstance(item, dict) else item.get("provider")
            model = getattr(item, "model_requested", None) if not isinstance(item, dict) else item.get("model_requested")
            key = (provider, model)
            if key in seen_models:
                raise ValueError(f"Duplicate proposal from the same provider and model pair: {key}")
            seen_models.add(key)

        from collections import defaultdict
        votes_by_value = defaultdict(list)

        for item in traces_question:
            provider = getattr(item, "provider", None) if not isinstance(item, dict) else item.get("provider")
            model = getattr(item, "model_requested", None) if not isinstance(item, dict) else item.get("model_requested")
            verdict = getattr(item, "verdict", None) if not isinstance(item, dict) else item.get("verdict")
            val = getattr(item, "value", None) if not isinstance(item, dict) else item.get("value")

            if verdict == "executed" and val is not None and not isinstance(val, bool):
                try:
                    val = int(val)
                except (ValueError, TypeError):
                    continue
                votes_by_value[val].append(f"{provider}:{model}")

        max_votes = 0
        winner_val = None
        winner_models = []

        for val, models in votes_by_value.items():
            count = len(models)
            if count > max_votes:
                max_votes = count
            if count >= k:
                winner_val = val
                winner_models = models

        if winner_val is not None:
            return {"consensus": True, "value": winner_val,"votes": len(winner_models),"models": winner_models,}
        else:
            return {"consensus": False,"value": None,"votes": max_votes,"models": [],}
```

### 1.2 Twenty-Question Comparison Table: 2-of-3 vs 3-of-5

* **Fixed 2-of-3 panel ($n=3, k=2$)**: `openai/gpt-oss-120b` (Groq), `cohere/north-mini-code:free` (OpenRouter), `qwen/qwen3.8-27b` (Groq).
* **3-of-5 quorum ($n=5, k=3$)**: the 3 models above + `openai/gpt-oss-20b` (Groq) + `dots-studio/dots-3-note-preview:free` (OpenRouter).

| Case | Reference (cents) | 2-of-3 Decision | 2/3 Value (cents) | 2/3 Votes | 2/3 Compliant? | 3-of-5 Decision | 3/5 Value (cents) | 3/5 Votes | 3/5 Compliant? | Decision Change / Observed Deviation |
|:---:|---:|:---:|---:|:---:|:---:|:---:|---:|:---:|:---:|:---|
| **C01** | 792800 | Consensus | 792800 | 3/3 | Compliant | Consensus | 792800 | 5/5 | Compliant | Unchanged (Unanimity 3/3 → 5/5) |
| **C02** | 590320 | Consensus | 590320 | 2/3 | Compliant | Consensus | 590320 | 3/5 | Compliant | Shifted margin: 2/3 → 3/5 (Cohere & GPT-20B return 0; Dots votes 590,320) |
| **C03** | 936350 | Consensus | 936350 | 3/3 | Compliant | Consensus | 936350 | 5/5 | Compliant | Unchanged (Unanimity 3/3 → 5/5) |
| **C04** | 2826250 | Consensus | 2826250 | 3/3 | Compliant | Consensus | 2826250 | 5/5 | Compliant | Unchanged (Unanimity 3/3 → 5/5) |
| **C05** | 38480 | Consensus | 38480 | 3/3 | Compliant | Consensus | 38480 | 5/5 | Compliant | Unchanged (Unanimity 3/3 → 5/5) |
| **C06** | 0 | Consensus | 0 | 3/3 | Compliant | Consensus | 0 | 5/5 | Compliant | Unchanged (Unanimity 3/3 → 5/5; correct `COALESCE` on empty set) |
| **C07** | 13970 | Consensus | 13970 | 3/3 | Compliant | Consensus | 13970 | 5/5 | Compliant | Unchanged (Unanimity 3/3 → 5/5) |
| **C08** | 605580 | **Consensus** | 605580 | **2/3** | **Compliant** | **Abstention** | None | **2/5** | **None** | **MAJOR CHANGE: Consensus → Abstention** (GPT-20B and Dots diverge on 25,920 and 523,000) |
| **C09** | 487980 | Consensus | 487980 | 2/3 | Compliant | Consensus | 487980 | 3/5 | Compliant | Shifted margin: 2/3 → 3/5 (Qwen returns 0; GPT-20B secures the 3rd vote) |
| **C10** | 558980 | Abstention | None | 1/3 | None | Abstention | None | 2/5 | None | Double abstention; 2 SQL errors in 2/3 (Cohere syntax, Qwen join) |
| **C11** | 446690 | Consensus | 446690 | 2/3 | Compliant | Consensus | 446690 | 3/5 | Compliant | Shifted margin: 2/3 → 3/5 (Cohere and GPT-20B fail; Dots votes 446,690) |
| **C12** | 1666490 | Consensus | 1666490 | 3/3 | Compliant | Consensus | 1666490 | 5/5 | Compliant | Unchanged (Unanimity 3/3 → 5/5) |
| **C13** | 107740 | Consensus | 107740 | 3/3 | Compliant | Consensus | 107740 | 5/5 | Compliant | Unchanged (Unanimity 3/3 → 5/5) |
| **C14** | 0 | Consensus | 0 | 3/3 | Compliant | Consensus | 0 | 5/5 | Compliant | Unchanged (Unanimity 3/3 → 5/5) |
| **C15** | 168680 | Abstention | None | 1/3 | None | Abstention | None | 2/5 | None | Double abstention; dispersion (168,680 gets 2 votes < k=3) |
| **C16** | 376740 | Consensus | 376740 | 3/3 | Compliant | Consensus | 376740 | 4/5 | Compliant | Shifted margin: 3/3 → 4/5 (Dots fails at 211,260) |
| **C17** | 258180 | Abstention | None | 1/3 | None | Abstention | None | 2/5 | None | Double abstention; Dots SQL syntax error (`near "AS"`) |
| **C18** | 62480 | Consensus | 62480 | 3/3 | Compliant | Consensus | 62480 | 4/5 | Compliant | Shifted margin: 3/3 → 4/5 (Dots fails at 39,580) |
| **C19** | 1990 | Abstention | None | 1/3 | None | Abstention | None | 2/5 | None | Double abstention; 2/3 panel fails completely; GPT-20B and Dots have 1,990 (2 < 3) |
| **C20** | 1106090 | Consensus | 1106090 | 2/3 | Compliant | Consensus | 1106090 | 4/5 | Compliant | Shifted margin: 2/3 → 4/5; **Fault tolerance**: Qwen hit HTTP 429 |

Values are integer EUR cents excluding VAT. `None` means that no value is returned on abstention; it is not zero. Votes on an abstention show the largest group agreeing on a value. The reference is compared only after the vote.

The table uses the last attempt in the five primary source files identified by `td1/model-question-comparison-en.csv`, with Dots from `td1/raw-traces/traces-E.csv`. The separate additional Dots run is excluded. It contains 16 correct consensuses and 4 abstentions for 2-of-3, and 15 correct consensuses and 5 abstentions for 3-of-5.

### 1.3 Detailed Analysis of Deviations and Key Takeaways

1. **The C08 Tipping Point (Consensus Turning into Abstention):**
   - *Question*: revenue from customers aged 25 on 2026-09-24.
   - *Exact trace values*: `gpt-120b` = `605580` (correct), `cohere` = `1188090` (incorrect), `qwen` = `605580` (correct), `gpt-20b` = `25920` (incorrect), `dots-3` = `523000` (incorrect).
   - *Mechanism*: In the 2-of-3 panel, `gpt-120b` and `qwen` agree on the right date boundary, meeting $k=2$. Moving to 5 models adds `gpt-20b` and `dots-3`, which both miscalculate the age condition and return distinct wrong values. The true value `605580` only gathers 2 votes out of 5 (< $k=3$), so the 3-of-5 quorum **abstains**.
   - *Takeaway*: In this batch, the two additional models disagree on C08 and reduce coverage from 16/20 to 15/20. Both panels have zero observed wrong consensuses; this does not establish a general safety advantage or model ranking.

2. **Infrastructure Resilience on C20 (Absorbing an HTTP 429 Error):**
   - *Trace*: `qwen/qwen3.8-27b` hits a tokens-per-minute rate limit (`http_status=429`, `verdict=not_executed`).
   - *Mechanism*: In 2-of-3, only two models run (`gpt-120b` and `cohere` at `1106090`), barely clearing $k=2$. In 3-of-5, `gpt-20b` and `dots-3` execute cleanly and also vote `1106090`. The quorum reaches **4 votes out of 5**, absorbing Qwen's temporary outage.

3. **Filtering Out Malformed SQL Queries (C10 and C17):**
   - On C10, `cohere` throws a SQLite syntax error (`syntax_error near ")"`), while `qwen` hits a runtime error (`runtime_error no such column: p.price` due to a missing join on `product`).
   - On C17, `dots-3` generates invalid syntax (`syntax_error near "AS"`).
   - Because these queries fail before returning a value, they do not vote (`verdict != "executed"`), preventing corrupted outputs from skewing the consensus.

4. **Simple Control Questions (F1 and F3):**
   - 100% unanimity (5/5) on the 9 pure period and product-list questions (`C01, C03, C04, C05, C06, C07, C12, C13, C14`), confirming Pair C's routing choice to use a fast free model without heavy checking for low-stakes internal dashboards.

---

## Step 2 — SQL Wrong Consensus (Pair B)

### 2.1 Case Studied and Results

Question **C02** asks for the total revenue excluding VAT, in euro cents, across **all orders placed by customers who are exactly 25 years old on 25 September 2026**. This case comes from our TD 1 batch of 21 October 2026 (`nature=real`). The stored queries were re-executed locally on `kit-td1/data/boutique.sqlite` with no new model calls.

The C02 reference value in [reference-td1.csv](../kit-td1/reference-td1.csv) is **590,320 cents**. The five retained answers are:

| Provider and Model | Value (cents) | Verdict | Source Trace in `td1/raw-traces` |
|---|---:|---|---|
| Groq / `openai/gpt-oss-120b` | 590,320 | correct | `traces-gpt120b-C01-C20.csv` |
| OpenRouter / `cohere/north-mini-code:free` | 0 | incorrect | `traces-C.csv` |
| Groq / `qwen/qwen3.8-27b` | 590,320 | correct | `traces-D.csv` |
| Groq / `openai/gpt-oss-20b` | 0 | incorrect | `traces-gpt20b-C01-C20.csv` |
| OpenRouter / `dots-studio/dots-3-note-preview:free` | 590,320 | correct | `traces-E.csv` |

All five C02 cells appear in [traces-td1.csv](../kit-td1/traces-td1.csv). For Dots, we retain the main batch `traces-E.csv`, consistent with the [TD 1 comparison table](../td1/model-question-comparison-en.csv).

**GPT-OSS 20B** and **Cohere** share the exact same wrong value, **0**, with a gap of **590,320 cents** from the reference.

### 2.2 SQL Queries and Root Causes

**GPT-OSS 20B** — cell `groq:openai/gpt-oss-20b:C02`, attempt 1, in [traces-gpt20b-C01-C20.csv](../td1/raw-traces/traces-gpt20b-C01-C20.csv). Original query:

```sql
SELECT COALESCE(SUM(o.quantity_product * p.price), 0) AS revenue_cents
FROM orders o
JOIN customers c ON o.customer_id = c.customer_id
JOIN product p ON o.product_id = p.product_id
WHERE c.birth_date > '2025-09-25' AND c.birth_date <= '2026-09-25';
```

The filter selects people born in the year preceding 25 September 2026 instead of customers aged 25. The correct window is **`2000-09-25 < birth_date <= 2001-09-25`**: the lower bound excludes customers already aged 26, while the upper bound includes those turning 25 on that day. No customer matches the faulty filter; the query runs without error and `COALESCE` returns **0**.

**Cohere** — cell `openrouter:cohere/north-mini-code:free:C02`, attempt 1, in [traces-C.csv](../td1/raw-traces/traces-C.csv). Original query:

```sql
SELECT COALESCE(SUM(o.quantity_product * p.price), 0) AS revenue_cents
FROM customers c
JOIN orders o ON c.customer_id = o.customer_id
JOIN product p ON o.product_id = p.product_id
WHERE c.birth_date <= '2026-09-25' AND c.birth_date > date('2026-09-25', '-26 years')
AND c.birth_date <= date('2026-09-25', '-25 years') AND c.birth_date > date('2026-09-25', '-26 years')
AND o.date >= '2026-09-25 00:00:00' AND o.date < '2027-09-25 00:00:00';
```

The age filter is correct despite repeated conditions. The bug is adding the two `o.date` restrictions: C02 asks for **all orders**, without a period filter. Since the latest order in the database is on **20 September 2026 at 19:24:25**, no order matches the added period and the query also returns **0**.

Both models return the same wrong value for **two different reasons**: a wrong birth-date window and a spurious order-date filter.

### 2.3 Delta Diagnostic SQL Query and Independent Check

Both faulty queries select zero rows, so the missed amounts correspond to all orders of customers truly aged 25 on `2026-09-25`. The [delta diagnostic query](../td2/B-consensus/diagnostic-c02.sql), executed on `kit-td1/data/boutique.sqlite`, lists these customers and their revenue excluding VAT:

```sql
SELECT c.customer_id,
       c.birth_date,
       SUM(o.quantity_product * p.price) AS revenue_cents
FROM customers c
JOIN orders o ON c.customer_id = o.customer_id
JOIN product p ON o.product_id = p.product_id
WHERE c.birth_date > '2000-09-25'
  AND c.birth_date <= '2001-09-25'
GROUP BY c.customer_id, c.birth_date
ORDER BY c.customer_id;
```

| Customer | Birth Date | Revenue Missed by Both Models (cents) |
|---|---|---:|
| `C001` | `2001-09-25` | 135,000 |
| `C002` | `2001-09-24` | 25,920 |
| `C005` | `2000-09-26` | 150,240 |
| `C007` | `2000-11-30` | 118,740 |
| `C008` | `2001-05-15` | 99,090 |
| `C009` | `2001-03-10` | 61,330 |
| **Total** | | **590,320** |

These six customers account for the exact gap for both models: **590,320 - 0 = 590,320 cents**. No rows are wrongly added by either query; all differences are omissions.

**Independent check:** a Python calculation directly over `customers.csv`, `orders.csv`, and `product.csv`, without running SQL, reproduces the exact same per-customer amounts and total.

### 2.4 Quorums and Verification with Pair A

| Declared Panel | Threshold | Votes for `590,320` | Votes for `0` | Decision Confirmed with Pair A's Code |
|---|---:|---:|---:|---|
| `gpt-oss-120b`, `cohere`, `qwen` | 2 of 3 | 2 | 1 | Consensus on `590,320`, correct |
| All five TD 1 models above | 3 of 5 | 3 | 2 | Consensus on `590,320`, correct |

In 2-of-3, `gpt-oss-120b` and `qwen` vote for the right value; in 3-of-5, `dots-3` provides the third vote. **The wrong agreement between `gpt-oss-20b` and `cohere` is outvoted in both configurations.**

**Verification with Pair A (18 November 2026):** running `atelier-vote.py --traces traces-td1.csv --case C02 --panel 3` and `--panel 5` reproduces our manual counts (`consensus: true`, `value: 590320`, `votes: 2` for 2-of-3; `votes: 3` for 3-of-5; `matches_reference: true`). This demonstrates that two models can agree on the same wrong value from completely different SQL mistakes, and why independent data/filter checks remain essential.

---

## Step 3 — Routing Rule and Simulator (Pair C)

### 3.1 Exact TD 1 Accuracy Rates by Question Family

Sources: [model-question-comparison-en.csv](../td1/model-question-comparison-en.csv) and [questions-td1.json](../kit-td1/questions-td1.json) (20-question batch `C01`–`C20`).

| Family | TD 1 Cells | `cohere/north-mini-code:free` | `dots-studio/dots-3-note-preview:free` | `openai/gpt-oss-120b` | `openai/gpt-oss-20b` | `qwen/qwen3.8-27b` |
|---|---|---|---|---|---|---|
| **F1** (period) | `C01, C04, C05, C06, C07, C20` | **6/6** (100%) | **6/6** (100%) | **6/6** (100%) | **6/6** (100%) | **5/6** (83%, `C20` HTTP 429) |
| **F2** (completed age at a date) | `C02, C08, C09, C11` | **1/4** (25%, err. `C02, C08, C11`) | **2/4** (50%, err. `C08, C09`) | **4/4** (100%) | **1/4** (25%, err. `C02, C08, C11`) | **3/4** (75%, err. `C09`) |
| **F2b** (age at order) | `C10` | **0/1** (0%, `sql_invalid`) | **0/1** (0%, err. `C10`) | **1/1** (100%) | **1/1** (100%) | **0/1** (0%, `sql_invalid`) |
| **F3** (product list) | `C03, C12, C13, C14` | **4/4** (100%) | **4/4** (100%) | **4/4** (100%) | **4/4** (100%) | **4/4** (100%) |
| **Combinations** | `C15, C16, C17, C18, C19` | **2/5** (40%, err. `C15, C17, C19`) | **1/5** (20%, err. `C15-C18`) | **4/5** (80%, err. `C19`) | **5/5** (100%) | **2/5** (40%, err. `C15, C17, C19`) |

### 3.2 Sub-group One-Page Routing Rule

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

### 3.3 Simulator Outputs (`kit-td1/atelier-routage.py`)

#### Before Adaptation (`python3 atelier-routage.py`)
```json
{"scenario": "simple", "nature": "simulation", "request": {"difficulty": 1, "high_impact": false, "can_wait": true, "deadline_minutes": 120, "budget": 0.3}, "result": {"action": "run", "resource": "small-free", "cash": 0, "checks": "read-only execution and value check", "reason": "eligible included capacity"}}
{"scenario": "complex", "nature": "simulation", "request": {"difficulty": 3, "high_impact": false, "can_wait": true, "deadline_minutes": 120, "budget": 0.3}, "result": {"action": "run", "resource": "senior-subscription", "cash": 0, "checks": "read-only execution and value check", "reason": "eligible included capacity"}}
{"scenario": "deferrable", "nature": "simulation", "request": {"difficulty": 3, "high_impact": false, "can_wait": true, "deadline_minutes": 120, "budget": 0.3}, "result": {"action": "defer", "resource": "senior-subscription", "cash": 0, "checks": "read-only execution and value check", "reason": "recheck availability at wake-up", "wake_in_minutes": 60}}
{"scenario": "urgent", "nature": "simulation", "request": {"difficulty": 3, "high_impact": false, "can_wait": false, "deadline_minutes": 5, "budget": 0.3}, "result": {"action": "run", "resource": "senior-api", "cash": 0.3, "checks": "read-only execution and value check", "reason": "available route within the authorised budget"}}
{"scenario": "budget exhausted", "nature": "simulation", "request": {"difficulty": 3, "high_impact": false, "can_wait": false, "deadline_minutes": 120, "budget": 0}, "result": {"action": "abstain", "resource": null, "cash": 0, "checks": "read-only execution and value check", "reason": "no eligible resource within deadline and budget"}}
{"scenario": "high impact", "nature": "simulation", "request": {"difficulty": 3, "high_impact": true, "can_wait": true, "deadline_minutes": 120, "budget": 0.3}, "result": {"action": "run", "resource": "senior-subscription", "cash": 0, "checks": "source verification and human review", "reason": "eligible included capacity"}}
{"scenario": "unknown capability", "nature": "simulation", "request": {"difficulty": 4, "high_impact": false, "can_wait": true, "deadline_minutes": 120, "budget": 0.3}, "result": {"action": "abstain", "resource": null, "cash": 0, "checks": "read-only execution and value check", "reason": "no eligible resource within deadline and budget"}}
```

#### After Adaptation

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

### 3.4 Priority Order Analysis in `choose`

1. **Available included capacity before waiting.** The function checks eligible, available resources with `cash == 0` before it checks refill times. Within that set it minimises `allocation`, then the explicit family order. An available subscription therefore wins over waiting for an exhausted free route, but an available eligible free route wins when its allocation is lower. The family filter prevents 20B's 5/5 on combinations from making it a first choice on F2, where it has 1/4.
2. **Waiting, paid route, abstention.** When no included resource is available, a deferrable request waits only if its refill is within the deadline. The earliest refill is chosen, with allocation and family order breaking ties, and availability must be checked again on waking. An urgent request instead uses an eligible available paid route within budget, or abstains.
3. **When the first priority should be reversed.** A nonurgent request can be deferred to preserve scarce subscription quota for urgent/high-stakes work, provided a suitable free route can refill before the deadline. This is an operational alternative, not the policy implemented by the current function.

---

## Prompts, Limitations, Contributions, and Next Steps

* **Prompts:** unchanged since TD 1 (`SYSTEM_PROMPT` and `USER_PROMPT_TEMPLATE` in `kit-td1/skeleton-multi-llm-en.py`).
* **Limitations:** all measurements come from the 20-question TD 1 batch (`traces-td1.csv`), which supports batch-specific hypotheses rather than general error rates or permanent rankings; `atelier-routage.py` uses simulated availability scenarios.
* **Pair A:** implemented strict $k$-of-$n$ voting in `skeleton-multi-llm-en.py`, added multi-panel support to `atelier-vote.py`, built the 20-question 2-of-3 vs 3-of-5 comparison table, and analysed deviations (`C08`, `C20` HTTP 429, `C10`/`C17` SQL errors, `F1`/`F3` unanimity).
* **Pair B:** identified the `C02` wrong agreement between `gpt-oss-20b` and `cohere`, diagnosed both distinct SQL root causes, ran the delta query on `data/boutique.sqlite` with an independent CSV check, and verified 2-of-3 / 3-of-5 quorums with Pair A's code.
* **Pair C:** computed exact TD 1 accuracy rates per family (`F1`, `F2`, `F2b`, `F3`, `Combinations`), wrote the one-page routing rule, adapted `kit-td1/atelier-routage.py`, and analysed the priority order in `choose`.
* **Next steps (TD 3):** price each configuration (single model, 2-of-3, 3-of-5, escalation) using dated portfolio rates and select the final architecture for a named use case.
