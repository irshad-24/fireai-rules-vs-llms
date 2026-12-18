"""Paired sampled comparisons. Confidence intervals describe batch variability."""

import numpy as np
import pandas as pd
from scipy.stats import t
from .quality import prepare, inject, detect, names


def batches(n):
    _, test = prepare(False)
    for seed in range(101, 101 + n):
        base = test.sample(n=20, random_state=seed).reset_index(drop=True)
        for i, name in enumerate(names):
            yield seed, i, name, 0, base, np.ones(len(base), dtype=bool)
            for rate in ([1.0] if i < 2 else [0.1, 0.25]):
                dirty, mask = inject(base, i, rate)
                yield seed, i, name, rate, dirty, mask


def local():
    train, _ = prepare(False)
    rows = []
    for seed, i, name, rate, d, mask in batches(10):
        for stat in (False, True):
            pred = np.asarray(detect(d, train, i, stat), dtype=bool)
            rows.append(
                [
                    seed,
                    name,
                    rate,
                    "stats" if stat else "rules",
                    mask.sum(),
                    pred[mask].mean(),
                ]
            )
    frame = pd.DataFrame(
        rows, columns=["seed", "check", "rate", "method", "rows", "score"]
    )
    frame.to_csv("analysis/robust.csv", index=False)
    a = frame.groupby(["check", "method", "rate"]).score.agg(["mean", "sem", "count"])
    delta = t.ppf(0.975, a["count"] - 1) * a["sem"]
    a["low"] = (a["mean"] - delta).clip(0, 1)
    a["high"] = (a["mean"] + delta).clip(0, 1)
    a.to_csv("analysis/intervals.csv")
    print(frame.groupby(["method", frame.rate.eq(0).rename("control")]).score.mean())


if __name__ == "__main__":
    local()
