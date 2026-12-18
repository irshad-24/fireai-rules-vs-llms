import unittest
from .tax import solve, parse, policy


class TaxReview(unittest.TestCase):
    def test_ambiguous_amounts(self):
        from project_a.intake import read_profile

        for a in ["1,2,3", "2 cr", "1.2cr", "2 million", "2 USD"]:
            with self.subTest(a=a):
                self.assertIn(
                    "ask", read_profile(f"Resident age 35 salary {a} no deductions")
                )
        for a in ["12,50,000", "1,250,000"]:
            self.assertEqual(
                read_profile(f"Resident age 35 salary {a} no deductions")["salary"],
                1250000,
            )

    def test_parent_status(self):
        from project_a.intake import read_profile

        for label, flag in [
            ("non senior", False),
            ("non-senior", False),
            ("senior", True),
        ]:
            x = read_profile(
                f"Resident age 35 salary 15 lakh parents insurance 50000 {label} parent no other deductions"
            )
            self.assertIs(x["senior_parent"], flag)
        with self.assertRaises(ValueError):
            solve(dict(age=35, salary=1500000, parents=50000), 2024)

    def test_bad_schedule(self):
        with self.assertRaises(ValueError):
            solve(dict(salary=1700000, age=30), 2025, policy(2024))

    def test_year(self):
        with self.assertRaises(ValueError):
            solve(dict(salary=1200000, age=30), 2027)

    def test_ambiguous(self):
        for suffix in [
            "monthly",
            "salary 18 lakh",
            "age 28",
            "but rent 25k",
            "approx",
            "NRI",
            "business income",
            "bonus 20000",
            "per month",
            "instead 9 lakh",
        ]:
            with self.subTest(suffix=suffix):
                self.assertIn(
                    "ask",
                    parse("resident age 30 salary 12 lakh no deductions " + suffix),
                )

    def test_hinglish(self):
        self.assertEqual(
            parse("Meri umar 31 resident meri tankhwa 12.5 lakh koi deduction nahi"),
            dict(age=31, salary=1250000),
        )

    def test_components(self):
        self.assertIn(
            "ask",
            parse(
                "resident age 30 salary 10 lakh basic 9 lakh hra 3 lakh rent 1 lakh metro no other deductions"
            ),
        )

    def test_rebate(self):
        for year, limit in [(2024, 775000), (2025, 1275000)]:
            for delta, tax in [(0, 0), (10, 10)]:
                self.assertEqual(
                    solve(dict(age=30, salary=limit + delta), year)["new"]["288B"], tax
                )

    def test_approved_programs_against_oracle(self):
        from .cases import cases, expected
        from .program import bind
        from pathlib import Path
        import json

        programs = {}
        for year in (2024, 2025):
            files = list(Path("evidence/programs").glob(f"*/review_{year}.json"))
            self.assertEqual(len(files), 1)
            candidate = files[0].with_name(f"candidate_{year}.json")
            programs[year] = bind(year, json.loads(candidate.read_bytes()))
        counts = {2024: 0, 2025: 0}
        for year, x in cases():
            counts[year] += 1
            goal = [expected(x, year, new) for new in (False, True)]
            profile = {k: v for k, v in x.items() if k != "allowed"}
            for repeat in range(10):
                result = programs[year](profile)
                self.assertEqual(
                    [result[k]["288B"] for k in ("old", "new")],
                    goal,
                    (year, counts[year], repeat),
                )
        self.assertEqual(counts, {2024: 402, 2025: 402})
