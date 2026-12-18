"""Manual stopwatch for a new, observed change drill in a disposable working copy."""

from pathlib import Path
from datetime import datetime, timezone
import time, json


def main():
    folder = Path("runs")
    folder.mkdir(exist_ok=True)
    for path in ["hand", "direct", "compiled"]:
        input(
            f"Prepare the FY 2024 baseline for {path}. Enter to start your FY 2025 edit."
        )
        start = datetime.now(timezone.utc)
        clock = time.perf_counter()
        input("Make and save the change in your editor. Enter to stop edit time.")
        edit = time.perf_counter() - clock
        input("Enter to start validation in a second terminal.")
        clock = time.perf_counter()
        input("After validation completes press Enter.")
        check = time.perf_counter() - clock
        note = input("Record command, failures, silent errors and evidence file: ")
        with (folder / "manual.jsonl").open("a", encoding="utf8") as f:
            print(
                json.dumps(
                    dict(
                        start=start.isoformat(),
                        method=path,
                        edit_s=edit,
                        validation_s=check,
                        notes=note,
                    )
                ),
                file=f,
            )


if __name__ == "__main__":
    main()
