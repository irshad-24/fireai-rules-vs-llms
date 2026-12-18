"""Recompute differences and report historical stopwatch values without re-timing them."""

from pathlib import Path
import json
import pandas as pd
from guided_migration import score, cohort


def replay():
    data = cohort(2025)
    direct = pd.read_csv("evidence/live_a.csv").query("trial==0")
    methods = ["hand", "direct", "compiled"]
    expected = {
        (m, y): score(data, direct, m, y) for m in methods for y in (2024, 2025)
    }
    counts = [0, 0]
    for path in sorted(Path("evidence/rehearsals").glob("*.json")):
        record = json.loads(path.read_bytes())
        done = "completed" in record
        counts[int(done)] += 1
        print(path.stem, "complete" if done else "partial")
        if done and [t["method"] for t in record["trials"]] != methods:
            raise ValueError("Incomplete method list")
        for trial in record["trials"]:
            m = trial["method"]
            attempt = trial["attempts"][-1]
            if trial["before"] != expected[m, 2024]:
                raise ValueError("Baseline mismatch")
            if not done:
                print(m, "excluded", attempt)
                continue
            if (
                trial["after"] != expected[m, 2025]
                or not attempt["accepted"]
                or trial["operator_s"] != attempt["elapsed_s"]
            ):
                raise ValueError("Rehearsal mismatch")
            print(
                m,
                trial["before"]["wrong_new"],
                "to",
                trial["after"]["wrong_new"],
                "operator seconds",
                round(trial["operator_s"], 2),
                "validation ms",
                round(trial["validation_s"] * 1000, 2),
            )
    if counts != [1, 2]:
        raise ValueError("Expected one partial and two completed logs")


if __name__ == "__main__":
    replay()
