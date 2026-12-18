import calendar, subprocess, io
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import pandas as pd


def get(m):
    date = f"2023-{m:02}"
    end = calendar.monthrange(2023, m)[1]
    url = f"https://data.cityofnewyork.us/resource/erm2-nwe9.csv?$where=created_date%20between%20%27{date}-01T00:00:00%27%20and%20%27{date}-{end}T23:59:59%27&$limit=100"
    file = Path(f"evidence/slices/{m:02}.csv")
    if not file.exists():
        data = subprocess.check_output(
            ["curl", "--retry", "2", "-fsSL", "--max-time", "50", url]
        )
        d = pd.read_csv(
            io.BytesIO(data),
            dtype=str,
            usecols=[
                "unique_key",
                "created_date",
                "closed_date",
                "descriptor",
                "incident_zip",
                "latitude",
            ],
        )
        assert len(d) == 100 and d.created_date.str.startswith(date).all()
        d.to_csv(file, index=False)


if __name__ == "__main__":
    Path("evidence/slices").mkdir(exist_ok=True)
    with ThreadPoolExecutor(4) as pool:
        list(pool.map(get, range(1, 13)))


def profile_months():
    rows = []
    seen = set()
    for m in range(1, 13):
        d = pd.read_csv(f"evidence/slices/{m:02}.csv", dtype=str)
        assert len(d) == 100 and d.created_date.str.startswith(f"2023-{m:02}").all()
        seen.update(d.unique_key)
        bad = d.closed_date < d.created_date
        rows.append(
            [
                m,
                len(d),
                d.descriptor.isna().sum(),
                d.incident_zip.isna().sum(),
                d.latitude.isna().sum(),
                d.closed_date.isna().sum(),
                int(bad.sum()),
                " ".join(d.loc[bad, "unique_key"].head(3)),
            ]
        )
    assert len(seen) == 1200
    f = pd.DataFrame(
        rows,
        columns=[
            "month",
            "rows",
            "missing_descriptor",
            "missing_zip",
            "missing_latitude",
            "missing_close",
            "reversed",
            "examples",
        ],
    )
    f.to_csv("analysis/month_profile.csv", index=False)
    print(f.iloc[:, 1:-1].sum())
