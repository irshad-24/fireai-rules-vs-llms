"""Validate model-extracted data before binding it to a salary calculation."""

from pathlib import Path
import json
from .tax import policy, solve


def bind(year, config):
    expected = policy(year)
    if not isinstance(config, dict) or set(config) != set(expected):
        raise ValueError("Unexpected policy fields")
    for key in ("bands", "rates"):
        if type(config[key]) != list or not all(type(v) == int for v in config[key]):
            raise ValueError("Expected whole number thresholds and rates")
    if type(config["rebate"]) != int or config != expected:
        raise ValueError("Schedule differs from approved annual provisions")
    frozen = json.loads(json.dumps(config))

    def calculate(profile):
        return solve(profile, year, frozen)

    return calculate


def load(year):
    record = json.loads(Path(f"evidence/compiler_{year}_1.json").read_text())
    if record.get("accepted") is not True:
        raise ValueError("Unapproved compiler result")
    return bind(year, record["result"]["answer"])
