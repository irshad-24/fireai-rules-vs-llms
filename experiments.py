"""Offline drill, integrity checks and isolated opt-in Gemini trials."""

import json, os, time, hashlib, shutil
from pathlib import Path
from datetime import datetime, timezone
import pandas as pd
from project_a.program import bind, reference, prompt
from project_a.tax import solve
from project_a.engines import rules


def digest(data):
    return hashlib.sha256(data).hexdigest()


def verify():
    for name, checksum in json.loads(Path("checksums.json").read_text()).items():
        if digest(Path(name).read_bytes()) != checksum:
            raise ValueError("Changed benchmark input: " + name)
    print("Benchmark file hashes verified")


def cohort(year):
    df = pd.read_csv("evidence/cases.csv")
    rows = df[df.year == year]
    return [
        (json.loads(r.input), (r.expected_old, r.expected_new))
        for r in rows.itertuples()
    ]


def totals(output):
    return tuple(output[k]["288B"] for k in ("old", "new"))


def drill():
    target = cohort(2025)
    archive = pd.read_csv("evidence/live_a.csv").query("trial==0")
    if [x for x, _ in target] != [x for x, _ in cohort(2024)] or len(target) != 402:
        raise ValueError("Unmatched migration inputs")
    report = []
    for year in (2024, 2025):
        for path in ("hand", "program specification", "direct recorded"):
            start = time.perf_counter()
            if path == "hand":
                calc = lambda x: solve(x, year)
            elif path == "program specification":
                calc = bind(year, reference(year))
            else:
                direct = archive[archive.year == year].sort_values("index")
            ready = time.perf_counter()
            if path == "direct recorded":
                results = list(zip(direct.old, direct.new))
            else:
                results = [totals(calc(x)) for x, _ in target]
                if results != [goal for _, goal in cohort(year)]:
                    raise ValueError("Annual regression in " + path)
            misses = sum(
                a[1] != goal[1] for a, (_, goal) in zip(results, target, strict=True)
            )
            report.append(
                [
                    path,
                    year,
                    (ready - start) * 1000,
                    (time.perf_counter() - ready) * 1000,
                    misses,
                ]
            )
    frame = pd.DataFrame(
        report, columns=["path", "year", "setup_ms", "check_ms", "wrong_new_2025"]
    )
    frame.to_csv("analysis/drill.csv", index=False)
    print(frame.to_string(index=False))
    for key, value in [("year", 2024), ("cess_pct", 4.0), ("extra", 1)]:
        try:
            bind(2025, dict(reference(2025), **{key: value}))
        except ValueError:
            continue
        raise AssertionError("Unsafe program accepted")
    print("804/804 reference program pairs passed. Three invalid programs rejected.")


