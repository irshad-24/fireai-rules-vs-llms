import json, time
from pathlib import Path
import pandas as pd
from .tax import policy, solve
from .cases import cases, expected


def rules(y):
    bands = (
        "3,7,10,12,15 lakh with rates 5,10,15,20,30 percent. Rebate threshold 7 lakh"
        if y == 2024
        else "4,8,12,16,20,24 lakh with rates 5,10,15,20,25,30 percent. Rebate threshold 12 lakh"
    )
    return f"FY {y} resident salary only. Section 115BAC: zero up to first bound then marginal rates above successive lower bounds {bands}. 87A full rebate through threshold then cap tax at excess income if smaller. Standard deduction 75000. Old regime standard deduction 50000, nil to 250000 (300000 age 60+, 500000 age 80+), 5% till 500000,20% till 1 million,30% thereafter. Rebate through 500000 up to 12500. Old only: c80 cap 150000, nps cap 50000, health and parents each 25000 or 50000 for senior group, interest cap 200000. HRA min(received, rent minus 10% basic floored at zero, 50% basic metro else 40%). Round taxable income to nearest ten. Both: surcharge 10/15/25/37% above 5/10/20/50 million (new max 25%), cap tax plus surcharge at tax with surcharge at last boundary plus excess income. Add 4% cess. Round final INR to nearest ten half up."


def compile_year(year, ask):
    source = {
        2024: "FY 2024-25 (AY 2025-26). Above INR 300000 charge 5%, above 700000 charge 10%, above 1000000 charge 15%, above 1200000 charge 20%, above 1500000 charge 30%. Section 87A income threshold INR 700000.",
        2025: "FY 2025-26 (AY 2026-27). Above INR 400000 charge 5%, above 800000 charge 10%, above 1200000 charge 15%, above 1600000 charge 20%, above 2000000 charge 25%, above 2400000 charge 30%. Section 87A income threshold INR 1200000.",
    }[year]
    prompt = (
        "Transcribe only this Section 115BAC new-regime summary. Do not infer from memory. "
        + source
        + " Return exactly one JSON object. bands = ordered integers following above, excluding zero. rates = matching integer percentages. rebate = income threshold in rupees. Only these three keys."
    )
    for attempt in range(2):
        if attempt:
            prompt += " Re-read every above clause literally, including each intermediate threshold. No extra keys."
        result = ask(prompt)
        config = result["answer"]
        valid = config == policy(year)
        report = dict(source=source, prompt=prompt, result=result, accepted=valid)
        if valid:
            start = time.perf_counter()
            pairs = []
            for y, x in cases():
                if y != year:
                    continue
                goal = [expected(x, y, b) for b in (False, True)]
                x.pop("allowed", None)
                a = solve(x, y, config)
                pairs.append([a[k]["288B"] for k in ("old", "new")] == goal)
            report.update(
                exact=sum(pairs),
                total=len(pairs),
                seconds_local=time.perf_counter() - start,
            )
            valid = bool(pairs) and all(pairs)
            report["accepted"] = valid
        path = Path("evidence") / f"compiler_{year}_{attempt+1}.json"
        path.write_text(json.dumps(report, indent=2))
        if valid:
            print(year, "compiled config validated", sum(pairs), "/", len(pairs))
            return True
        print(year, "REJECTED", config, "see", path)
    print(
        year,
        "Compilation failed. Skipping this compiled policy. Independent benchmarks continue.",
    )
    return False


def run_a(ask):
    rows = []
    approved = {year: compile_year(year, ask) for year in (2024, 2025)}
    print("Compiler acceptance:", approved)
    for year in (2024, 2025):
        items = [
            {k: v for k, v in x.items() if k != "allowed"}
            for y, x in cases()
            if y == year
        ]
        for trial in range(10):
            for j in range(0, len(items) if not trial else 1, 20):
                batch = items[j : j + 20]
                result = ask(
                    rules(year)
                    + " Compute independently. Missing deductions zero. Return JSON array of objects with integer old and new totals and trace string in input order. "
                    + json.dumps(batch),
                    trial,
                )
                for n, x in enumerate(batch):
                    answers = result["answer"]
                    a = (
                        answers[n]
                        if isinstance(answers, list)
                        and n < len(answers)
                        and isinstance(answers[n], dict)
                        else {}
                    )
                    rows.append(
                        [
                            year,
                            trial,
                            j + n,
                            a.get("old"),
                            a.get("new"),
                            result["seconds"] / len(batch),
                            result["tokens"].get("totalTokenCount", 0) / len(batch),
                            a.get("trace"),
                        ]
                    )
                pd.DataFrame(
                    rows,
                    columns=[
                        "year",
                        "trial",
                        "index",
                        "old",
                        "new",
                        "seconds",
                        "tokens",
                        "trace",
                    ],
                ).to_csv("evidence/live_a.csv", index=False)
