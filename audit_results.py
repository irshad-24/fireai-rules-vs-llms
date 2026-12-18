"""Reconstruct the original benchmark from local evidence only."""

from pathlib import Path
import json, hashlib
import pandas as pd
import live
from project_b.quality import prepare, inject, detect, names

E = Path("evidence")
out = Path("analysis")
out.mkdir(exist_ok=True)
a = pd.read_csv(E / "live_a.csv")
f = pd.read_csv(E / "cases.csv")
f["index"] = f.groupby("year").cumcount()
j = a.merge(
    f[["year", "index", "input", "expected_old", "expected_new"]],
    on=["year", "index"],
    validate="many_to_one",
)
assert len(j) == 1164 and not j.duplicated(["year", "index", "trial"]).any()
for k in ["new", "old"]:
    j[k + "ok"] = j[k] == j["expected_" + k]
j["both"] = j.newok & j.oldok
first = j[j.trial == 0]
assert len(first) == 804
print(
    j.groupby(["year", j.trial == 0])[
        ["oldok", "newok", "both", "seconds", "tokens"]
    ].sum()
)
print(first[["oldok", "newok", "both", "seconds", "tokens"]].sum())
print("distinct inputs", first.drop_duplicates(["year", "input"]).shape[0])
print(
    "stable",
    j[j["index"] < 20].groupby(["year", "index"])[["old", "new"]].nunique().max(),
)
print(first.query("index<20")[["expected_old", "expected_new"]].max())
print(first[~first.both].iloc[0].to_dict())
j.to_csv(out / "tax_scored.csv", index=False)
b = pd.read_csv(E / "live_b.csv")
print(
    "B",
    b.tokens.sum(),
    (20 / b.rows_sec).sum(),
    b.groupby("batch").recall_or_control_rate.mean(),
)
print("A requests incl repeats", a.tokens.sum(), a.seconds.sum())


def cached(prompt, trial=0):
    key = hashlib.sha256(f"gemini-3.1-flash-lite|{trial}|{prompt}".encode()).hexdigest()
    return json.loads((ROOT / (key + ".json")).read_text())


train, test = prepare()
rows = []
for i, name in enumerate(names):
    base = test.head(20).copy()
    dirty, y = inject(base, i, 0.15)
    for label, d in [("control", base), ("dirty", dirty)]:
        for stat in [False, True]:
            pred = detect(d, train, i, stat)
            rows.append(
                [
                    name,
                    label,
                    "stat" if stat else "rule",
                    pred[y].mean() if label == "dirty" else pred.mean(),
                ]
            )
        rows.append(
            [
                name,
                label,
                "Gemini original",
                b[(b.problem == name) & (b.batch == label)]
                .iloc[0]
                .recall_or_control_rate,
            ]
        )
pd.DataFrame(rows, columns=["problem", "batch", "method", "rate"]).to_csv(
    out / "matched.csv", index=False
)
import os, tempfile, shutil

ROOT = E.resolve()
live.ask = cached
cwd = Path.cwd()
with tempfile.TemporaryDirectory() as tmp:
    try:
        os.chdir(tmp)
        E.mkdir()
        shutil.copy(ROOT / "sample.csv.gz", E)
        live.run()
        for k in ["live_a.csv", "live_b.csv"]:
            pd.testing.assert_frame_equal(
                pd.read_csv(ROOT / k), pd.read_csv(E / k), check_exact=False
            )
        print("Both CSVs verified by offline replay")
    finally:
        os.chdir(cwd)
