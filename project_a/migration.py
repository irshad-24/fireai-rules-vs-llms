"""Time a local promotion of prepared rule, prompt and model artifacts, excluding authorship."""

import json, tempfile, hashlib
from pathlib import Path
from time import perf_counter_ns
from statistics import median
from .tax import policy
from .engines import rules
from .compiled import bind
from .cases import cases


def promote():
    items = [
        {k: v for k, v in x.items() if k != "allowed"}
        for year, x in cases()
        if year == 2025
    ][:20]

    def cached_request(prompt):
        text = (
            prompt
            + " Compute independently. Missing deductions zero. Return JSON array of objects with integer old and new totals and trace string in input order. "
            + json.dumps(items)
        )
        key = hashlib.sha256(f"gemini-3.1-flash-lite|0|{text}".encode()).hexdigest()
        return (Path("evidence") / (key + ".json")).is_file()

    with tempfile.TemporaryDirectory() as td:
        root = Path(td)
        for kind in ("rules", "prompt", "compiled"):

            def prepare(y):
                if kind == "rules":
                    return policy(y)
                if kind == "prompt":
                    return rules(y)
                return json.loads(Path(f"evidence/compiler_{y}_1.json").read_text())[
                    "result"
                ]["answer"]

            active = root / "current.json"
            candidate = root / "new.json"
            times = []
            for _ in range(21):
                active.write_text(json.dumps(prepare(2024)))
                start = perf_counter_ns()
                candidate.write_text(json.dumps(prepare(2025)))
                value = json.loads(candidate.read_text())
                if kind == "prompt":
                    if "FY 2025" not in value or not cached_request(value):
                        raise ValueError("Unrecognized updated prompt")
                else:
                    bind(2025, value)
                candidate.replace(active)
                times.append((perf_counter_ns() - start) / 1e6)
                assert json.loads(active.read_text()) == prepare(2025)
            print(kind, "median promotion ms over 21 updates", round(median(times), 4))


if __name__ == "__main__":
    promote()
