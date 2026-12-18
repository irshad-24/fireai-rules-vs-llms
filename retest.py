"""Run the two follow-up protocols using shared transport."""

import json, os, sys
from pathlib import Path
from live import ask
from project_a.repeat import evaluate as evaluate_tax
from project_b.batch_review import evaluate as evaluate_quality

out = Path("analysis")
out.mkdir(exist_ok=True)
if __name__ == "__main__":
    if "--live" in sys.argv:
        from dotenv import load_dotenv

        load_dotenv(".env", override=True)
        if not os.getenv("GEMINI_API_KEY"):
            raise SystemExit("Missing .env key")
    else:

        def offline(prompt, trial=0):
            import hashlib

            key = hashlib.sha256(
                f"gemini-3.1-flash-lite|{trial}|{prompt}".encode()
            ).hexdigest()
            path = Path("evidence") / (key + ".json")
            if not path.exists():
                raise SystemExit(
                    "Follow-up cache incomplete. Use --live for new calls."
                )
            return json.loads(path.read_text())

        ask = offline
    os.environ["GEMINI_MODEL"] = "gemini-3.1-flash-lite"
    os.environ["DELAY"] = "15"
    evaluate_quality(ask, out)
    evaluate_tax(ask, out)
