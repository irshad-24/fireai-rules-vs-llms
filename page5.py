"""Timed policy-switch drill using frozen model responses, no network."""

import json
from time import perf_counter
from pathlib import Path
import pandas as pd
from project_a.tax import policy, solve
from project_a.cases import cases, expected
from project_b.quality import prepare, detect, shifted
from live import rules


def drill():
    cohort = []
    for year, x in cases():
        if year == 2025:
            target = expected(x, year, True)
            x.pop("allowed", None)
            cohort.append((x, target))
    a = pd.read_csv("evidence/live_a.csv").query("trial == 0")
    archive = pd.read_csv("evidence/cases.csv")
    assert (
        archive.query("year==2024").input.tolist()
        == archive.query("year==2025").input.tolist()
    )
    print("Migration replay | 402 matched inputs | wrong new totals | wall ms")
    for mode in ["rules", "compiled", "direct"]:
        for year in [2024, 2025]:
            start = perf_counter()
            if mode == "direct":
                prompt = rules(year)
                assert str(year) in prompt
                values = a[a.year == year].sort_values("index").new.tolist()
            else:
                config = None
                if mode == "compiled":
                    config = json.loads(
                        Path(f"evidence/compiler_{year}_1.json").read_text()
                    )["result"]["answer"]
                    if config != policy(year):
                        raise ValueError("Rejected policy")
                values = [solve(x, year, config)["new"]["288B"] for x, _ in cohort]
            assert len(values) == len(cohort)
            wrong = sum(v != target for v, (_, target) in zip(values, cohort))
            print(mode, year, wrong, round(1000 * (perf_counter() - start), 3))
    for y in (2024, 2025):
        frame = a[a.year == y].copy()
        calls = frame.groupby(frame["index"] // 20).seconds.sum()
        print(
            "Direct",
            y,
            "recorded request seconds total / p50 / p95",
            calls.sum(),
            calls.median(),
            calls.quantile(0.95),
        )
    print("Recorded local us", archive[["us", "compiled_us"]].quantile([0.5, 0.95]))
    b = pd.read_csv("analysis/followup_b.csv")
    print("B revised request seconds", b.seconds.quantile([0.5, 0.95]))
    print("B projected tokens per million row checks", b.tokens.sum() * 1e6 / 480)
    print("A projected tokens per 1000 initial cases", a.tokens.sum() * 1000 / len(a))
    for col in ["old", "new"]:
        print(
            col,
            "exact on first pass",
            sum(a[col].to_numpy() == archive["expected_" + col].to_numpy()),
        )


def stress():
    train, base = prepare()
    dirty = base.copy()
    ids = range(1, 1000, 20)
    for j in ids:
        dirty.loc[j] = dirty.loc[j - 1]
        dirty.loc[j, "created_date"] = (
            pd.Timestamp(dirty.at[j, "created_date"]) + pd.Timedelta(seconds=7)
        ).isoformat(timespec="milliseconds")
    for name, check in [
        ("baseline", lambda d: detect(d, train, 5)),
        ("ID with changed fields", shifted),
    ]:
        print(
            name,
            "shifted hits / 50",
            int(check(dirty).iloc[list(ids)].sum()),
            "control alerts / 1000",
            int(check(base).sum()),
        )
    assert shifted(dirty).sum() == 50 and not shifted(base).any()


if __name__ == "__main__":
    drill()
    stress()
