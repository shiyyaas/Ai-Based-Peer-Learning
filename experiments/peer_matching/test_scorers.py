"""Unit tests for the peer-matching experiment (run: python3 -m unittest)."""

import unittest

from generate_cohort import availability_overlap, build_cohort, build_labels, role_fit
from scorers import (
    ExactSubjectCount,
    ReciprocalSoft,
    ReciprocalSoftExposure,
    ReciprocalStrictExchange,
    TfidfCosine,
    _one_way_learner_score,
)


def profile(**kw):
    base = {
        "student_id": "X",
        "year": 1,
        "teaches": [],
        "teach_level": {},
        "learns": [],
        "learn_level": {},
        "availability": ["mon_eve"],
        "mode": "either",
        "language": "english",
        "profile_completeness": "complete",
    }
    base.update(kw)
    return base


class HelperTests(unittest.TestCase):
    def test_availability_overlap(self):
        self.assertEqual(availability_overlap(["a"], ["b"]), 0.0)
        self.assertEqual(availability_overlap(["a", "b"], ["b"]), 1.0)
        self.assertAlmostEqual(availability_overlap(["a", "b"], ["b", "c"]), 0.5)
        self.assertEqual(availability_overlap([], ["b"]), 0.0)

    def test_role_fit_ordering(self):
        self.assertGreater(role_fit("beginner", "advanced"), role_fit("beginner", "intermediate"))
        self.assertGreater(role_fit("beginner", "intermediate"), role_fit("advanced", "beginner"))


class ScoringTests(unittest.TestCase):
    def setUp(self):
        self.learner = profile(
            learns=["Python Programming"],
            learn_level={"Python Programming": "beginner"},
            teaches=["Financial Accounting"],
            teach_level={"Financial Accounting": "advanced"},
        )
        self.teacher = profile(
            student_id="T",
            teaches=["Python Programming"],
            teach_level={"Python Programming": "advanced"},
            learns=["Financial Accounting"],
            learn_level={"Financial Accounting": "beginner"},
        )

    def test_one_way_score_zero_when_subject_missing(self):
        other = profile(student_id="O", teaches=["Chemistry"], teach_level={"Chemistry": "advanced"})
        score, factors = _one_way_learner_score(self.learner, other)
        self.assertEqual(score, 0.0)
        self.assertIn("reason", factors)

    def test_strict_exchange_requires_mutual_subject_and_availability(self):
        strict = ReciprocalStrictExchange()
        self.assertGreater(strict._pair(self.learner, self.teacher), 0.0)
        teacher_no_slot = dict(self.teacher, availability=["sun_eve"])
        self.assertEqual(strict._pair(self.learner, teacher_no_slot), 0.0)

    def test_soft_score_survives_one_sided_pair(self):
        one_sided = profile(
            student_id="T2",
            teaches=["Python Programming"],
            teach_level={"Python Programming": "advanced"},
        )
        back, _ = _one_way_learner_score(one_sided, self.learner)
        self.assertEqual(back, 0.0)
        self.assertGreater(ReciprocalSoft()._pair(self.learner, one_sided), 0.0)

    def test_exposure_reserves_a_slot_for_new_profiles(self):
        new_user = profile(
            student_id="N",
            learns=["Python Programming"],
            learn_level={"Python Programming": "beginner"},
            availability=[],
            profile_completeness="new",
        )
        candidates = [self.teacher, new_user]
        ranked = ReciprocalSoftExposure(explore_slots=1).rank(self.learner, candidates, k=2)
        self.assertIn(1, [i for i, _ in ranked])

    def test_subject_overlap_counts_direction(self):
        backwards = profile(
            student_id="B",
            teaches=["Financial Accounting"],
            teach_level={"Financial Accounting": "advanced"},
        )
        ranked = ExactSubjectCount().rank(self.learner, [backwards, self.teacher], k=1)
        self.assertEqual(ranked[0][0], 1)

    def test_tfidf_ranks_related_profile_higher(self):
        unrelated = profile(
            student_id="U",
            teaches=["Hindi"],
            teach_level={"Hindi": "advanced"},
            learns=["Digital Media"],
            learn_level={"Digital Media": "beginner"},
        )
        scorer = TfidfCosine().fit([self.teacher, unrelated])
        ranked = scorer.rank(self.learner, [self.teacher, unrelated], k=2)
        self.assertEqual(ranked[0][0], 0)


class GeneratorTests(unittest.TestCase):
    def test_cohort_and_labels_are_deterministic(self):
        a = build_cohort(40)
        b = build_cohort(40)
        self.assertEqual([s.student_id for s in a], [s.student_id for s in b])
        self.assertEqual(a[0].teaches, b[0].teaches)
        la = build_labels(a)
        lb = build_labels(b)
        self.assertEqual(la[(0, 1)], lb[(0, 1)])

    def test_probabilities_in_range(self):
        cohort = build_cohort(20)
        labels = build_labels(cohort)
        for value in labels.values():
            self.assertGreaterEqual(value["expected"], 0.0)
            self.assertLessEqual(value["expected"], 1.0)
            self.assertIn(value["accepted"], (0, 1))


class DeterminismTests(unittest.TestCase):
    def test_evaluation_is_reproducible(self):
        from evaluate import evaluate
        from scorers import build_scorers

        students = build_cohort(60)
        labels = build_labels(students)
        first = evaluate(build_scorers(), students, labels, k=3)
        second = evaluate(build_scorers(), students, labels, k=3)
        for scorer_name, metrics in first.items():
            for metric, value in metrics.items():
                if metric in ("seconds_total", "ms_per_query"):
                    continue
                self.assertEqual(value, second[scorer_name][metric],
                                 f"{scorer_name}.{metric} is not reproducible")


if __name__ == "__main__":
    unittest.main(verbosity=2)
