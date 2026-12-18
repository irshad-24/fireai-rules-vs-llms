"""Repeat direct inference for nontrivial profiles."""

import json
import pandas as pd
from .cases import cases, expected
from .engines import rules


def evaluate(ask, out):
    rows = []
    for year in (2024, 2025):
        fixtures = [x for y, x in cases() if y == year][380:400]
        batch = [{k: v for k, v in x.items() if k != "allowed"} for x in fixtures]
        prompt = (
            rules(year)
            + " Compute independently. Missing deductions zero. Return JSON array of objects with integer old and new totals and trace string in input order. "
            + json.dumps(batch)
        )
        for trial in range(10):
            r = ask(prompt, trial)
            answers = r["answer"]
            for i, x in enumerate(fixtures):
                a = (
                    answers[i]
                    if isinstance(answers, list)
                    and len(answers) == 20
                    and isinstance(answers[i], dict)
                    else {}
                )
                old, new = a.get("old"), a.get("new")
                rows.append(
                    [
                        year,
                        trial,
                        i + 380,
                        old,
                        new,
                        old == expected(x, year, False)
                        and new == expected(x, year, True),
                        r["seconds"] / 20,
                        r["tokens"]["totalTokenCount"] / 20,
                    ]
                )
            df = pd.DataFrame(
                rows,
                columns=[
                    "year",
                    "trial",
                    "index",
                    "old",
                    "new",
                    "exact",
                    "seconds",
                    "tokens",
                ],
            )
            df.to_csv(out / "followup_a.csv", index=False)
    g = df.groupby(["year", "index"])[["old", "new"]]
    print(
        "Stable nonmissing pairs out of 40:",
        ((g.count() == 10) & (g.nunique() == 1)).all(axis=1).sum(),
    )
