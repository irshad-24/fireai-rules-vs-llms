"""Reconcile saved Gemini responses with approval records and independent fixtures."""

import json
from pathlib import Path
from experiments import cohort, totals, digest
from project_a.program import bind, prompt

ROOT = Path("evidence/programs")
GOOD = ROOT / "20261218T213449692823Z"
BAD = ROOT / "20261218T212847949225Z"


def read(path):
    return json.loads(path.read_bytes())


def reviewed(year):
    return bind(year, read(GOOD / f"candidate_{year}.json"))


def check(condition, label):
    if not condition:
        raise ValueError(label)


def replay():
    tokens = seconds = accepted = 0
    seen = set()
    for folder in (BAD, GOOD):
        for file in sorted(folder.glob("*.request.json"), reverse=True):
            r = read(file)
            raw = r["raw"]
            check(
                digest(json.dumps(raw, sort_keys=True).encode()) == r["response_hash"],
                "Response hash",
            )
            key = digest(f"{r['model']}|{r['trial']}|{r['prompt']}".encode())
            check(file.name == key + ".request.json", "Request hash")
            answer = json.loads(raw["candidates"][0]["content"]["parts"][-1]["text"])
            y = answer["year"]
            check(
                answer == r["answer"] == read(folder / f"candidate_{y}.json"),
                "Candidate",
            )
            check(raw["usageMetadata"] == r["tokens"], "Token metadata")
            tokens += r["tokens"]["totalTokenCount"]
            seconds += r["seconds"]
            if folder == BAD:
                try:
                    bind(y, answer)
                except ValueError:
                    print("Rejected original candidate", answer["new"]["bands"])
                    continue
                raise ValueError("Invalid program passed")
            check(prompt(y) == r["prompt"], "Prompt drift")
            review = read(folder / f"review_{y}.json")
            calc = reviewed(y)
            data = cohort(y)
            pairs = [list(totals(calc(x))) for x, _ in data]
            check(
                pairs == review["pairs"] == [list(goal) for _, goal in data],
                "Tax totals",
            )
            check(
                len(pairs) == review["exact"] == 402
                and r["tokens"] == review["tokens"]
                and r["seconds"] == review["api_seconds"],
                "Review metrics",
            )
            seen.add(y)
            accepted += r["tokens"]["totalTokenCount"]
            print(
                y,
                len(pairs),
                "matched",
                r["tokens"]["totalTokenCount"],
                "tokens",
                r["seconds"],
                "API s",
                review["review_seconds"],
                "approval wait s",
                review["execution_seconds"] * 1000,
                "ms",
            )
    check(seen == {2024, 2025}, "Missing year")
    print("Successful tokens", accepted, "All tokens", tokens, "API seconds", seconds)


if __name__ == "__main__":
    replay()
