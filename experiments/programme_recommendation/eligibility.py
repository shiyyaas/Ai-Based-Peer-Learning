"""Three-valued eligibility checking for higher-education programmes.

The point of this module is to never turn "we do not know" into "yes" or "no".
Every rule returns one of ELIGIBLE / INELIGIBLE / UNKNOWN together with a
human-readable reason, so the UI can show *why* and list what is missing.
"""

from __future__ import annotations

from dataclasses import dataclass, field

ELIGIBLE = "eligible"
INELIGIBLE = "ineligible"
UNKNOWN = "unknown"


@dataclass
class RuleResult:
    rule: str
    verdict: str
    reason: str


@dataclass
class Verdict:
    programme_id: str
    status: str
    rules: list[RuleResult] = field(default_factory=list)
    missing_information: list[str] = field(default_factory=list)

    def to_dict(self) -> dict:
        return {
            "programme_id": self.programme_id,
            "status": self.status,
            "rules": [r.__dict__ for r in self.rules],
            "missing_information": self.missing_information,
        }


def _normalise(value: str) -> str:
    return " ".join(value.lower().replace(".", " ").split())


def check_eligibility(student: dict, programme: dict) -> Verdict:
    rules: list[RuleResult] = []
    missing: list[str] = []
    eligibility = programme["eligibility"]

    stream_required = eligibility.get("stream_any")
    if stream_required:
        student_stream = (student.get("plus_two_stream") or "").strip().lower()
        if not student_stream or student_stream == "unknown":
            rules.append(RuleResult("stream", UNKNOWN, "Your Plus Two stream is not recorded."))
            missing.append("plus_two_stream")
        elif student_stream in [s.lower() for s in stream_required]:
            rules.append(RuleResult(
                "stream", ELIGIBLE, f"Your {student_stream} stream satisfies this requirement."
            ))
        else:
            rules.append(RuleResult(
                "stream", INELIGIBLE,
                f"Requires {', '.join(stream_required)} stream; you recorded {student_stream}.",
            ))

    subjects_required = eligibility.get("subjects_required_any")
    if subjects_required:
        student_subjects = {_normalise(s) for s in student.get("plus_two_subjects", [])}
        if not student_subjects:
            rules.append(RuleResult("subjects", UNKNOWN, "Your Plus Two subjects are not recorded."))
            missing.append("plus_two_subjects")
        else:
            required = {_normalise(s) for s in subjects_required}
            overlap = sorted(student_subjects & required)
            if overlap:
                rules.append(RuleResult(
                    "subjects", ELIGIBLE,
                    f"You have a required subject: {', '.join(o.title() for o in overlap[:3])}.",
                ))
            else:
                rules.append(RuleResult(
                    "subjects", INELIGIBLE,
                    "None of your Plus Two subjects is in the required list for this programme.",
                ))

    subjects_all = eligibility.get("subjects_required_all")
    if subjects_all:
        student_subjects = {_normalise(s) for s in student.get("plus_two_subjects", [])}
        if not student_subjects:
            rules.append(RuleResult("subjects_all", UNKNOWN, "Your Plus Two subjects are not recorded."))
            missing.append("plus_two_subjects")
        else:
            required = {_normalise(s) for s in subjects_all}
            lacking = sorted(required - student_subjects)
            if lacking:
                rules.append(RuleResult(
                    "subjects_all", INELIGIBLE,
                    f"Requires all of {', '.join(s.title() for s in subjects_all)}; "
                    f"missing {', '.join(s.title() for s in lacking)}.",
                ))
            else:
                rules.append(RuleResult(
                    "subjects_all", ELIGIBLE,
                    f"You have every required subject: {', '.join(s.title() for s in subjects_all)}.",
                ))

    min_marks = eligibility.get("min_marks_percent")
    if min_marks is not None:
        marks = student.get("plus_two_percent")
        if marks is None:
            rules.append(RuleResult("marks", UNKNOWN, "Your Plus Two percentage is not recorded."))
            missing.append("plus_two_percent")
        elif marks >= min_marks:
            rules.append(RuleResult(
                "marks", ELIGIBLE, f"Your {marks}% meets the {min_marks}% minimum."
            ))
        else:
            rules.append(RuleResult(
                "marks", INELIGIBLE, f"Requires at least {min_marks}%; you recorded {marks}%."
            ))

    exam = eligibility.get("entrance_exam")
    if exam:
        exams = student.get("entrance_exams") or {}
        if exam in exams:
            rules.append(RuleResult(
                "entrance_exam", ELIGIBLE,
                f"You recorded a {exam} result. This check does not predict whether the rank is high enough.",
            ))
        else:
            rules.append(RuleResult(
                "entrance_exam", UNKNOWN,
                f"This route needs a {exam} result, which is not recorded. Meeting the academic "
                "rules alone does not make admission likely.",
            ))
            missing.append(f"entrance_exams.{exam}")

    degree_required = eligibility.get("prerequisite_degree")
    if degree_required:
        completed = student.get("completed_degree")
        if not completed:
            rules.append(RuleResult(
                "prerequisite_degree", UNKNOWN,
                "This is a postgraduate programme; your completed degree is not recorded.",
            ))
            missing.append("completed_degree")
        else:
            rules.append(RuleResult(
                "prerequisite_degree", ELIGIBLE,
                f"You recorded a completed degree ({completed}). Verify the exact subject and CGPA clause.",
            ))

    if any(r.verdict == INELIGIBLE for r in rules):
        status = INELIGIBLE
    elif any(r.verdict == UNKNOWN for r in rules):
        status = UNKNOWN
    else:
        status = ELIGIBLE

    return Verdict(programme_id=programme["programme_id"], status=status,
                   rules=rules, missing_information=sorted(set(missing)))
