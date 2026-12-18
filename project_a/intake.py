"""Local language normalization. Keep ambiguity visible and require explicit confirmation."""

import re
from decimal import Decimal
from .tax import parse

AMOUNT = r"(?:₹\s*)?\d+(?:\.\d+)?\s*(?:lakhs?|lacs?|lpa|k)?"


def read_profile(text):
    s = " ".join(text.lower().replace("’", "'").split())
    if not s:
        return {"ask": "Describe your salary, age and residency."}
    if len(s) > 1500 or re.search(r"\d{12,}", s):
        return {
            "ask": "Use a short anonymous example without account numbers, IDs or contact details."
        }
    # Reject unsupported units and malformed groupings before removing separators.
    for money in re.findall(r"\d+(?:,\d+)+", s):
        if not re.fullmatch(r"(?:\d{1,3}(?:,\d{3})+|\d{1,2}(?:,\d{2})+,\d{3})", money):
            return {"ask": "Please enter each amount in rupees without commas."}
    if re.search(
        r"\d\s*(?:cr|crores?|karod|karor|m|mn|million|billion|thousand|lacpa|lacs? per month)\b",
        s,
    ):
        return {
            "ask": "Please restate these amounts as annual INR in digits, without abbreviations."
        }
    if re.search(r"\b(?:usd|eur|gbp|dollars?|euros?)\b|[$€£]", s):
        return {"ask": "Confirm all amounts in annual Indian rupees."}
    s = re.sub(r"\bnon[ -]?senior\b", "non-senior", s)
    for who in ("parent", "spouse"):
        if re.search(r"\bnon-senior " + who, s) and re.search(
            r"(?<!non-)\bsenior " + who, s
        ):
            return {"ask": "Resolve the conflicting senior status for " + who + "."}
    s = re.sub(r"\bno other income\b", "", s)
    s = re.sub(r"(?<=\d),(?=\d)", "", s)
    s = re.sub(r"\b(?:inr|rs\.?)\s*(?=\d)", "₹", s)
    s = re.sub(r"\bi'm\b", "i am", s)
    s = re.sub(
        r"\b(?:i am |main )?(\d{1,3})\s*(?:years? old|yrs? old|saal ka(?: hoon)?|saal ki(?: hoon)?)\b",
        r"age \1",
        s,
    )
    s = re.sub(r"\b(?:meri )?umar\b", "age", s)
    s = re.sub(r"\b(?:my |meri )?(?:age|umar)\s+(?:is|hai)\s+", "age ", s)
    s = re.sub(
        r"\b(?:no other claims|koi aur deduction nahi|no other deductions?)\b",
        "no other deductions",
        s,
    )
    s = re.sub(
        r"\b(?:i have no deductions|i don't claim any deductions|no deductions?|koi deductions? nahi|no claims)\b",
        "no deductions",
        s,
    )
    s = re.sub(
        r"\b(?:my |meri )?(?:annual gross |gross annual |gross |annual )?(?:salary|tankhwa|tankhah)\s*(?:is|hai|of|:|=)?\s*",
        "salary ",
        s,
    )
    s = re.sub(
        r"\b(?:i earn|i make|i get paid|kamata hoon|kamati hoon)\s+", "salary ", s
    )
    s = re.sub(r"\b(?:section|sec\.?)\s*80\s*c\b", "80c", s)
    s = re.sub(r"\b(?:basic salary|basic pay)\b", "basic", s)
    s = re.sub(r"\b(?:under|in|towards)\s+(?:section )?80c\b", "under 80c", s)
    s = re.sub(
        r"("
        + AMOUNT
        + r")\s+(?:under|into|towards|in|for)\s+(80c|nps|rent|health insurance|parents insurance|home loan interest)\b",
        r"\2 \1",
        s,
    )
    s = re.sub(
        r"\b(80c|nps|rent|hra|basic|health insurance|parents insurance|home loan interest)\s*(?:is|of|:|=)\s*",
        r"\1 ",
        s,
    )
    s = re.sub(r"\b(\d+(?:\.\d+)?)\s*l\b", r"\1 lakh", s)
    if re.search(
        r"\b(?:net salary|take.home|ctc|after tax|approximately|approx|around|roughly|between|maybe|or|ya|unsure|not sure|either|bonus|variable pay|not a resident|not an indian resident|nri|non[- ]?resident)\b",
        s,
    ):
        return {
            "ask": "Confirm one exact gross salary and Indian resident status. Remove alternatives and exclude CTC, bonuses and take-home figures."
        }
    if re.search(r"\b80d\b", s):
        return {
            "ask": "Please replace 80D with separate annual amounts for health insurance and parents insurance. Include senior or non-senior status for each applicable group."
        }
    if re.search(
        r"\b(?:not|never|no)\s+(?:an?\s+)?(?:indian\s+)?(?:resident|senior|nps|hra|rent|80c)\b",
        s,
    ):
        return {
            "ask": "Remove negated claims and confirm your resident status and eligible amounts."
        }
    if re.search(
        r"\b(?:pf|ppf|elss|lic|donation|tuition|premium|80e|80g|tax saver|medical expenses)\b",
        s,
    ):
        return {
            "ask": "Please state eligible totals by supported category, e.g. 80C, NPS or health insurance. Remove unsupported claim labels."
        }
    if re.search(r"\b(?:salary|income|pay)\b", s) is None:
        s = re.sub(r"(?<![\w.])(\d+(?:\.\d+)?\s*lpa)\b", r"salary \1", s)
    if len(re.findall(r"\bsalary\s*₹?\s*\d", s)) > 1:
        return {
            "ask": "I found multiple salary figures. Please edit the description to keep just one."
        }
    if re.search(r"\b(?:monthly|per month|a month|mahina|per mahina|pm)\b|/month", s):
        return {
            "ask": "What are the annual totals? Replace monthly amounts with confirmed full-year figures, including any partial months."
        }
    if "no deductions" in s and re.search(
        r"\b(?:80c|nps|rent|hra|insurance|interest)\b", s
    ):
        return {
            "ask": "You listed a claim and also said no deductions. Remove the claim or confirm no other deductions."
        }
    if re.search(r"\b(?:rent|hra|basic)\b", s) and "metro" not in s:
        return {
            "ask": "For HRA, include annual basic, HRA received, rent and explicit metro or non-metro status."
        }
    if not re.search(r"\b(?:age[d]?\s*|i am )\d{1,3}\b", s):
        return {
            "ask": "What is your age at year end? Add “age 32” using your actual age."
        }
    if not re.search(r"\bresident\b", s):
        return {
            "ask": "Are you an Indian resident? Add “resident” only if true. This demo supports residents only."
        }
    if "no deductions" not in s and "no other deductions" not in s:
        return {
            "ask": "Are there any other deductions? Add the missing claims, then “no other deductions”, or “no deductions” if none."
        }
    s = re.sub(
        r"\b(?:which regime is better|how much tax do i owe|which is better)\s*\??$",
        "",
        s,
    ).strip()
    s = re.sub(r"\b(\d+(?:\.\d+)?)\s*(lakhs?|lacs?|lpa|k)\b", r"\1 \2", s)
    if re.search(r"\d+\.\d+(?![\d])(?!(?:\s*(?:lakhs?|lacs?|lpa|k)\b))", s):
        return {"ask": "Please express amounts in whole rupees."}
    for number, unit in re.findall(r"(\d+\.\d+)\s*(lakhs?|lacs?|lpa|k)\b", s):
        if Decimal(number) * (1000 if unit == "k" else 100000) % 1:
            return {"ask": "Please express amounts in whole rupees."}
    return parse(s)
