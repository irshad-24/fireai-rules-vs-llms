"""Opt-in Gemini REST experiments. Cache successful answers by request and trial."""

import json, os, time, hashlib, urllib.request
from pathlib import Path
from project_a.engines import run_a, rules
from project_b.review import run_b as review, normalize


def ask(prompt, trial=0):
    model = os.environ["GEMINI_MODEL"]
    key = hashlib.sha256(f"{model}|{trial}|{prompt}".encode()).hexdigest()
    directory = os.getenv("FIRE_TRIAL_DIR")
    path = Path(directory or "evidence") / (
        key + (".request.json" if directory else ".json")
    )
    if path.exists():
        return json.loads(path.read_text())
    data = {
        "contents": [{"parts": [{"text": prompt}]}],
        "generationConfig": {"temperature": 0, "responseMimeType": "application/json"},
    }
    req = urllib.request.Request(
        "https://generativelanguage.googleapis.com/v1beta/models/"
        + model
        + ":generateContent",
        json.dumps(data).encode(),
        {
            "Content-Type": "application/json",
            "x-goog-api-key": os.environ["GEMINI_API_KEY"],
        },
    )
    print("Gemini request", key[:10], flush=True)
    time.sleep(float(os.getenv("DELAY", "15")))
    start = time.perf_counter()
    with urllib.request.urlopen(req, timeout=120) as r:
        obj = json.load(r)
    result = dict(
        model=model,
        seconds=time.perf_counter() - start,
        tokens=obj["usageMetadata"],
        answer=json.loads(obj["candidates"][0]["content"]["parts"][-1]["text"]),
    )
    if directory:
        result.update(
            prompt=prompt,
            trial=trial,
            temperature=0,
            timestamp=time.time(),
            raw=obj,
            response_hash=hashlib.sha256(
                json.dumps(obj, sort_keys=True).encode()
            ).hexdigest(),
        )
    temp = path.with_suffix(".tmp")
    temp.write_text(json.dumps(result))
    temp.replace(path)
    return result


def run_b():
    review(ask)


def run():
    run_a(ask)
    run_b()


if __name__ == "__main__":
    run()
