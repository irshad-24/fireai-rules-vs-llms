"""Restricted salary rule interpreter. No eval, imports or model-authored Python."""

import json
from decimal import Decimal as D, ROUND_HALF_UP
from .tax import policy
from .engines import rules


def reference(year):
    p = policy(year)
    return dict(
        year=year,
        round_to=10,
        cess_pct=4,
        old=dict(
            standard=50000,
            age_bands=[[0, 250000], [60, 300000], [80, 500000]],
            bands=[500000, 1000000],
            rates=[5, 20, 30],
            rebate=["cap", 500000, 12500],
            surcharge=[[5000000, 10], [10000000, 15], [20000000, 25], [50000000, 37]],
            claims=dict(
                hra=["minimum", 10, 50, 40],
                c80=["limit", 150000],
                nps=["limit", 50000],
                interest=["limit", 200000],
                health=["group", 60, 25000, 50000],
                parents=["group", 60, 25000, 50000],
            ),
        ),
        new=dict(
            standard=75000,
            age_bands=[],
            bands=p["bands"],
            rates=p["rates"],
            rebate=["excess", p["rebate"]],
            claims={},
            surcharge=[[5000000, 10], [10000000, 15], [20000000, 25]],
        ),
    )


def prompt(year):
    schedule = {
        2024: "Above INR 300000 charge 5%. Above INR 700000 charge 10%. Above INR 1000000 charge 15%. Above INR 1200000 charge 20%. Above INR 1500000 charge 30%. Rebate threshold INR 700000.",
        2025: "Above INR 400000 charge 5%. Above INR 800000 charge 10%. Above INR 1200000 charge 15%. Above INR 1600000 charge 20%. Above INR 2000000 charge 25%. Above INR 2400000 charge 30%. Rebate threshold INR 1200000.",
    }[year]
    source = (f"FY {year} resident salary only. Section 115BAC new regime. "
              "Use only this schedule, never a remembered schedule. Zero through the first bound. "
              + schedule + " 87A " + rules(year).split(" 87A ",1)[1])
    return source + """
Copy each amount immediately after Above INR into new.bands in order.
Copy its corresponding percentage into new.rates. Check each pair against the text before responding.
Senior means age 60 or over. Rates are integer percentages. Use rupees.
Compile only the above into JSON. Top level fields year (starting year integer),
round_to (rupees), cess_pct, old, new. Each regime has exactly:
standard, age_bands (old list of [minimum age starting at 0, nil limit] in increasing
age order, new []), bands (lower bounds for positive marginal rates, omit the old
first bound supplied by age_bands), rates (all positive rates including first),
rebate (["cap",threshold,maximum] for fixed cap or ["excess",threshold] for relief),
surcharge (list of [lower bound, rate] for actual increases only),
claims (object containing eligible claims only, {} if none).
Claim keys and instruction formats: hra ["minimum",rent offset percent,metro percent,
other percent], c80, nps and interest each ["limit",amount], health and parents
each ["group",senior age,regular cap,senior cap]. No extra fields or explanations."""


def canonical(d):
    return json.dumps(d, sort_keys=True, allow_nan=False)


def bind(year, candidate):
    if canonical(candidate) != canonical(reference(year)):
        raise ValueError("Rule program disagrees with the reviewed specification")
    program = json.loads(canonical(candidate))

    def execute(profile):
        g = lambda k: profile.get(k, 0)
        if (
            not {"age", "salary"} <= profile.keys()
            or not 1 <= g("age") <= 120
            or any(v < 0 for v in profile.values())
        ):
            raise ValueError("Check age and amounts")
        if g("parents") and type(profile.get("senior_parent")) is not bool:
            raise ValueError("Confirm parent status")
        if g("rent") and not {"basic", "hra", "metro"} <= profile.keys():
            raise ValueError("Incomplete rent claim")
        if g("basic") + g("hra") > g("salary"):
            raise ValueError("Salary components exceed gross")

        def rounded(v):
            unit = program["round_to"]
            return int((D(v) / unit).quantize(D(1), rounding=ROUND_HALF_UP)) * unit

        result = {}
        for regime in ("old", "new"):
            r = program[regime]
            deductions = {"16(ia)": min(g("salary"), r["standard"])}
            for k, (op, *args) in r["claims"].items():
                if op == "limit":
                    amount = min(g(k), args[0])
                elif op == "group":
                    age, low, high = args
                    senior = (
                        g("senior_parent")
                        if k == "parents"
                        else g("age") >= age or g("senior_spouse")
                    )
                    amount = min(g(k), high if senior else low)
                elif op == "minimum":
                    portion = D(g("basic")) / 100
                    amount = min(
                        g(k),
                        max(0, g("rent") - portion * args[0]),
                        portion * args[1 if g("metro") else 2],
                    )
                else:
                    raise ValueError(op)
                deductions[k] = amount
            t = rounded(max(0, g("salary") - sum(deductions.values())))
            cuts = [b for age, b in r["age_bands"] if g("age") >= age][-1:] + r["bands"]

            def charge(v):
                return [
                    D(max(0, min(v, b) - a)) * pct / 100
                    for a, b, pct in zip(cuts, cuts[1:] + [v], r["rates"], strict=True)
                ]

            parts = charge(t)
            gross = sum(parts)
            mode, threshold, *cap = r["rebate"]
            discount = (
                (min(gross, cap[0]) if t <= threshold else 0)
                if mode == "cap"
                else max(0, gross - max(0, t - threshold))
            )
            net = gross - discount
            extra = relief = previous = 0
            for boundary, rate in r["surcharge"]:
                if t <= boundary:
                    break
                extra = net * rate / 100
                relief = max(
                    0,
                    net
                    + extra
                    - sum(charge(boundary)) * (100 + previous) / 100
                    - (t - boundary),
                )
                previous = rate
            subtotal = net + extra - relief
            cess = subtotal * program["cess_pct"] / 100
            result[regime] = {
                "deductions": deductions,
                "288A": t,
                "bands": parts,
                "87A": discount,
                "surcharge": extra,
                "relief": relief,
                "HEC": cess,
                "288B": rounded(subtotal + cess),
            }
        return result

    return execute
