"""Build the matched comparison, token accounting and structured alert examples offline."""

import hashlib, json
from pathlib import Path
import pandas as pd
from project_b.quality import names, prepare, inject
from project_b.alerts import explain
from project_a.compiled import bind, load
from project_a.cases import cases, expected
from project_a.tax import policy
from project_a.engines import rules
from project_b import batch_review as retest

E = Path("evidence")
O = Path("analysis")


def cached(prompt, trial=0):
    key = hashlib.sha256(f"gemini-3.1-flash-lite|{trial}|{prompt}".encode()).hexdigest()
    r = json.loads((E / (key + ".json")).read_text())
    t = r["tokens"]
    return t["promptTokenCount"], t["totalTokenCount"] - t["promptTokenCount"]


def compare():
    from project_a.migration import promote

    promote()
    from project_b.monthly_sample import profile_months

    profile_months()
    m = pd.read_csv(O / "matched.csv")
    gem = pd.read_csv(O / "followup_b.csv")
    m = m[m.method != "Gemini original"]
    m = pd.concat([m, gem.assign(method="Gemini revised")[m.columns]])
    p = m.pivot(index=["problem", "method"], columns="batch", values="rate").rename(
        columns={"dirty": "recall", "control": "control_alarm"}
    )
    p.to_csv(O / "equal_batches.csv")
    print("Matched 20-row macro means", p.groupby(level="method").mean())
    t, b = prepare()
    examples = []
    cost = []
    for i, name in enumerate(names):
        fields, task = retest.tasks[i]
        dirty, y = inject(b.head(20), i, 0.15)
        samples = [a for a in explain(dirty, t) if a["problem"] == name]
        assert samples and all(
            k in samples[0] for k in ["reason", "action", "severity"]
        )
        examples.append(samples[0])
        total_in = total_out = 0
        for batch in (b.head(20), dirty):
            u, v = cached(retest.make_prompt(fields, task, batch))
            total_in += u
            total_out += v
        cost.append([name, 40, total_in, total_out, total_in / 40, total_out / 40])
    (O / "alert_examples.json").write_text(json.dumps(examples, indent=2))
    for year in (2024, 2025):
        engine = load(year)
        batch = []
        for y, x in cases():
            if y != year:
                continue
            goals = [expected(x, y, z) for z in (False, True)]
            x.pop("allowed", None)
            assert [engine(x)[k]["288B"] for k in ["old", "new"]] == goals
            batch.append(x)
        try:
            bind(year, policy(4049 - year))
        except ValueError:
            pass
        else:
            raise AssertionError("Stale policy accepted")
        total_in = total_out = 0
        for j in range(0, len(batch), 20):
            prompt = (
                rules(year)
                + " Compute independently. Missing deductions zero. Return JSON array of objects with integer old and new totals and trace string in input order. "
                + json.dumps(batch[j : j + 20])
            )
            u, v = cached(prompt)
            total_in += u
            total_out += v
        cost.append(
            [str(year), 402, total_in, total_out, total_in / 402, total_out / 402]
        )
    f = pd.DataFrame(
        cost,
        columns=[
            "experiment",
            "units",
            "prompt",
            "non_prompt",
            "prompt_per_unit",
            "non_prompt_per_unit",
        ],
    )
    print("B token sums", f.iloc[:12][["prompt", "non_prompt"]].sum())
    print("A token sums", f.iloc[-2:][["prompt", "non_prompt"]].sum())
    f.to_csv(O / "token_split.csv", index=False)


if __name__ == "__main__":
    compare()
