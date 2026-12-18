"""Offline, timed FY change exercise. Writes only to runs/."""

import json
import os
from datetime import datetime, timezone
from pathlib import Path
from time import perf_counter
import pandas as pd
from experiments import cohort, verify
from program_replay import reviewed
from project_a.tax import policy, solve
from project_a.engines import rules


def now():
    return datetime.now(timezone.utc).isoformat()


def score(data, direct, mode, year, config=None):
    if mode == "direct":
        values = direct[direct.year == year].sort_values("index").new.tolist()
    else:
        fn = reviewed(year) if mode == "compiled" else lambda x: solve(x, year, config)
        values = [fn(x)["new"]["288B"] for x, _ in data]
    return dict(
        wrong_new=sum(
            int(v != goal[1]) for v, (_, goal) in zip(values, data, strict=True)
        ),
        missing=int(pd.isna(values).sum()),
    )


def main():
    os.chdir(Path(__file__).resolve().parent)
    verify()
    data = cohort(2025)
    if len(data) != 402 or [x for x, _ in data] != [x for x, _ in cohort(2024)]:
        raise ValueError("Unmatched cohorts")
    direct = pd.read_csv("evidence/live_a.csv").query("trial==0")
    folder = Path("runs") / datetime.now(timezone.utc).strftime(
        "migration_%Y%m%dT%H%M%S%fZ"
    )
    folder.mkdir(parents=True)
    path = folder / "migration.json"
    report = dict(
        start=now(),
        scope="Guided re-enactment, same operator, fixed order, existing annual references and recorded Gemini responses. No original development or API time.",
        trials=[],
    )

    def save():
        temp = path.with_suffix(".tmp")
        temp.write_text(json.dumps(report, indent=2), encoding="utf8")
        temp.replace(path)

    print("FY 2025 target from project summary:", rules(2025))
    print(
        "Three timed tasks. Reading the instructions before pressing Enter is untimed. Ctrl+C stops. No network."
    )
    for mode in ("hand", "direct", "compiled"):
        old = score(data, direct, mode, 2024)
        print("\n", mode, "FY 2024 output against 402 FY 2025 targets:", old)
        if mode == "hand":
            print(
                "Edit the annual configuration by entering three lines. Use whole rupees, comma-separated, no spaces or currency signs."
            )
            print("Old:", policy(2024), "Target:", policy(2025))
        elif mode == "direct":
            print(
                "Replace the annual clause of the FY 2024 prompt. The FY label changes automatically. Only an exact match can use recorded responses."
            )
            print("Old:", rules(2024).split("lower bounds ")[1].split(". 87A")[0])
            clause = rules(2025).split("lower bounds ")[1].split(". 87A")[0]
            print("Target line (without trailing period):", clause)
        else:
            print(
                "Review the saved program change against the supplied target. Type APPROVE only if all changed instructions agree, otherwise STOP."
            )
        input("Press Enter to start this task. ")
        trial = dict(method=mode, before=old, started=now(), attempts=[])
        report["trials"].append(trial)
        start = perf_counter()
        while True:
            config = None
            if mode == "hand":
                given = [input(k + " > ").strip() for k in ("bands", "rates", "rebate")]
                try:
                    config = dict(
                        bands=list(map(int, given[0].split(","))),
                        rates=list(map(int, given[1].split(","))),
                        rebate=int(given[2]),
                    )
                except ValueError:
                    config = None
                ok = config == policy(2025)
            elif mode == "direct":
                given = input("Updated clause > ").strip()
                ok = rules(2024).replace("FY 2024", "FY 2025").replace(
                    rules(2024).split("lower bounds ")[1].split(". 87A")[0], given
                ) == rules(2025)
            else:
                from program_replay import GOOD, read

                a, b = [read(GOOD / f"candidate_{year}.json") for year in (2024, 2025)]
                for k in b["new"]:
                    if a["new"][k] != b["new"][k]:
                        print(k, a["new"][k], "->", b["new"][k])
                print("Target", policy(2025))
                given = input("Decision > ").strip()
                ok = given == "APPROVE"
            elapsed = perf_counter() - start
            trial["attempts"].append(dict(elapsed_s=elapsed, accepted=ok))
            save()
            if ok:
                break
            if mode == "compiled":
                raise SystemExit(f"Stopped. Partial results in {path}")
            print("Does not match the approved target. Retry. Timer continues.")
        check = perf_counter()
        after = score(data, direct, mode, 2025, config)
        trial.update(
            operator_s=elapsed, validation_s=perf_counter() - check, after=after
        )
        save()
        print("After:", after, "Operator seconds:", round(elapsed, 2))
    report["completed"] = now()
    save()
    print("Finished. Upload only", path.resolve())


if __name__ == "__main__":
    main()
