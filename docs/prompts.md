# Model-evaluation prompt record

## Prompts sent to the evaluated models

The exact system text and user template are versioned in [skeleton-multi-llm-en.py](../kit-td1/skeleton-multi-llm-en.py), `SYSTEM_PROMPT`, `USER_PROMPT_TEMPLATE` and `build_prompt` (lines 107–131). The user prompt inserts the versioned [schema](../kit-td1/schema.sql) and each question in [questions-td1.json](../kit-td1/questions-td1.json). It specifies integer cents excluding VAT, quantity multiplied by unit price, half-open time intervals, completed ages and a single SQLite SELECT.

`build_prompt` hashes `SYSTEM_PROMPT + "\n" + user_prompt` as UTF-8 SHA-256. The `prompt_sha256` column in [retained traces](../kit-td1/traces-td1.csv) identifies the submitted prompt. Equal prompt hashes support equal recorded prompt content, not independent reasoning or correctness. Data versions are checked separately with [the data manifest](../kit-td1/data/manifest.json).

The day-model replay is supplied by the instructor. No newly generated prompt is presented as the provenance of those supplied traces.
