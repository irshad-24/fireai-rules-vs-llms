import pandas as pd
import numpy as np
from time import perf_counter
from pathlib import Path
import re

names = "schema type date_format swapped exact near null_spike chronology zip_pair topic_pair status_text pii".split()
cols = "unique_key created_date closed_date agency complaint_type descriptor status resolution_description incident_zip borough latitude longitude".split()
pairs = {
    8: ["incident_zip", "borough"],
    9: ["complaint_type", "descriptor"],
    10: ["status", "resolution_description"],
}


def profile(d):
    issues = {"missing " + c: d[c].isna() for c in cols}
    issues["closed before creation"] = d.closed_date < d.created_date
    issues["duplicate key"] = d.unique_key.duplicated()
    return pd.DataFrame(
        [
            (k, int(m.sum()), ",".join(d.loc[m, "unique_key"].head(3)))
            for k, m in issues.items()
        ],
        columns=["issue", "count", "example IDs"],
    )


def prepare(write_profile=True):
    path = Path("evidence/sample.csv.gz")
    d = pd.read_csv(path, dtype=str)
    if write_profile:
        profile(d).to_csv("evidence/profile.csv", index=False)
    d = d.dropna().drop_duplicates("unique_key").copy()
    d["latitude"] = d.latitude.astype(float)
    d["longitude"] = d.longitude.astype(float)
    d = d[
        (d.closed_date >= d.created_date)
        & (d.status == "Closed")
        & d.latitude.between(40, 41)
        & d.longitude.between(-75, -73)
    ]
    d = d.sample(frac=1, random_state=49).reset_index(drop=True)
    train = d.iloc[: len(d) // 2]
    test = d.iloc[len(train) :].head(1000).reset_index(drop=True)
    return train, test


def inject(d, i, rate=0.05):
    b = d.copy()
    idx = b.sample(frac=rate, random_state=71 + i).index
    if i == 0:
        b = b.rename(columns={"descriptor": "detail"})
    if i == 1:
        b.latitude = b.latitude.astype(str)
    if i in [0, 1]:
        idx = b.index
    if i == 2:
        idx = b.tail(len(idx)).index
        b.loc[idx, "created_date"] = pd.to_datetime(
            b.loc[idx, "created_date"]
        ).dt.strftime("%d/%m/%Y %H:%M")
    if i == 3:
        b.loc[idx, ["latitude", "longitude"]] = b.loc[
            idx, ["longitude", "latitude"]
        ].values
    if i in (4, 5):
        for j in sorted(idx):
            if j == 0:
                continue
            b.loc[j] = b.loc[j - 1]
            if i == 5:
                b.loc[j, "descriptor"] += "."
        idx = idx[idx != 0]
    if i == 6:
        idx = b[b.agency == b.agency.mode()[0]].index[: len(idx)]
        b.loc[idx, "descriptor"] = None
    if i == 7:
        b.loc[idx, "closed_date"] = "2022-12-31T12:00:00.000"
    if i == 8:
        b.loc[idx, "borough"] = np.where(
            b.loc[idx, "borough"] == "QUEENS", "BRONX", "QUEENS"
        )
    if i == 9:
        b.loc[idx, "descriptor"] = np.where(
            b.loc[idx, "complaint_type"] == "HEAT/HOT WATER",
            "Loud Music/Party",
            "No Heat",
        )
    if i == 10:
        b.loc[idx, "resolution_description"] = (
            "This request remains open and is awaiting investigation."
        )
    if i == 11:
        for j in idx:
            b.loc[j, "resolution_description"] += [
                " jane@example.invalid",
                " 212-555-0101",
                " Contact: Jane Example",
            ][j % 3]
    return b, b.index.isin(idx)


def detect(b, t, i, stat=False):
    def constant(flag):
        return np.full(len(b), flag)

    if i == 0:
        return constant(
            len(set(b) & set(t)) / len(set(t) | set(b)) < 0.97
            if stat
            else set(b) != set(t)
        )
    if i == 1:
        return constant(
            b.latitude.map(type).eq(float).mean() < 0.98
            if stat
            else b.latitude.dtype != t.latitude.dtype
        )
    if i == 2:
        if stat:
            return b.created_date.str.len() != t.created_date.str.len().mode()[0]
        return ~b.created_date.str.match(r"^2023-\d\d-\d\dT")
    if i == 3:
        if stat:
            return (b.latitude - t.latitude.mean()).abs() > 5 * t.latitude.std()
        return ~b.latitude.between(40, 41) | ~b.longitude.between(-75, -73)
    if i in (4, 5):
        keys = (
            b
            if i == 4
            else b[
                [
                    "agency",
                    "created_date",
                    "incident_zip",
                    "complaint_type",
                    "latitude",
                    "longitude",
                ]
            ]
        )
        if stat:
            h = pd.util.hash_pandas_object(keys, index=False)
            return h.groupby(h).transform("size") > 1
        return keys.duplicated()
    if i == 6:
        missing = b.descriptor.isna()
        return (
            missing & (missing.groupby(b.agency).transform("mean") > 0.02)
            if stat
            else missing
        )
    if i == 7:
        if not stat:
            return b.closed_date < b.created_date
        hours = (
            lambda f: (
                pd.to_datetime(f.closed_date) - pd.to_datetime(f.created_date)
            ).dt.total_seconds()
            / 3600
        )
        return hours(b) < hours(t).quantile(0.001)
    if i in pairs:
        a, c = pairs[i]
        if stat:
            freq = t.groupby([a, c]).size() / t.groupby(a).size()
            return (
                freq.reindex(pd.MultiIndex.from_frame(b[[a, c]]), fill_value=0).values
                < 0.001
            )
        if i == 10:
            return b.status.eq("Closed") & b[c].str.contains(
                "remains open|still pending", case=False, na=False
            )
        return ~pd.MultiIndex.from_frame(b[[a, c]]).isin(
            pd.MultiIndex.from_frame(t[[a, c]])
        )
    text = b.resolution_description.fillna("") + " " + b.descriptor.fillna("")
    if stat:
        from sklearn.feature_extraction.text import TfidfVectorizer
        from sklearn.metrics.pairwise import linear_kernel

        v = TfidfVectorizer(analyzer="char", ngram_range=(3, 3))
        ref = v.fit_transform(
            (t.resolution_description.fillna("") + " " + t.descriptor.fillna(""))
            .drop_duplicates()
            .head(500)
        )
        return linear_kernel(v.transform(text), ref).max(axis=1) < 0.94
    return text.str.contains(r"@|\d{3}[- ]\d{3}[- ]\d{4}|Contact: [A-Z][a-z]+ [A-Z]")


def bench():
    train, test = prepare()
    rows = []
    for i, name in enumerate(names):
        b, y = inject(test, i)
        for stat in (False, True):
            start = perf_counter()
            pred = np.asarray(detect(b, train, i, stat))
            elapsed = perf_counter() - start
            clean = np.asarray(detect(test, train, i, stat))
            rows.append(
                [
                    name,
                    "stat" if stat else "rule",
                    sum(y),
                    pred[y].mean(),
                    clean.mean(),
                    int(len(b) / elapsed),
                ]
            )
    results = pd.DataFrame(
        rows,
        columns=["problem", "method", "injected", "recall", "clean_FPR", "rows_sec"],
    )
    results.to_csv("evidence/detectors.csv", index=False)
    return results


def shifted(d):
    """Same request ID, changed payload. Review as potential update."""
    return d.unique_key.duplicated() & ~d.duplicated()


def hybrid(b, t):
    alerts = {}
    for i, k in enumerate(names):
        alerts[k] = detect(b, t, i, i == 6)
        if i == 5:
            alerts[k] = alerts[k] | shifted(b)
        if i < 2 and alerts[k].any():
            break
    return pd.DataFrame(alerts, index=b.index)


def combined():
    t, b = prepare()
    clean = hybrid(b, t).any(axis=1).mean()
    hits = n = 0
    elapsed = 0
    for i in range(12):
        dirty, y = inject(b, i)
        start = perf_counter()
        flags = hybrid(dirty, t)
        elapsed += perf_counter() - start
        hits += flags[names[i]][y].sum()
        n += sum(y)
    return dict(
        hits=int(hits),
        labels=int(n),
        clean_alarm=float(clean),
        rows_sec=int(len(b) * 12 / elapsed),
    )
