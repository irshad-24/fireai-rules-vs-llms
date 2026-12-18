import unittest
from .quality import prepare, hybrid, inject, names
from .review import normalize


class QualityReview(unittest.TestCase):
    def test_simultaneous_issues(self):
        t, b = prepare(False)
        b.loc[0, "descriptor"] = None
        b.loc[0, "resolution_description"] = "Contact person@example.invalid"
        b.loc[1, "resolution_description"] = None
        b.loc[1, "descriptor"] = "Call 212-555-0101"
        flags = hybrid(b, t)
        self.assertTrue(flags.loc[[0, 1], "pii"].all())
        self.assertFalse(flags.isna().any().any())

    def test_response(self):
        for invalid in [[True], [-1], [20], {"bad": []}]:
            with self.assertRaises(ValueError):
                normalize(invalid, 20)

    def test_contract(self):
        t, b = prepare(False)
        for i in [0, 1]:
            d, y = inject(b, i)
            flags = hybrid(d, t)
            self.assertTrue(flags[names[i]].all())
            self.assertEqual(len(flags.columns), i + 1)
