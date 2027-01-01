"""Pure-function tests for the two recommendation engines (no database)."""

from __future__ import annotations

from app.engines import eligibility, programme_ranking
from app.engines.peer_matching import (
    Candidate,
    PeerWeights,
    level_fit,
    one_way,
    rank,
    reciprocal,
)


def student(pid: str, teaches: dict[str, str], learns: dict[str, str], **extra) -> Candidate:
    return Candidate(
        id=pid,
        name=pid.title(),
        teaches=teaches,
        learns=learns,
        subjects_offered=len(teaches) + len(learns),
        **extra,
    )


def test_reciprocal_rewards_two_way_exchange():
    me = student("me", {"Python Programming": "advanced"}, {"Data Structures": "beginner"})
    peer = student("peer", {"Data Structures": "advanced"}, {"Python Programming": "beginner"})
    one_sided = student("solo", {"Physics": "advanced"}, {})

    mutual_score, forward, reverse = reciprocal(me, peer)
    solo_score, _, _ = reciprocal(me, one_sided)

    assert forward["subjectsCovered"] == ["Data Structures"]
    assert reverse["subjectsCovered"] == ["Python Programming"]
    assert mutual_score > solo_score
    assert mutual_score == reciprocal(peer, me)[0], "the score must be symmetric"


def test_one_sided_pairs_keep_their_ordering():
    me = student("me", {}, {"Data Structures": "beginner", "Databases": "beginner"})
    strong = student("strong", {"Data Structures": "advanced", "Databases": "advanced"}, {})
    weak = student("weak", {"Data Structures": "advanced"}, {})

    strong_score = reciprocal(me, strong)[0]
    weak_score = reciprocal(me, weak)[0]

    assert 0 < weak_score < strong_score < 1.0


def test_level_fit_prefers_a_teacher_two_levels_ahead():
    assert level_fit("beginner", "advanced") == 1.0
    assert level_fit("beginner", "intermediate") == 0.85
    assert level_fit("intermediate", "intermediate") < 0.5
    assert level_fit("advanced", "beginner") < 0


def test_one_way_uses_availability_and_language_weights():
    me = student("me", {}, {"Databases": "beginner"}, availability=["Weekday evenings"], language="English")
    peer = student(
        "peer",
        {"Databases": "advanced"},
        {},
        availability=["Weekday evenings"],
        language="English",
    )
    score, factors = one_way(me, peer)
    weights = PeerWeights()
    expected = (
        weights.subject_coverage
        + weights.level_fit * 1.0
        + weights.availability
        + weights.language
    )
    assert factors["sameLanguage"] is True
    assert factors["availability"] == 1.0
    assert round(score, 6) == round(expected, 6)


def test_rank_orders_mutual_first_and_explains_every_row():
    me = student("me", {"Python Programming": "advanced"}, {"Data Structures": "beginner"})
    mutual = student("mutual", {"Data Structures": "advanced"}, {"Python Programming": "beginner"})
    one_way = student("oneway", {"Accounting": "advanced"}, {"Python Programming": "beginner"})

    results = rank(me, [one_way, mutual], k=5)

    assert [row["peerId"] for row in results] == ["mutual", "oneway"]
    assert results[0]["mutual"] is True
    assert results[0]["reasons"]
    assert "Data Structures" in results[0]["teachesWhatIWant"]


def test_rank_skips_self_blocked_and_empty_profiles():
    me = student("me", {}, {"Data Structures": "beginner"})
    peer = student("peer", {"Data Structures": "advanced"}, {})
    empty = student("empty", {}, {})

    ids = [row["peerId"] for row in rank(me, [me, peer, empty], k=5, exclude={"peer"})]
    assert ids == []

    searched = [row["peerId"] for row in rank(me, [me, peer, empty], k=5, include_unmatched=True)]
    assert searched == ["peer", "empty"]


def test_cold_start_keeps_sparse_profiles_visible():
    # A student who has listed what they want to learn but nothing they can
    # teach is the cold-start case the API reports as `coldStart`.
    beginner = student("beginner", {}, {"Physics": "beginner"})
    sparse = student("sparse", {"Physics": "advanced"}, {})
    full = student("full", {"Physics": "advanced"}, {"Chemistry": "beginner"})

    results = rank(beginner, [sparse, full], k=2)
    ids = [row["peerId"] for row in results]
    assert "sparse" in ids, "a new account must still be reachable"


def academic(**overrides) -> dict:
    base = {
        "qualification": "Higher Secondary Certificate (10+2)",
        "stream": "Science & Mathematics",
        "marks": "78",
        "subjects": "Mathematics, Physics, Chemistry, Computer Science",
        "exam": "",
    }
    return base | overrides


