from decimal import Decimal as D, ROUND_HALF_UP
import re


def policy(year):
    if year not in (2024, 2025):
        raise ValueError("Unsupported financial year")
    return (
        dict(
            bands=[300000, 700000, 1000000, 1200000, 1500000],
            rates=[5, 10, 15, 20, 30],
            rebate=700000,
        )
        if year == 2024
        else dict(
            bands=[400000, 800000, 1200000, 1600000, 2000000, 2400000],
            rates=[5, 10, 15, 20, 25, 30],
            rebate=1200000,
        )
    )


def solve(x, y, compiled=None):
    reviewed = policy(y)
    if compiled is not None and compiled != reviewed:
        raise ValueError("Unapproved policy for financial year")
    p = reviewed if compiled is None else compiled
    if not {"age", "salary"} <= x.keys():
        raise ValueError("Age and annual gross salary are required")
    if x.get("parents") and type(x.get("senior_parent")) is not bool:
        raise ValueError("Confirm whether a covered parent is a senior")
    age = x["age"]
    if not 1 <= age <= 120 or any(v < 0 for v in x.values()):
        raise ValueError("Check age and amounts")
    g = lambda k: x.get(k, 0)
    if g("rent") and not {"basic", "hra", "metro"} <= x.keys():
        raise ValueError("Supply HRA salary, HRA received and metro status")
    basic = D(g("basic"))
    if basic + g("hra") > g("salary"):
        raise ValueError("Components exceed salary")
    deductions = {
        "10(13A) Rule 2A": min(
            g("hra"),
            max(0, g("rent") - basic / 10),
            basic * (5 if g("metro") else 4) / 10,
        ),
        "80C": min(g("c80"), 150000),
        "80CCD(1B)": min(g("nps"), 50000),
        "80D household": min(
            g("health"), 50000 if age >= 60 or g("senior_spouse") else 25000
        ),
        "80D parents": min(g("parents"), 50000 if g("senior_parent") else 25000),
        "24(b)": min(g("interest"), 200000),
    }
    out = {}
    for new in (False, True):
        cuts = (
            p["bands"]
            if new
            else [
                500000 if age >= 80 else 300000 if age >= 60 else 250000,
                500000,
                1000000,
            ]
        )
        rates = p["rates"] if new else [5, 20, 30]
        ded = {} if new else deductions.copy()
        ded["16(ia)"] = min(g("salary"), 75000 if new else 50000)
        t = int(
            max(D(0), D(g("salary") - sum(ded.values()))).quantize(
                D("1E1"), rounding=ROUND_HALF_UP
            )
        )

        def slabs(v):
            return [
                D(max(0, min(v, b) - a)) * r / 100
                for a, b, r in zip(cuts, cuts[1:] + [v], rates)
            ]

        parts = slabs(t)
        gross = sum(parts)
        rebate = (
            max(0, gross - max(0, t - p["rebate"]))
            if new
            else min(gross, 12500) if t <= 500000 else 0
        )
        net = gross - rebate
        surcharge = relief = prior = 0
        for level, rate in [
            (5000000, 10),
            (10000000, 15),
            (20000000, 25),
            (50000000, 37),
        ]:
            if t <= level or (new and rate == 37):
                break
            surcharge = net * rate / 100
            relief = max(
                0,
                net + surcharge - sum(slabs(level)) * (100 + prior) / 100 - (t - level),
            )
            prior = rate
        subtotal = net + surcharge - relief
        cess = subtotal * 4 / 100
        total = int((subtotal + cess).quantize(D("1E1"), rounding=ROUND_HALF_UP))
        out["new" if new else "old"] = {
            "gross salary": g("salary"),
            "tax per marginal band": [
                {"above": a, "rate percent": r, "charge": charge}
                for a, r, charge in zip(cuts, rates, parts)
            ],
            "before rebate": gross,
            "after rebate": net,
            "before cess": subtotal,
            "rounding adjustment": total - (subtotal + cess),
            "deductions": ded,
            "288A": t,
            "115BAC" if new else "Finance Act Schedule I": parts,
            "87A": rebate,
            "Finance Act surcharge": surcharge,
            "marginal relief": relief,
            "HEC": cess,
            "288B": total,
        }
    diff = out["old"]["288B"] - out["new"]["288B"]
    out.update(
        choice="tie" if not diff else "new" if diff > 0 else "old", saving=abs(diff)
    )
    return out


