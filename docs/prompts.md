# Prompt record

## Prompts sent to the evaluated models

The exact system text and user template are versioned in [skeleton-multi-llm-en.py](../kit-td1/skeleton-multi-llm-en.py), `SYSTEM_PROMPT`, `USER_PROMPT_TEMPLATE` and `build_prompt` (lines 107–131). The user prompt inserts the versioned [schema](../kit-td1/schema.sql) and each question in [questions-td1.json](../kit-td1/questions-td1.json). It specifies integer cents excluding VAT, quantity multiplied by unit price, half-open time intervals, completed ages and a single SQLite SELECT.

`build_prompt` hashes `SYSTEM_PROMPT + "\n" + user_prompt` as UTF-8 SHA-256. The `prompt_sha256` column in [retained traces](../kit-td1/traces-td1.csv) identifies the submitted prompt. Equal prompt hashes support equal recorded prompt content, not independent reasoning or correctness. Data versions are checked separately with [the data manifest](../kit-td1/data/manifest.json).

The day-model replay is supplied by the instructor. No newly generated prompt is presented as the provenance of those supplied traces.

## Coding and writing assistance

Codex assisted with the code, reports, SQL diagnosis, cost calculations and presentation. The following are exact user requests retained in the working conversation, including their original spelling:

> Ok fais moi une version avec uniquement ce qui est demandé pour la partie B, prête à intégrer dans reports/td2.md, en précisant qu’on attend encore le code de A.

> Les fichiers dans le dossier je parle surtout. Typiqment si c'est pas demande, pk s'embeter avec verifier_c02.py ? Tiens toi en a l'enonce.

> Bah vasy fait la B si tu peux seulement. Si il faut dautre ressource ou quoi, dit le.

The accepted scenario is a customer-facing figure with E = 200 USD/error and A = 2 USD/abstention, explicitly educational assumptions taken from Lecture 3, not measured business losses.

Finalization requests:

> ok c bon. re Regarde le projet, et dit moi si tout est bon pour un rendu. Si non, dit moi c3 quil reste a faoire

> Bah vasy fait les changement , tu toccupe de toutes les parte desormais

The finalization work checks retained evidence, corrects the implementation and documentation, reproduces the modified case, and keeps missing costs and unmeasured reviews explicit. Results must be explained and owned by the group; AI assistance is not evidence that a human cross-review or an oral defence took place.

This is the available prompt record, not a claim that every earlier coding exchange was exported. No missing historical prompt is reconstructed and labelled verbatim.

## Group validation and finalization

After the A-to-B, B-to-C and C-to-A cross-review tasks and source checks were explained, a subgroup member reported the teammates' validation and authorized finalization:

> Mes collegue ont valide et te laisse main libre

This confirmation was received on 11 December 2026. It is recorded as group sign-off; it does not supply individual reviewer names or change the attribution of the technical recalculations to Codex.
