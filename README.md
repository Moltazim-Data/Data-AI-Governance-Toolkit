# Data & AI Governance Toolkit

[![tests](https://github.com/Moltazim-Data/Data-AI-Governance-Toolkit/actions/workflows/tests.yml/badge.svg)](https://github.com/Moltazim-Data/Data-AI-Governance-Toolkit/actions/workflows/tests.yml) ![License: MIT](https://img.shields.io/badge/license-MIT-blue.svg)

> Practice project: an automated governance check for the data and AI systems of a fictional Vienna online shop (*Donaumarkt*, same company as my [dbt data warehouse](https://github.com/Moltazim-Data/dbt-ecommerce-data-warehouse)). It builds a **data catalog**, finds **personal data** (also inside free text), **classifies** every dataset, validates **data contracts**, scores **data quality** and checks every **AI system** against **GDPR** and the **EU AI Act** – with model cards and a GDPR record of processing generated automatically.

Companion to my [AI Governance Starter Kit](https://github.com/Moltazim-Data/ai-governance-starter-kit) (policy, training, use-case register) – this one is the **technical, data side** of governance.

![Report](reports/report_screenshot.png)

## Results
| Check | Result |
|---|---|
| Datasets / columns scanned | 5 / 34 |
| Personal-data columns found | **10** – incl. e-mails and phone numbers hidden in support-ticket free text |
| Classification | 1 Restricted (HR), 2 Confidential, 2 Internal |
| Data contracts | **3/3 failed** – 124 duplicated order rows, `PAID`/`Paid` status, country names, negative salaries, missing IBANs |
| Data quality score | customers 94.3 · orders 94.6 · HR 99.2 |
| AI systems | 4 → **1 blocked** (employee absence scoring: high-risk under AI Act Annex III, health data, no human oversight, no DPIA), 3 to fix before go-live |

## How it works
| Step | File | What it does |
|---|---|---|
| 1. Catalog | `src/scanner.py` | profiles every column (nulls, distinct values) and detects PII by **column name and content** (e-mail, phone, IBAN, name, birth date, salary, health) → Public / Internal / Confidential / Restricted |
| 2. Business metadata | `governance/datasets.yml` | owner, steward, source system, purpose, legal basis, retention |
| 3. Data contracts | `governance/contracts/*.yml`, `src/contracts.py` | required, unique, allowed values, regex pattern, min, type, foreign key |
| 4. Data quality | `src/quality.py` | completeness, validity, uniqueness → score per dataset |
| 5. AI register checks | `governance/ai_systems.yml`, `src/ai_checks.py` | AI Act risk class, purpose limitation, Art. 9 data, DPIA, human oversight, transparency, data quality of inputs, missing stewards → verdict per system |
| 6. Outputs | `src/run_governance.py` | HTML report, CSVs, **model cards** (`reports/model_cards/`), **GDPR Art. 30 record of processing** (`reports/ropa.csv`), access rule per class |

## Quick start
```bash
pip install -r requirements.txt
python src/run_governance.py      # writes everything to reports/
pytest -q                         # 8 tests
```
Open `reports/governance_report.html` in a browser.

## Design decisions
- **Governance as code**: rules, contracts and the AI register are YAML files in Git → every change is reviewed and versioned.
- **Content-based PII detection**: column names alone miss personal data in free text (support tickets) – the scanner samples the values.
- **AI checks use the catalog**: an AI system inherits the classification of its input data, so sensitive data in a model is found automatically.
- **Verdicts, not just lists**: each AI system gets *OK / Fix before go-live / STOP*, so management can act.

⚠️ Fictional data and simplified rules – a practice project, not legal advice.

**Tech:** Python · pandas · PyYAML · pytest · HTML report

## License
MIT – see [LICENSE](LICENSE). Sample data only.

---

### 🇩🇪 Kurzfassung
Übungsprojekt Data & AI Governance: Ein automatischer Governance-Check für Daten und KI-Systeme eines fiktiven Wiener Onlineshops – Datenkatalog, Erkennung personenbezogener Daten (auch im Freitext), Klassifizierung, Data Contracts, Datenqualitäts-Score sowie Prüfung jedes KI-Systems nach DSGVO und EU AI Act (Risikoklasse, DSFA, Art.-9-Daten, menschliche Aufsicht). Erzeugt Model Cards, ein Verarbeitungsverzeichnis (Art. 30 DSGVO) und einen HTML-Bericht. Fiktive Daten, keine Rechtsberatung.

**Author:** Abdelhamid Moltazim · Vienna
