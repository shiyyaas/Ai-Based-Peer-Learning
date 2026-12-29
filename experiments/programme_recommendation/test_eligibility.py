"""Unit tests for the eligibility engine and ranking (python3 -m unittest)."""

import json
import unittest
from pathlib import Path

from eligibility import ELIGIBLE, INELIGIBLE, UNKNOWN, check_eligibility
from rank import content_only_baseline, recommend, score_programme

HERE = Path(__file__).parent
CATALOGUE = json.loads((HERE / "catalogue.json").read_text())["programmes"]
BY_ID = {p["programme_id"]: p for p in CATALOGUE}


def student(**kw):
    base = {
        "plus_two_stream": "science",
        "plus_two_subjects": ["Mathematics", "Physics", "Chemistry"],
        "plus_two_percent": 70,
        "district": "Kottayam",
        "annual_budget_inr": 50000,
        "target_level": "UG",
        "interest_tags": ["computing"],
    }
    base.update(kw)
    return base


class EligibilityTests(unittest.TestCase):
    def test_missing_information_yields_unknown_not_eligible(self):
        verdict = check_eligibility(student(plus_two_subjects=[]), BY_ID["P-BCA-01"])
        self.assertEqual(verdict.status, UNKNOWN)
        self.assertIn("plus_two_subjects", verdict.missing_information)

    def test_ineligible_dominates_unknown(self):
        verdict = check_eligibility(
            student(plus_two_stream="arts", plus_two_percent=None), BY_ID["P-BSCS-01"]
        )
        self.assertEqual(verdict.status, INELIGIBLE)

    def test_marks_threshold(self):
        programme = BY_ID["P-IMCA-01"]
        self.assertEqual(check_eligibility(student(plus_two_percent=44), programme).status, INELIGIBLE)
        self.assertEqual(check_eligibility(student(plus_two_percent=45), programme).status, ELIGIBLE)
        self.assertEqual(check_eligibility(student(plus_two_percent=None), programme).status, UNKNOWN)

    def test_all_of_subjects_required_for_btech(self):
        programme = BY_ID["P-BTECH-01"]
        no_physics = student(plus_two_subjects=["Mathematics", "Chemistry", "Computer Science"])
        self.assertEqual(check_eligibility(no_physics, programme).status, INELIGIBLE)
        full = student(entrance_exams={"KEAM": 1000})
        self.assertEqual(check_eligibility(full, programme).status, ELIGIBLE)

    def test_entrance_exam_absence_is_unknown_and_says_so(self):
        verdict = check_eligibility(student(), BY_ID["P-BTECH-01"])
        self.assertEqual(verdict.status, UNKNOWN)
        reasons = " ".join(r.reason for r in verdict.rules)
        self.assertIn("does not make admission likely", reasons.lower())

    def test_programme_without_conditions_is_eligible_for_everyone(self):
        verdict = check_eligibility(student(plus_two_stream="unknown", plus_two_subjects=[]),
                                    BY_ID["P-BSCE-01"])
        self.assertEqual(verdict.status, ELIGIBLE)

    def test_subject_matching_ignores_case_and_punctuation(self):
        s = student(plus_two_subjects=["mathematics."])
        self.assertEqual(check_eligibility(s, BY_ID["P-BCA-01"]).status, ELIGIBLE)


class RankingTests(unittest.TestCase):
    def test_only_eligible_programmes_are_recommended(self):
        s = student(plus_two_stream="arts", plus_two_subjects=["History", "English"])
        statuses = {p["programme_id"]: check_eligibility(s, p).status for p in CATALOGUE}
        rec = recommend(s, CATALOGUE, statuses)
        for item in rec["recommendations"]:
            self.assertEqual(statuses[item["programme_id"]], ELIGIBLE)
        self.assertGreater(rec["excluded_count"], 0)

    def test_explanations_and_no_admission_prediction(self):
        s = student()
        statuses = {p["programme_id"]: check_eligibility(s, p).status for p in CATALOGUE}
        rec = recommend(s, CATALOGUE, statuses)
        for item in rec["recommendations"]:
            self.assertEqual(item["admission_likelihood"], "not_predicted")
            self.assertGreaterEqual(len(item["why"]), 3)
            self.assertTrue(item["source"]["rule"])

    def test_budget_affects_score(self):
        programme = BY_ID["P-BCA-02"]
        rich = score_programme(student(annual_budget_inr=100000), programme)
        poor = score_programme(student(annual_budget_inr=10000), programme)
        self.assertGreater(rich["score"], poor["score"])

    def test_baseline_can_violate_constraints(self):
        """The eligibility-blind baseline is expected to surface ineligible items."""
        s = student(plus_two_stream="arts", plus_two_subjects=["History", "English"],
                    interest_tags=["computing"])
        statuses = {p["programme_id"]: check_eligibility(s, p).status for p in CATALOGUE}
        ineligible = {pid for pid, st in statuses.items() if st == INELIGIBLE}
        baseline = content_only_baseline(s, CATALOGUE, k=5)
        self.assertTrue(any(row["programme_id"] in ineligible for row in baseline))


if __name__ == "__main__":
    unittest.main(verbosity=2)
