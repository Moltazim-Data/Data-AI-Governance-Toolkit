import pathlib
import sys

import pandas as pd

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "src"))
import run_governance  # noqa: E402
import scanner  # noqa: E402

summary, register, findings, dq = run_governance.run()
datasets, columns = scanner.scan()


def test_pii_found_by_name_and_in_free_text():
    pii = dict(zip(columns.dataset + "." + columns.column, columns.pii))
    assert "email" in pii["customers.email"]
    assert "iban" in pii["hr_employees.iban"]
    assert "in free text" in pii["support_tickets.message"]      # e-mails / phones inside ticket text


def test_classification():
    cls = dict(zip(datasets.dataset, datasets.classification))
    assert cls["hr_employees"] == "Restricted" and cls["customers"] == "Confidential"
    assert cls["orders"] in ("Internal", "Confidential")


def test_detect_pii_unit():
    pii, level = scanner.detect_pii("notes", pd.Series(["call me at 0664 1234567"] * 10))
    assert "phone" in pii and level == "Confidential"


def test_hr_scoring_is_high_risk_and_blocked():
    r = register.set_index("id").loc["AI-03"]
    assert r.ai_act_class == "High risk" and r.verdict.startswith("STOP")
    rules = set(findings[findings.ai_system == "AI-03"].rule)
    assert {"GDPR Art. 9 special categories", "AI Act Art. 14 human oversight"} <= rules


def test_llm_system_is_limited_risk():
    assert register.set_index("id").loc["AI-02"].ai_act_class == "Limited risk"


def test_missing_steward_found():
    assert any("no data steward" in f for f in findings.finding)


def test_contract_finds_planted_issues():
    v = pd.read_csv(run_governance.REP / "contract_violations.csv")
    assert ((v.dataset == "orders") & (v.rule == "unique")).any()          # duplicated order rows
    assert ((v.dataset == "hr_employees") & (v.rule == "min 0")).any()     # negative salary


def test_reports_written():
    for f in ["governance_report.html", "ropa.csv", "ai_register.csv", "model_cards/AI-03.md"]:
        assert (run_governance.REP / f).exists()
