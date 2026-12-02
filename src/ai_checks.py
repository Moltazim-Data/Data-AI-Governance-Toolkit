"""Checks every AI system in the register against the data catalog and the rules of GDPR and the EU AI Act.
Outputs findings with severity, an AI Act risk class per system and a model card per system."""
import pathlib

import pandas as pd
import yaml

ROOT = pathlib.Path(__file__).resolve().parents[1]
HIGH_RISK_PURPOSES = {"HR administration": "Annex III no. 4 – employment / worker management"}
SEV = {"high": 3, "medium": 2, "low": 1}


def ai_act_class(s):
    if s["purpose"] in HIGH_RISK_PURPOSES and "decision" in s["decision_type"]:
        return "High risk", HIGH_RISK_PURPOSES[s["purpose"]]
    if "LLM" in s["model_type"] or s["purpose"] == "customer service":
        return "Limited risk", "Art. 50 – transparency towards people who interact with the system"
    return "Minimal risk", "no specific AI Act obligations (AI literacy, Art. 4, still applies)"


def check_systems(datasets: pd.DataFrame, columns: pd.DataFrame, contract_status: dict):
    systems = yaml.safe_load((ROOT / "governance" / "ai_systems.yml").read_text(encoding="utf-8"))
    meta = yaml.safe_load((ROOT / "governance" / "datasets.yml").read_text(encoding="utf-8"))
    ds = datasets.set_index("dataset")
    findings, register = [], []

    def f(sys_id, sev, rule, text):
        findings.append({"ai_system": sys_id, "severity": sev, "rule": rule, "finding": text})

    for s in systems:
        risk, why = ai_act_class(s)
        used = columns[columns.dataset.isin(s["datasets"])]
        pii = used[used.pii != ""]
        art9 = used[used.pii.str.contains("health")]
        personal = len(pii) > 0
        profiling = s["purpose"] in ("marketing", "HR administration") and personal
        for d in s["datasets"]:
            purposes = meta[d].get("purpose", [])
            if personal and d in pii.dataset.values and not any(s["purpose"] in p for p in purposes):
                f(s["id"], "medium", "GDPR Art. 5(1)(b) purpose limitation",
                  f"dataset '{d}' was collected for {purposes}, not for '{s['purpose']}' – check compatibility or consent")
            if not meta[d].get("steward"):
                f(s["id"], "medium", "Data ownership", f"dataset '{d}' has no data steward")
            if contract_status.get(d) == "failed":
                f(s["id"], "medium", "Data quality", f"dataset '{d}' fails its data contract – model input may be wrong")
        if (len(art9) or risk == "High risk") and not s.get("dpia_done"):
            f(s["id"], "high", "GDPR Art. 35 DPIA", "sensitive data / high-risk AI without a data protection impact assessment")
        elif profiling and not s.get("dpia_done"):
            f(s["id"], "medium", "GDPR Art. 35 DPIA check", "profiling of customers – check with the DPO whether a DPIA is required (DSB DPIA list)")
        if len(art9):
            f(s["id"], "high", "GDPR Art. 9 special categories",
              f"uses health data ({', '.join(art9.column)}) – needs an Art. 9(2) exception and strict access")
        if risk == "High risk" and not s.get("human_oversight"):
            f(s["id"], "high", "AI Act Art. 14 human oversight", "high-risk system without human oversight")
        if risk == "Limited risk" and not s.get("transparency_notice"):
            f(s["id"], "medium", "AI Act Art. 50 transparency", "people are not told that they interact with AI")
        if s["purpose"] == "marketing" and personal:
            f(s["id"], "low", "Consent", "use only customers with marketing opt-in for campaigns based on the model")
        mine = [x for x in findings if x["ai_system"] == s["id"]]
        worst = max((SEV[x["severity"]] for x in mine), default=0)
        register.append({"id": s["id"], "name": s["name"], "status": s["status"], "ai_act_class": risk, "ai_act_reason": why,
                         "datasets": ", ".join(s["datasets"]), "personal_data": personal,
                         "highest_data_class": max(ds.loc[s["datasets"], "classification"],
                                                   key=["Public", "Internal", "Confidential", "Restricted"].index),
                         "findings": len(mine),
                         "verdict": {0: "OK", 1: "OK with notes", 2: "Fix before go-live", 3: "STOP – do not deploy"}[worst]})
        write_model_card(s, risk, why, used, mine)
    return pd.DataFrame(register), pd.DataFrame(findings)


def write_model_card(s, risk, why, used, findings):
    out = ROOT / "reports" / "model_cards"
    out.mkdir(parents=True, exist_ok=True)
    pii = used[used.pii != ""]
    lines = [f"# Model card – {s['id']} {s['name']}", "",
             "| Field | Value |", "|---|---|",
             f"| Purpose | {s['purpose']} |", f"| Model | {s['model_type']} |", f"| Status | {s['status']} |",
             f"| Owner | {s['owner']} |", f"| Decision type | {s['decision_type']} |",
             f"| Human oversight | {'yes' if s.get('human_oversight') else '**no**'} |",
             f"| DPIA done | {'yes' if s.get('dpia_done') else '**no**'} |",
             f"| EU AI Act | **{risk}** – {why} |", "",
             "## Training / input data", "", "| Dataset | Column | Personal data | Class |", "|---|---|---|---|"]
    lines += [f"| {r.dataset} | {r.column} | {r.pii} | {r.classification} |" for r in pii.itertuples()] or ["| – | – | none | – |"]
    lines += ["", "## Open findings", ""]
    lines += [f"- **{x['severity'].upper()}** · {x['rule']}: {x['finding']}" for x in findings] or ["- none"]
    lines += ["", "## Monitoring (to fill in before go-live)", "", "- performance metric and threshold:",
              "- drift check (input data, monthly):", "- fairness check (e.g. by country / age group):", "- review date:"]
    (out / f"{s['id']}.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
