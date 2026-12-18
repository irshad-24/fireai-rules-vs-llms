import sys, json, time, platform
from pathlib import Path
import pandas as pd
from project_a.tax import solve, parse, policy
from project_a.cases import cases, expected
from project_b.quality import bench, combined

E = Path("evidence")


def taxbench():
    compiled = json.loads(Path("project_a/compiled.json").read_text())
    rows = []
    for y, x in cases():
        goal = [expected(x, y, b) for b in (False, True)]
        x.pop("allowed", None)
        start = time.perf_counter()
        answers = [solve(x, y) for _ in range(10)]
        us = (time.perf_counter() - start) * 1e5
        start = time.perf_counter()
        replay = [solve(x, y, compiled[str(y)]) for _ in range(10)]
        compiled_us = (time.perf_counter() - start) * 1e5
        assert replay == answers
        actual = [answers[0][k]["288B"] for k in ("old", "new")]
        stale = solve(x, 2024)["new"]["288B"]
        rows.append(
            [
                y,
                json.dumps(x),
                *goal,
                *actual,
                goal == actual,
                all(a == answers[0] for a in answers),
                us,
                compiled_us,
                stale != goal[1],
            ]
        )
    f = pd.DataFrame(
        rows,
        columns="year input expected_old expected_new old new exact stable us compiled_us stale_error".split(),
    )
    f.to_csv(E / "cases.csv", index=False)
    if not (E / "official.csv").exists():
        checks = f[(f.year == 2024) & (f.index % 10 == 4)].head(30).copy()
        checks["official_old"] = checks["official_new"] = checks["source_note"] = ""
        checks[
            ["input", "old", "new", "official_old", "official_new", "source_note"]
        ].to_csv(E / "official.csv", index=False)
    checks = pd.read_csv(E / "official.csv").dropna()
    print(
        "Verified entries",
        len(checks),
        "matches",
        (
            (checks.old == checks.official_old) & (checks.new == checks.official_new)
        ).sum(),
    )
    prompts = []
    for k in range(5):
        for s in [
            "I earn {} lakh, age 35, resident, no deductions",
            "Meri salary {} LPA, age 26 resident no deductions",
            "Salary ₹{}00000 age 41 resident no deductions",
            "I am 40 resident pay {} lakhs no deductions",
            "Resident aged 31 income {} lac no deductions",
            "Salary {} lakh or salary 22 lakh?",
            "Age 25 salary {} lakh resident rent 12000",
            "I earn {} lakh",
            "Meri age 28 hai aur rent {}k",
            "Resident age 45 salary {} lakh health insurance",
        ]:
            q = s.format(8 + k)
            prompts.append([q, json.dumps(parse(q))])
    pd.DataFrame(prompts, columns=["text", "output"]).to_csv(
        E / "language.csv", index=False
    )
    assert f.exact.all() and f.stable.all()
    assert sum("ask" in a for _, a in prompts) == 25
    return f


def main():
    f = taxbench()
    results = bench()
    combo = combined()
    m = pd.read_csv(E / "monthly.csv").sum()
    print(combo)
    print(f.groupby("year")[["exact", "stable", "stale_error"]].sum())
    print("monthly totals", m)
    print("Median us", f.us.median(), f.compiled_us.median())
    print("Reference run", platform.platform())
    if "--live" in sys.argv:
        import live

        live.run()
    if (E / "live_a.csv").exists():
        a = pd.read_csv(E / "live_a.csv")
        f["index"] = f.groupby("year").cumcount()
        j = a.merge(
            f[["year", "index", "expected_old", "expected_new"]], on=["year", "index"]
        )
        j["correct"] = (j.old == j.expected_old) & (j.new == j.expected_new)
        print(j[j.trial == 0].groupby("year")[["correct", "seconds", "tokens"]].mean())
        print(
            "Distinct answers over trials",
            j[j["index"] < 20]
            .groupby(["year", "index"])[["old", "new"]]
            .nunique()
            .max(),
        )
    if (E / "live_b.csv").exists():
        print(pd.read_csv(E / "live_b.csv").to_string(index=False))


if __name__ == "__main__":
    main()
