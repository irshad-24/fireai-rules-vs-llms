"""Emit explanations without copying free text, addresses or contact details."""

from .quality import hybrid, names
from collections import Counter

reasons = [
    "Unexpected schema",
    "Latitude dtype changed",
    "Created date fails the expected 2023 ISO prefix",
    "Coordinate outside the NYC bounding box",
    "All fields repeat an earlier row",
    "Repeated ID with changes or matching time, location, agency and complaint",
    "Missing descriptor in an agency above the 2% threshold",
    "Closure precedes creation",
    "ZIP and borough pair absent in training",
    "Complaint and descriptor pair absent in training",
    "Closed status with open or pending language",
    "Contact pattern in free text",
]


def explain(batch, reference):
    flags = hybrid(batch, reference)
    for i, name in enumerate(names):
        if name not in flags:
            break
        mask = flags[name]
        if not mask.any():
            continue
        if i < 2:
            detail = (
                sorted(set(batch) ^ set(reference))
                if i == 0
                else [str(reference.latitude.dtype), str(batch.latitude.dtype)]
            )
            yield dict(
                problem=name,
                scope="batch",
                method="rule",
                affected=int(mask.sum()),
                severity="high",
                reason=reasons[i],
                detail=detail,
                action="Quarantine batch",
            )
            return
        for idx in batch.index[mask]:
            yield dict(
                problem=name,
                scope="row",
                row=int(idx),
                method="statistical" if i == 6 else "rule",
                affected=1,
                severity="high" if i in (3, 7, 11) else "review",
                reason=reasons[i],
                action=(
                    "Restrict access and redact"
                    if i == 11
                    else "Review before publishing"
                ),
            )