def fresh(section, resume=None):
    from dotenv import load_dotenv
    from live import ask
    from project_b.batch_review import tasks, make_prompt, normalize
    from project_b.robust import batches

    load_dotenv(".env")
    if not os.getenv("GEMINI_API_KEY", "").strip():
        raise SystemExit("Set GEMINI_API_KEY in a local .env file. No requests sent.")
    os.environ.setdefault("GEMINI_MODEL", "gemini-3.1-flash-lite")
    model = os.environ["GEMINI_MODEL"]
    stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S%fZ")
    if resume and (not resume.isalnum() or not Path("runs", resume).is_dir()):
        raise SystemExit("Use a previous run folder name")
    dest = Path("runs", resume or stamp)
    dest.mkdir(parents=True, exist_ok=bool(resume))
    print("Run folder", dest, flush=True)
    os.environ["FIRE_TRIAL_DIR"] = str(dest.resolve())

    def save(name, data):
        (dest / name).write_text(
            json.dumps(data, indent=2, default=str), encoding="utf8"
        )

    metadata = dict(
        model=model,
        section=section,
        temperature=0,
        source=digest(Path("checksums.json").read_bytes()),
    )
    if resume and json.loads((dest / "run.json").read_text()) != metadata:
        raise ValueError("Different run settings")
    save("run.json", metadata)
    if section in ("compiler", "all"):
        for year in (2024, 2025):
            reply = ask(prompt(year))
            answer = reply["answer"]
            save(f"candidate_{year}.json", answer)
            calc = bind(year, answer)
            print(prompt(year), json.dumps(answer, indent=2), sep="\n")
            start = time.perf_counter()
            if (
                input(
                    f"Review FY {year} against source. Type APPROVE to test: "
                ).strip()
                != "APPROVE"
            ):
                raise SystemExit("Stopped before execution")
            review = time.perf_counter() - start
            data = cohort(year)
            start = time.perf_counter()
            pairs = [totals(calc(x)) for x, _ in data]
            elapsed = time.perf_counter() - start
            hits = sum(a == goal for a, (_, goal) in zip(pairs, data, strict=True))
            save(
                f"review_{year}.json",
                dict(
                    api_seconds=reply["seconds"],
                    tokens=reply["tokens"],
                    review_seconds=review,
                    execution_seconds=elapsed,
                    exact=hits,
                    pairs=pairs,
                ),
            )
            print(year, hits, "/", len(data))
            if hits != 402:
                raise ValueError("Failed fixture gate")
    if section in ("direct", "all"):
        rows = []
        for year in (2024, 2025):
            data = cohort(year)
            for trial in range(10):
                for j in range(0, len(data) if trial == 0 else 1, 20):
                    block = data[j : j + 20]
                    request = (
                        rules(year)
                        + " Compute independently. Missing deductions zero. Return JSON array of objects with integer old and new totals and trace string in input order. "
                        + json.dumps([x for x, _ in block])
                    )
                    out = ask(request, trial)["answer"]
                    if not isinstance(out, list) or len(out) != len(block):
                        raise ValueError("Batch alignment failed")
                    for ix, (v, (_, goal)) in enumerate(zip(out, block)):
                        pair = (v.get("old"), v.get("new"))
                        rows.append([year, trial, j + ix, *pair, pair == goal])
                    df = pd.DataFrame(
                        rows, columns=["year", "trial", "index", "old", "new", "exact"]
                    )
                    df.to_csv(dest / "direct.csv", index=False)
        print(df.query("trial==0").groupby("year").exact.agg(["sum", "size"]))
    if section in ("quality", "all"):
        rows = []
        for seed, i, name, rate, d, mask in batches(3):
            request = make_prompt(*tasks[i], d)
            idx, reason = normalize(
                ask(request, seed * 100 + int(rate * 100))["answer"], len(d)
            )
            rows.append(
                [
                    seed,
                    name,
                    rate,
                    int(mask.sum()),
                    d.index.isin(idx)[mask].mean(),
                    reason,
                ]
            )
            df = pd.DataFrame(
                rows, columns=["seed", "check", "rate", "rows", "score", "reason"]
            )
            df.to_csv(dest / "quality.csv", index=False)
        print(df.groupby(["check", df.rate.eq(0).rename("control")]).score.mean())
    records = [json.loads(f.read_text()) for f in dest.glob("*.request.json")]
    pd.DataFrame(
        [
            dict(
                method=(
                    "compiler"
                    if "Compile only" in r["prompt"]
                    else (
                        "direct"
                        if "Compute independently" in r["prompt"]
                        else "quality"
                    )
                ),
                seconds=r["seconds"],
                tokens=r["tokens"].get("totalTokenCount", 0),
                hash=r["response_hash"],
            )
            for r in records
        ]
    ).to_csv(dest / "requests.csv", index=False)
    print(
        "Requests",
        len(records),
        "tokens",
        sum(r["tokens"].get("totalTokenCount", 0) for r in records),
    )
    save(
        "complete.json",
        dict(requests=len(records), completed=datetime.now(timezone.utc)),
    )


if __name__ == "__main__":
    drill()
