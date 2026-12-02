"""Data catalog scanner: profiles every dataset and detects personal data (PII) by column name AND by content,
then classifies each column and dataset: Public < Internal < Confidential < Restricted."""
import pathlib
import re

import pandas as pd
import yaml

ROOT = pathlib.Path(__file__).resolve().parents[1]
LEVELS = ["Public", "Internal", "Confidential", "Restricted"]

# GDPR-relevant patterns. 'special' = Art. 9 data or financial data -> Restricted
NAME_HINTS = {
    "email": (r"e-?mail", "Confidential"), "phone": (r"phone|telefon|mobile", "Confidential"),
    "name": (r"(^|_)(first|last|full)?_?name$", "Confidential"), "address": (r"address|street|city|zip|plz", "Internal"),
    "birth_date": (r"birth|geburt|dob", "Confidential"), "iban": (r"iban|bank|account_no", "Restricted"),
    "salary": (r"salary|gehalt|wage", "Restricted"), "health": (r"sick|health|diagnos|krank", "Restricted"),
}
VALUE_PATTERNS = {
    "email": (re.compile(r"[\w.+-]+@[\w-]+\.[\w.]+"), "Confidential"),
    "phone": (re.compile(r"(\+43|\b0)\s?\d{3}\s?\d{6,8}"), "Confidential"),
    "iban": (re.compile(r"\bAT\d{2}(\s?\d{4}){4}\b"), "Restricted"),
}
NOT_PERSONAL = {"product_name"}


def detect_pii(col: str, s: pd.Series):
    """Return (list of PII types, classification). Free-text columns are checked value by value."""
    found, level = set(), "Internal"
    for pii, (pat, lvl) in NAME_HINTS.items():
        if col not in NOT_PERSONAL and re.search(pat, col, re.I):
            found.add(pii)
            level = max(level, lvl, key=LEVELS.index)
    sample = s.dropna().astype(str).head(500)
    for pii, (rx, lvl) in VALUE_PATTERNS.items():
        hits = sample.map(lambda v: bool(rx.search(v))).mean() if len(sample) else 0
        if hits >= 0.02:                     # at least 2 % of values contain it (catches PII hidden in free text)
            found.add(pii if hits >= 0.5 else f"{pii} (in free text)")
            level = max(level, lvl, key=LEVELS.index)
    return sorted(found), level


def scan(data_dir=ROOT / "data"):
    meta = yaml.safe_load((ROOT / "governance" / "datasets.yml").read_text(encoding="utf-8"))
    rows, datasets = [], []
    for f in sorted(pathlib.Path(data_dir).glob("*.csv")):
        name = f.stem
        df = pd.read_csv(f, dtype=str, keep_default_na=False).replace("", pd.NA)
        levels = []
        for col in df.columns:
            s = df[col]
            pii, level = detect_pii(col, s)
            if name == "products":
                level = "Public" if col in ("sku", "product_name", "category", "list_price") else "Internal"
            levels.append(level)
            rows.append({"dataset": name, "column": col, "null_pct": round(s.isna().mean() * 100, 1),
                         "distinct": int(s.nunique()), "example_type": "number" if pd.to_numeric(s.dropna(), errors="coerce").notna().all() else "text",
                         "pii": ", ".join(pii), "classification": level})
        m = meta.get(name, {})
        datasets.append({"dataset": name, "rows": len(df), "columns": len(df.columns),
                         "classification": max(levels, key=LEVELS.index),
                         "pii_columns": sum(1 for r in rows if r["dataset"] == name and r["pii"]),
                         "owner": m.get("owner"), "steward": m.get("steward"), "source_system": m.get("source_system"),
                         "legal_basis": m.get("legal_basis"), "retention_days": m.get("retention_days"),
                         "purpose": ", ".join(m.get("purpose", []))})
    d = pd.DataFrame(datasets)
    d["retention_days"] = d["retention_days"].astype("Int64")
    return d, pd.DataFrame(rows)


if __name__ == "__main__":
    ds, cols = scan()
    print(ds[["dataset", "rows", "classification", "pii_columns", "owner", "steward"]].to_string(index=False))
    print(cols[cols.pii != ""][["dataset", "column", "pii", "classification"]].to_string(index=False))
