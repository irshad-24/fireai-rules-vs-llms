"""Rebuild each expanded prompt, score raw responses and match local controls."""

from pathlib import Path
import json, hashlib
import pandas as pd
from project_b.robust import batches
from project_b.batch_review import make_prompt, tasks, normalize

root = Path("evidence/expanded")


def digest(data):
    return hashlib.sha256(data).hexdigest()


def check(ok, what):
    if not ok:
        raise ValueError(what)


def main():
    cfg = json.loads((root / "run.json").read_bytes())
    check(
        cfg["source"] == digest((root / "baseline.json").read_bytes()),
        "Baseline mismatch",
    )
    model = cfg["model"]
    scores = []
    costs = []
    for seed, i, name, rate, d, mask in batches(3):
        text = make_prompt(*tasks[i], d)
        trial = seed * 100 + int(rate * 100)
        key = digest(f"{model}|{trial}|{text}".encode())
        r = json.loads((root / (key + ".request.json")).read_bytes())
        raw = r["raw"]
        check(r["prompt"] == text and r["trial"] == trial and r["model"] == model, key)
        check(
            digest(json.dumps(raw, sort_keys=True).encode()) == r["response_hash"], key
        )
        answer = json.loads(raw["candidates"][0]["content"]["parts"][-1]["text"])
        check(answer == r["answer"] and raw["usageMetadata"] == r["tokens"], key)
        idx, reason = normalize(answer, len(d))
        scores.append(
            [seed, name, rate, int(mask.sum()), d.index.isin(idx)[mask].mean(), reason]
        )
        t = r["tokens"]
        costs.append(
            [
                name,
                r["seconds"],
                t["promptTokenCount"],
                t["totalTokenCount"],
                r["response_hash"],
            ]
        )
    scored = pd.DataFrame(
        scores, columns=["seed", "check", "rate", "rows", "score", "reason"]
    )
    pd.testing.assert_frame_equal(
        scored, pd.read_csv(root / "quality.csv"), check_dtype=False
    )
    usage = pd.DataFrame(
        costs, columns=["problem", "seconds", "prompt", "tokens", "hash"]
    )
    check(
        len(usage)
        == json.loads((root / "complete.json").read_bytes())["requests"]
        == 102,
        "Count",
    )
    for col in ["seconds", "tokens", "hash"]:
        pd.testing.assert_series_equal(
            usage[col].sort_values(ignore_index=True),
            pd.read_csv(root / "requests.csv")[col].sort_values(ignore_index=True),
        )
    local = pd.read_csv("analysis/robust.csv").query("seed <= 103")
    all_rows = pd.concat([local, scored.assign(method="Gemini")], ignore_index=True)
    check(
        all_rows.groupby(["seed", "check", "rate", "rows"])
        .method.nunique()
        .eq(3)
        .all(),
        "Pairing",
    )
    summary = (
        all_rows.groupby(["check", "method", all_rows.rate.eq(0)])
        .score.mean()
        .unstack()
    )
    summary.columns = ["recall", "control_alarm"]
    summary = summary.reset_index().rename(columns={"check": "problem"})
    summary.to_csv("analysis/expanded.csv", index=False)
    usage["non_prompt"] = usage.tokens - usage.prompt
    usage["units"] = 20
    usage.to_csv("analysis/expanded_usage.csv", index=False)
    print(summary.groupby("method")[["recall", "control_alarm"]].mean())
    print(
        usage[["prompt", "non_prompt", "tokens", "seconds"]].sum(),
        usage.seconds.quantile([0.5, 0.95]),
    )


if __name__ == "__main__":
    main()
