import ast
from pathlib import Path
import unittest
from project_a.intake import read_profile as parse


class Language(unittest.TestCase):
    def test_descriptions(self):
        lines = (
            Path(__file__)
            .with_name("language_tests.txt")
            .read_text(encoding="utf8")
            .splitlines()
        )
        self.assertEqual(len(set(lines)), 50)
        for line in lines:
            target, text = line.split("|")
            with self.subTest(text=text):
                got = parse(text)
                if target == "?":
                    self.assertIn("ask", got)
                else:
                    age, salary, *claims = target.split()
                    expected = dict(age=int(age), salary=int(salary))
                    for claim in claims:
                        k, v = claim.split("=")
                        expected[k] = ast.literal_eval(v)
                    self.assertEqual(got, expected)
