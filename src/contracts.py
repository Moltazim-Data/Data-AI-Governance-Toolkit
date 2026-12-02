"""Validates datasets against their data contracts (governance/contracts/*.yml).
A contract is the agreement between the data producer and its consumers: columns, types, rules, freshness."""
import pathlib
import re

import pandas as pd
import yaml

ROOT = pathlib.Path(__file__).resolve().parents[1]


def _load(name):
    return pd.read_csv(ROOT / "data" / f"{name}.csv", dtype=str, keep_default_na=False).replace("", pd.NA)


def check_contract(path):
    c = yaml.safe_load(pathlib.Path(path).read_text(encoding="utf-8"))
    df = _load(c["dataset"])
    out = []

    def add(col, rule, bad, example=None):
        if bad:
            out.append({"dataset": c["dataset"], "column": col, "rule": rule, "violations": int(bad),
                        "violation_pct": round(bad / len(df) * 100, 2), "example": None if example is None else str(example)})

    for col, r in c["columns"].items():
        if col not in df.columns:
            add(col, "column missing", len(df)); continue
        s = df[col]
        if r.get("required"):
            add(col, "required", s.isna().sum())
        v = s.dropna()
        if r.get("unique"):
            d = v[v.duplicated(keep=False)]
            add(col, "unique", v.duplicated().sum(), d.iloc[0] if len(d) else None)
        if "allowed" in r:
            bad = v[~v.isin([str(a) for a in r["allowed"]])]
            add(col, f"allowed {r['allowed']}", len(bad), bad.iloc[0] if len(bad) else None)
        if "pattern" in r:
            bad = v[~v.map(lambda x: bool(re.fullmatch(r["pattern"], x)))]
            add(col, "pattern", len(bad), bad.iloc[0] if len(bad) else None)
        if r.get("type") in ("integer", "decimal") or "min" in r:
            num = pd.to_numeric(v.str.replace(",", ".", regex=False), errors="coerce")
            add(col, f"type {r.get('type')}", num.isna().sum(), v[num.isna()].iloc[0] if num.isna().any() else None)
            if "min" in r:
                bad = num[num < r["min"]]
                add(col, f"min {r['min']}", len(bad), bad.iloc[0] if len(bad) else None)
        if r.get("type") in ("date", "datetime"):
            fmt = "%Y-%m-%d" if r["type"] == "date" else None
            bad = pd.to_datetime(v, format=fmt, errors="coerce").isna().sum()
            add(col, f"type {r['type']}", bad)
        if "references" in r:
            ds, key = r["references"].split(".")
            parent = set(_load(ds)[key].dropna())
            bad = v[~v.isin(parent)]
            add(col, f"references {r['references']}", len(bad), bad.iloc[0] if len(bad) else None)
    return c["dataset"], out


def check_all():
    results, status = [], {}
    for p in sorted((ROOT / "governance" / "contracts").glob("*.yml")):
        name, v = check_contract(p)
        results += v
        status[name] = "passed" if not v else "failed"
    return status, pd.DataFrame(results, columns=["dataset", "column", "rule", "violations", "violation_pct", "example"])


if __name__ == "__main__":
    st, v = check_all()
    print(st); print(v.to_string(index=False))
