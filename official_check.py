"""Blind entry of calculator observations. No predictions displayed before entry."""

import csv, json, datetime, webbrowser
from pathlib import Path
from project_a.tax import solve

p = Path("evidence/official.csv")
url = "https://incometaxindia.gov.in/income-tax-calculator"


def amount(prompt):
    while True:
        n = input(prompt).strip().replace(",", "").replace("₹", "")
        if n.lower() == "q":
            raise SystemExit
        if n.isdigit():
            return int(n)
        print("Enter the whole rupee total or q.")


def main():
    rows = list(csv.DictReader(p.open(encoding="utf-8-sig")))
    print("AY 2025-26 | resident individual | age 35 | salary only | no other claims")
    print(
        "Use the official calculator. Enter final tax including cess. Enter q to resume later."
    )
    print(url)
    webbrowser.open(url)
    for i, r in enumerate(rows, 1):
        if all(r[k].strip() for k in ["official_old", "official_new", "source_note"]):
            continue
        x = json.loads(r["input"])
        print(f"Case {i}/{len(rows)} | gross annual salary INR {x['salary']:,}")
        old = amount("Official old regime: ")
        new = amount("Official new regime: ")
        if input("Save these observations? [y/N] ").lower() != "y":
            break
        r.update(
            official_old=str(old),
            official_new=str(new),
            source_note=f"{datetime.date.today()} {url} AY 2025-26",
        )
        tmp = p.with_suffix(".tmp")
        with tmp.open("w", newline="", encoding="utf8") as f:
            w = csv.DictWriter(f, fieldnames=list(rows[0]))
            w.writeheader()
            w.writerows(rows)
        tmp.replace(p)
        a = solve(x, 2024)
        print(
            "Match"
            if (old, new) == (a["old"]["288B"], a["new"]["288B"])
            else "Mismatch saved. Investigate before release."
        )


if __name__ == "__main__":
    main()
