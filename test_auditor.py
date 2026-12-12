import copy
from decimal import Decimal
import json
import unittest

from auditor import ROOT, Profile, Rule, evaluate, load_bundle, validate_rule


class AuditorTests(unittest.TestCase):
    def setUp(self):
        self.bundle, self.pages = load_bundle()

    def test_labeled_scenarios(self):
        cases = json.loads((ROOT / "data" / "cases.json").read_text(encoding="utf-8"))
        for drive, branch, year, cgpa, backlogs, expected in cases:
            with self.subTest(drive=drive, branch=branch, cgpa=cgpa):
                result = evaluate(Profile(branch, year, Decimal(cgpa), backlogs),
                                  self.bundle["drives"][drive], self.pages)
                self.assertEqual(expected, result["verdict"])

    def test_amendment_preserves_original_citation(self):
        result = evaluate(Profile("CSE", 2026, Decimal("7.2"), 0),
                          self.bundle["drives"]["Orchid"], self.pages)
        check = next(row for row in result["checks"] if row["field"] == "cgpa")
        self.assertEqual("Orchid amendment", check["evidence"][0]["source"])
        self.assertEqual(2, check["superseded"][0]["page"])

    def test_invalid_evidence_is_rejected(self):
        with self.assertRaises(ValueError):
            validate_rule(Rule("cgpa", 9, "Orchid amendment", 1, "Minimum CGPA is 9."), self.pages)

    def test_out_of_scope_evidence_is_rejected(self):
        drive = copy.deepcopy(self.bundle["drives"]["Maple"])
        drive["rules"].append(self.bundle["drives"]["Orchid"]["rules"][0])
        with self.assertRaises(ValueError):
            evaluate(Profile("CSE", 2026, Decimal("7.2"), 0), drive, self.pages)

    def test_invalid_cgpa_is_rejected(self):
        for value in ("NaN", "Infinity", "10.1", "-0.1"):
            with self.subTest(value=value), self.assertRaises(ValueError):
                Profile("CSE", 2026, Decimal(value), 0)

    def test_preferred_cgpa_is_strict_and_does_not_gate_eligibility(self):
        bundle, pages = load_bundle(ROOT / "data" / "public_notices.json")
        drive = bundle["drives"]["Keeline"]
        for cgpa, expected in (("7.99", "unmet"), ("8.00", "unmet"), ("8.01", "met")):
            with self.subTest(cgpa=cgpa):
                result = evaluate(Profile("ECE", 2026, Decimal(cgpa), 0), drive, pages)
                self.assertEqual("Needs review", result["verdict"])
                self.assertEqual(expected, result["preferences"][0]["status"])
                self.assertEqual("Preferred CGPA: Above 8",
                                 result["preferences"][0]["evidence"][0]["quote"])
                self.assertEqual("review", next(
                    check["status"] for check in result["checks"] if check["field"] == "cgpa"))

    def test_public_notice_scenarios(self):
        bundle, pages = load_bundle(ROOT / "data" / "public_notices.json")
        cases = json.loads((ROOT / "data" / "public_cases.json").read_text(encoding="utf-8"))
        for drive, branch, year, cgpa, backlogs, expected in cases:
            with self.subTest(drive=drive, branch=branch, cgpa=cgpa):
                result = evaluate(Profile(branch, year, Decimal(cgpa), backlogs),
                                  bundle["drives"][drive], pages)
                self.assertEqual(expected, result["verdict"])


if __name__ == "__main__":
    unittest.main()

