"""Recompare recorded manual observations with current engine outputs offline."""

import csv
import json
from pathlib import Path
from project_a.tax import solve


def verify(path=Path("evidence/official.csv")):
    with path.open(encoding="utf-8-sig", newline="") as src:
        rows = list(csv.DictReader(src))
    salaries = set()
    for i, row in enumerate(rows, 1):
        x = json.loads(row["input"])
        salary = x["salary"]
        if (
            x != {"salary": salary, "age": 35}
            or salary in salaries
            or "AY 2025-26" not in row["source_note"]
        ):
            raise ValueError(f"Check profile or source for case {i}")
        salaries.add(salary)
        result = solve(x, 2024)
        for key, cap in [("old", 50000), ("new", 75000)]:
            actual = result[key]["288B"]
            if result[key]["288A"] != max(0, salary - cap):
                raise ValueError(f"Taxable income mismatch in {i} {key}")
            if actual != int(row["official_" + key]) or actual != int(row[key]):
                raise ValueError(f"Liability mismatch in case {i} {key}")
    if len(rows) != 30:
        raise ValueError("Expected 30 distinct salary profiles")
    return len(rows)


if __name__ == "__main__":
    count = verify()
    print(
        f"Recorded official checks: {count} distinct salaries, {2*count} liabilities matched"
    )