def _extract(text):
    s = re.sub(r"(?<=\d),(?=\d)", "", text.lower()).replace(",", " ")
    s = re.sub(r"\bnon[ -]?senior\b", "non-senior", s)
    if re.search(
        r"\b(?:ctc|take.home|net pay|bonus|freelance|business|capital gains|dividend|shares|rental income)\b",
        s,
    ):
        return {
            "ask": "Please separate gross salary. Other income is outside this calculator."
        }
    if re.search(
        r"\b(?:not sure|around|between|roughly|actually|instead|per annum or|per day|monthly|mahina|per month)\b|/mo|[-−]\s*\d",
        s,
    ):
        return {
            "ask": "Confirm one exact annual gross salary and annual claim amounts."
        }
    if (
        re.search(r"\b(?:non[- ]metro|not metro)\b", s)
        and len(re.findall(r"\bmetro\b", s)) > 1
    ):
        return {"ask": "Is the rented home metro or non-metro for HRA?"}
    if "not metro" in s or "not a metro" in s:
        return {"ask": "Confirm non-metro or metro status explicitly."}
    if "no deductions" in s and "no other deductions" in s:
        return {"ask": "Confirm which deductions apply."}
    if re.search(
        r"\b(?:salary|earn|income|pay)\s*(?:is|hai|of|=|:)?\s*₹?\s*\d+(?:\.\d+)?\s*(?:lakh|lac|lpa|k)?\s*(?:to|or|/)\s*\d",
        s,
    ):
        return {"ask": "Which gross salary amount is final?"}
    s = re.sub(r"\b(?:meri umar|umar)\s*", "age ", s)
    s = re.sub(r"\b(?:koi deduction nahi|no claims)\b", "no deductions", s)
    s = re.sub(r"\b(?:meri tankhwa|tankhwa)\b", "salary", s)
    nums = set()
    for amount, unit in re.findall(
        r"(?:salary|earn|kamata hoon|income|pay)\s*(?:is|hai|of|=|:)?\s*[₹ ]*(\d+(?:\.\d+)?)\s*(lpa|lakhs?|lacs?|k)?",
        s,
    ):
        nums.add(int(D(amount) * ({"k": 1000, "": 1}.get(unit, 100000))))
    ages = set(re.findall(r"(?:age[d]?\s*|i am )(\d{1,3})\b", s))
    if len(nums) != 1:
        return {"ask": "Please confirm one gross annual salary in INR."}
    if len(ages) != 1 or not 1 <= int(next(iter(ages))) <= 120:
        return {"ask": "What is your age at financial year end?"}
    if re.search(r"non[- ]?resident|nri|not (?:a )?resident", s) or not re.search(
        r"\bresident\b", s
    ):
        return {"ask": "Confirm Indian resident status. Only residents supported."}
    if re.search(r"\bor\b|monthly|per month|/month|maybe|approx|crore|per week", s):
        return {"ask": "Confirm one exact annual amount per field in INR."}
    if "no other deductions" in s:
        x = dict(age=int(ages.pop()), salary=nums.pop())
        for field, label in {
            "basic": "basic",
            "hra": "hra",
            "rent": "rent",
            "c80": "80c",
            "nps": "nps",
            "health": "health insurance",
            "parents": "parents insurance",
            "interest": "home loan interest",
        }.items():
            if not re.search(r"\b" + label + r"\b", s):
                continue
            m = re.findall(
                r"\b"
                + label
                + r"\s*(?:is|of|=|:)?\s*₹?\s*(\d+(?:\.\d+)?)\s*(lakhs?|lacs?|k)?",
                s,
            )
            if len(m) != 1:
                return {"ask": "Confirm annual amount for " + label}
            a, u = m[0]
            x[field] = int(D(a) * ({"": 1, "k": 1000}.get(u, 100000)))
        if len(x) == 2:
            return {"ask": "What deductions are you claiming?"}
        if any(k in x for k in ["rent", "hra"]):
            if not {"rent", "basic", "hra"} <= x.keys() or not re.search(
                r"\bmetro\b", s
            ):
                return {
                    "ask": "Confirm annual rent, HRA, eligible basic and metro or non-metro status."
                }
            x["metro"] = not bool(re.search(r"non[- ]metro", s))
        for field, who in [("parents", "parent"), ("health", "spouse")]:
            if field in x:
                if "senior " + who not in s and "no " + who not in s:
                    return {"ask": "Clarify senior status for " + who}
                x["senior_" + who] = (
                    "senior " + who in s and "non-senior " + who not in s
                )
        if x.get("basic", 0) + x.get("hra", 0) > x["salary"]:
            return {"ask": "Basic plus HRA exceeds salary. Confirm annual amounts."}
        return x
    if "no deductions" not in s or re.search(
        r"rent|hra|80c|80d|loan|nps|insurance|monthly|but|except", s
    ):
        return {
            "ask": "Confirm annual salary and itemise HRA, rent, basic, metro status, 80C, NPS, insurance, senior dependants and loan interest."
        }
    return dict(age=int(ages.pop()), salary=nums.pop())


