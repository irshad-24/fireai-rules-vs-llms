import os
from pathlib import Path
import pandas as pd
from dotenv import load_dotenv
import live

if __name__ == "__main__":
    load_dotenv(".env", override=True)
    os.environ["GEMINI_MODEL"] = "gemini-3.1-flash-lite"
    os.environ["DELAY"] = "15"
    if not os.getenv("GEMINI_API_KEY"):
        raise SystemExit("Missing key in .env")
    a = pd.read_csv(Path("evidence/live_a.csv"))
    print(
        "Project A rows:",
        len(a),
        "/ 1164. Missing one or both answers:",
        a[["old", "new"]].isna().any(axis=1).sum(),
    )
    live.run_b()
    b = pd.read_csv("evidence/live_b.csv")
    print(b.iloc[:, :3].to_string(index=False))
    print("Project B scored", b.recall_or_control_rate.count(), "/ 24")
