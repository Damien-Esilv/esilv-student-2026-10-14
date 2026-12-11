# Next GenAI

**ESILV — Trustworthy Generative AI — DIA7, subgroup 5**

This repository contains the three lab sessions on numerical reliability, voting/routing and cost-based decisions. The SQL task returns integer euro cents excluding VAT. Economic costs in TD3 are USD excluding tax.

## Reports and deliverables

| Session | Report | Main evidence |
|---|---|---|
| TD1: independent references and five-model comparison | [reports/td1.md](reports/td1.md) | [100-cell comparison](td1/model-question-comparison-en.csv), [raw attempts](kit-td1/traces-td1.csv), [reference](kit-td1/reference-td1.csv) |
| TD2: quorum, shared SQL error and routing | [reports/td2.md](reports/td2.md) | [A](td2/A-quorum/rapport-binome-a.md), [B](td2/B-consensus/rapport-binome-b.md), [C](td2/C-routing/rapport-binome-c.md) |
| TD3: economic decision and modified case | [reports/td3.md](reports/td3.md) | [Rebuild instructions](td3/README.md), [baseline table](td3/configuration-comparison.csv), [modified table](td3/modified-case-table.csv), [three slides](td3/slides-b.pptx) |

## Local reproduction

Use Python 3 (standard library only), from the repository root. These commands do not call model providers or require an API key:

```powershell
python kit-td1/verify-data.py
python kit-td1/sandbox_sqlite.py --db kit-td1/data/boutique.sqlite
python kit-td1/atelier-vote.py --traces kit-td1/traces-td1.csv --case all --panel 3
python kit-td1/atelier-vote.py --traces kit-td1/traces-td1.csv --case all --panel 5
python kit-td1/atelier-routage.py
python td3/calcul-couts-a.py
python td3/calcul-resultats-b.py --costs td3/configuration-comparison.csv --report td3/decision.md
python td3/calcul-resultats-b.py --diagnostic-c19
python td3/calcul-analyse-c.py
python td3/calcul-cas-modifie.py --report td3/modified-case.md
```

See [td3/README.md](td3/README.md) for the cost convention and a complete hand calculation. The original TD1 attempts and the instructor's day files are retained unchanged. Day-model results are replay evidence; the withdrawn-model case is a counterfactual simulation, not new live provider traffic.

## Contributions and validation

Pair A covers votes and cost reconstruction; pair B covers SQL diagnoses, outcomes, decisions and slides; pair C covers routing, tipping points and uncertainty. The following TD3 assignments and review cycle were confirmed by Ilias Hormatallah. The full team roster is retained below.

| TD3 part | Authors identified | Reviewers |
|---|---|---|
| A — calls and costs | Malo Gervaise, Damien Catau | Benoit Payet, Maximilien Studer |
| B — outcomes, decision and slides | Ilias Hormatallah | Malo Gervaise, Damien Catau |
| C — tipping points and uncertainty | Benoit Payet, Maximilien Studer | Ilias Hormatallah |

The [model-evaluation prompt record](docs/prompts.md) documents the prompts sent to the evaluated models. Collective approval of the TD3 work by DIA7, subgroup 5 was confirmed through a subgroup member on 11 December 2026. The [review of B](td3/review-A.md), [review of C](td3/review-B.md) and [review of A](td3/review-C.md) each identify the reviewers, record the completed technical findings and fixes, and retain the pre-review and post-review commits. Ilias Hormatallah confirmed the group's approval of the TD3 work. The records distinguish this reported approval from the execution of the computational checks, whose verified findings are documented in each review.

## Hand-in

Record the public repository URL, the **full submitted commit hash**, and the report link at that commit in Moodle; preserve the earlier TD entries. The published deadline is **13 December 2026, 23:59 Paris time**. A local correction is not a Moodle submission. See the [official hand-in instructions](https://storage.googleapis.com/docs.g.quanticfactory.io/ESILV/next-generation-ai/latest/students/submission-en.html).

## Team Members

* Maximilien Studer
* Benoit Payet
* Ilias Hormatallah
* Vivien Gruel
* Malo Gervaise
* Esteban Gaubert
* Damien Catau
