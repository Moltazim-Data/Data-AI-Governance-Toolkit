"""Data quality scorecard per dataset (0–100): completeness, validity (data contract), uniqueness of the key.
Validity = 100 − average violation rate over the columns of the data contract."""
import pathlib

import pandas as pd
import yaml

ROOT = pathlib.Path(__file__).resolve().parents[1]

KEYS = {"customers": "customer_id", "orders": "order_id", "products": "sku", "hr_employees": "employee_id",
        "support_tickets": "ticket_id"}


def scorecard(columns: pd.DataFrame, violations: pd.DataFrame, datasets: pd.DataFrame, contract_status: dict, data_dir):
    out = []
    for d in datasets.itertuples():
        cols = columns[columns.dataset == d.dataset]
        completeness = 100 - cols.null_pct.mean()
        v = violations[violations.dataset == d.dataset]
        validity = None
        if d.dataset in contract_status:   # average share of valid values over the columns in the contract
            n_cols = len(yaml.safe_load((ROOT / "governance" / "contracts" / f"{d.dataset}.yml").read_text())["columns"])
            per_col = v[v.rule != "unique"].groupby("column").violation_pct.sum().clip(upper=100)
            validity = 100 - per_col.sum() / n_cols
        df = pd.read_csv(data_dir / f"{d.dataset}.csv", dtype=str, keep_default_na=False)
        key = KEYS[d.dataset]
        uniqueness = 100 - df[key].duplicated().mean() * 100
        parts = [x for x in (completeness, validity, uniqueness) if x is not None]
        out.append({"dataset": d.dataset, "completeness": round(completeness, 1),
                    "validity": None if validity is None else round(validity, 1), "uniqueness": round(uniqueness, 1),
                    "dq_score": round(sum(parts) / len(parts), 1)})
    return pd.DataFrame(out)
