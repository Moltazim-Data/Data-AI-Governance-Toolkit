"""Adds two more datasets of the fictional shop Donaumarkt: HR (sensitive) and support tickets (free text with PII)."""
import pathlib

import numpy as np
import pandas as pd

ROOT = pathlib.Path(__file__).resolve().parents[1]
rng = np.random.default_rng(11)
first = ["Anna", "Lukas", "Sarah", "David", "Laura", "Felix", "Lena", "Jonas", "Ali", "Mia", "Paul", "Eva"]
last = ["Gruber", "Huber", "Wagner", "Bauer", "Müller", "Steiner", "Moser", "Hofer", "Yilmaz", "Novak"]
n = 85
hr = pd.DataFrame({
    "employee_id": [f"E{i:03d}" for i in range(1, n + 1)],
    "first_name": rng.choice(first, n), "last_name": rng.choice(last, n),
    "birth_date": (pd.Timestamp("1965-01-01") + pd.to_timedelta(rng.integers(0, 13000, n), unit="D")).strftime("%Y-%m-%d"),
    "department": rng.choice(["Warehouse", "Customer Service", "Marketing", "IT", "Finance"], n, p=[.4, .2, .15, .15, .1]),
    "gross_salary_eur": rng.integers(2300, 6200, n),
    "iban": [f"AT{rng.integers(10, 99)} 0000 0000 {rng.integers(1000, 9999)} {rng.integers(1000, 9999)}" for _ in range(n)],
    "sick_days_2025": rng.poisson(6, n),
    "hire_date": (pd.Timestamp("2015-01-01") + pd.to_timedelta(rng.integers(0, 4000, n), unit="D")).strftime("%Y-%m-%d"),
})
hr.loc[rng.choice(n, 4, replace=False), "iban"] = ""          # quality issue: missing bank data
hr.loc[rng.choice(n, 2, replace=False), "gross_salary_eur"] = -1   # invalid values

texts = ["Meine Lieferung ist nicht angekommen, Bestellung {o}.", "Die Vase war kaputt. Bitte rufen Sie mich an: {p}",
         "Ich möchte meine Daten löschen lassen. Meine E-Mail: {e}", "Wann kommt die Bestellung {o}?",
         "Rechnung bitte an {e} schicken.", "Der Artikel passt nicht, ich will ihn zurückschicken.",
         "Bitte Rückruf unter {p}, es geht um Bestellung {o}.", "Super Service, danke!"]
m = 600
tickets = []
for i in range(m):
    t = rng.choice(texts)
    tickets.append({"ticket_id": f"T{i + 1:04d}", "customer_id": int(rng.integers(1, 3001)),
                    "created_at": (pd.Timestamp("2025-01-01") + pd.Timedelta(hours=int(rng.integers(0, 15000)))).isoformat(),
                    "channel": rng.choice(["email", "chat", "phone"]),
                    "message": t.format(o=int(rng.integers(50001, 56000)), p=f"0664 {rng.integers(1000000, 9999999)}",
                                        e=f"kunde{rng.integers(1, 3000)}@mail.example"),
                    "category": rng.choice(["delivery", "damage", "gdpr", "invoice", "return", "praise", ""], p=[.25, .15, .05, .15, .2, .1, .1])})
pd.DataFrame(tickets).to_csv(ROOT / "data" / "support_tickets.csv", index=False)
hr.to_csv(ROOT / "data" / "hr_employees.csv", index=False)
print("hr", len(hr), "tickets", m)