def parse(text):
    """Only release a profile if every amount is accounted for."""
    s = text.lower().replace("inr ", "₹").replace("rs. ", "₹")
    if re.search(
        r"unknown|uncertain|not sure|unsure|not resident|not an? (?:indian )?resident|not stated|forgot|possibly|not confirmed|not sure|undecided|unconfirmed|\?|\bmaybe\b",
        s,
    ):
        return {
            "ask": "Please confirm exact annual salary, residency and each uncertain claim."
        }
    if re.search(r"\b80d\b", s):
        return {
            "ask": "Split 80D into health insurance and parents insurance. Confirm senior status for each group."
        }
    if re.search(r"\b(?:per month|monthly|mahina|pm|p\.m\.|per week)\b|/mo", s):
        return {
            "ask": "What is your annual gross salary, and what are the annual totals for each claim?"
        }
    if re.search(
        r"\b(?:except|but|excluding|plus|additional|extra|other income|other claims|not claiming|not eligible|after tax|million|thousand|hundred)\b",
        s,
    ):
        return {
            "ask": "Please confirm one annual salary and list each eligible annual deduction separately in INR."
        }
    if "no deductions" in s and re.search(
        r"\b(?:basic|interest|claim|premium|deduct|investment|pf|lic|elss)\b", s
    ):
        return {
            "ask": "Are you claiming any deductions? Please resolve the conflicting details."
        }
    if re.search(r"\b(?:senior parent|senior spouse)\b", s) and re.search(
        r"\b(?:not|no) senior", s
    ):
        return {
            "ask": "Please specify senior or non-senior separately for parents and spouse."
        }
    x = _extract(s)
    if "ask" in x:
        return x
    amounts = re.findall(
        r"(?<![\w.])\d+(?:\.\d+)?(?!\d)", re.sub(r"(?<=\d),(?=\d)|\b80c\b", "", s)
    )
    count = sum(type(v) is int for v in x.values())
    if len(amounts) != count or re.search(r"\d\.\d+\s*(?!\s)(?!lpa|lac|lakh|k)\b", s):
        return {
            "ask": "I found an unmatched amount. Label each number once, using whole rupees or lakh units."
        }
    return x