def test_eligibility_is_eligible_when_requirements_are_met():
    verdict = eligibility.evaluate(
        academic(),
        {
            "qualification": ["higher_secondary"],
            "min_marks": 50,
        },
    ).to_dict()
    assert verdict["status"] == eligibility.ELIGIBLE
    assert verdict["missing"] == []


def test_eligibility_distinguishes_ineligible_from_unknown():
    criteria = {
        "qualification": ["higher_secondary"],
        "subjects_all": ["Mathematics", "Book-Keeping and Accountancy"],
        "min_marks": 50,
    }
    failed = eligibility.evaluate(academic(), criteria).to_dict()
    assert failed["status"] == eligibility.INELIGIBLE
    detail = next(r["detail"] for r in failed["requirements"] if r["key"] == "subjects_all")
    assert "Book-Keeping and Accountancy" in detail

    unknown = eligibility.evaluate(academic(qualification="", subjects=""), criteria).to_dict()
    assert unknown["status"] == eligibility.UNKNOWN
    assert set(unknown["missing"]) == {"qualification", "subjects"}


def test_eligibility_handles_marks_threshold_and_entrance_exam():
    low = eligibility.evaluate(academic(marks="40"), {"min_marks": 50}).to_dict()
    assert low["status"] == eligibility.INELIGIBLE

    exam = eligibility.evaluate(academic(exam="KEAM"), {"exam": "KEAM"}).to_dict()
    assert exam["status"] == eligibility.ELIGIBLE

    no_exam = eligibility.evaluate(academic(exam=""), {"exam": "KEAM"}).to_dict()
    assert no_exam["status"] == eligibility.UNKNOWN


def test_eligibility_accepts_typographic_apostrophes():
    # The profile form sends a curly apostrophe; the rule table uses ASCII.
    assert eligibility.qualification_key("Bachelor\u2019s degree") == "bachelors"
    verdict = eligibility.evaluate(
        academic(qualification="Bachelor\u2019s degree"), {"qualification": ["bachelors"]}
    ).to_dict()
    assert verdict["status"] == eligibility.ELIGIBLE


def test_eligibility_matches_exam_names_on_whole_tokens():
    # `SCAT` must not satisfy a `CAT` requirement.
    scat = eligibility.evaluate(academic(exam="SCAT 2024"), {"exam": "CAT"}).to_dict()
    assert scat["status"] == eligibility.INELIGIBLE
    cat = eligibility.evaluate(academic(exam="CAT 2024"), {"exam": "CAT"}).to_dict()
    assert cat["status"] == eligibility.ELIGIBLE


def test_unmodelled_conditions_never_report_eligible():
    criteria = {"min_marks": 40, "unmodelled": ["the 17-year minimum age"]}
    verdict = eligibility.evaluate_programme(academic(marks="80"), criteria)
    assert verdict["status"] == eligibility.UNKNOWN
    assert "17-year minimum age" in verdict["reason"]


def test_unmodelled_alternatives_block_a_rejection():
    # The published rule may admit the student through a route this checker
    # cannot test, so a modelled failure alone cannot justify "Ineligible".
    criteria = {"min_marks": 90, "unmodelled": ["the B.Com or BBA route"]}
    verdict = eligibility.evaluate_programme(academic(marks="60"), criteria)
    assert verdict["status"] == eligibility.UNKNOWN
    assert "cannot be confirmed" in verdict["reason"]


def test_pretty_recases_subject_names_for_display():
    assert eligibility.pretty("book-keeping and accountancy") == "Book-Keeping and Accountancy"
    assert eligibility.pretty("computer science") == "Computer Science"


def test_affordability_compares_fees_on_a_yearly_basis():
    academic = {"budget": 60000}
    per_year = {"feeAmount": 50000, "feePeriod": "per year"}
    per_semester = {"feeAmount": 50000, "feePeriod": "per semester"}
    whole_course = {"feeAmount": 200000, "feePeriod": "one-time", "durationMonths": 48}

    assert programme_ranking.affordability(academic, per_year)[0] == 1.0
    assert programme_ranking.affordability(academic, per_semester)[0] == 0.33, "₹1,00,000 a year"
    assert programme_ranking.annual_fee(whole_course) == 50000
    assert programme_ranking.affordability(academic, whole_course)[0] == 1.0


def test_affordability_reports_unknown_fees_without_penalising():
    academic = {"budget": 60000}
    score, reason = programme_ranking.affordability(academic, {"feeAmount": None})
    assert score == 0.5
    assert "not published" in reason
