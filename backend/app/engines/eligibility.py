"""Three-valued eligibility evaluation.

Ported from ``experiments/programme_recommendation/eligibility.py`` (study R06,
100% verdict accuracy on the 96-cell rule grid). The rule body is the JSONB
`criteria` stored with each programme:

    qualification  list of accepted qualification keys        any of
    stream_any     list of stream keys                        any of
    subjects_all   list of subject names                      all of
    subjects_any   list of groups, one subject from each      any per group
    min_marks      percentage                                 at least
    exam           {"name": ..., "min_score": ..., "min_rank": ...}

The important rule is that "we do not know" is never turned into "yes" or "no".
A known failure always wins; otherwise missing student data yields
`Needs information` and names the missing field.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field

ELIGIBLE = "Eligible"
INELIGIBLE = "Ineligible"
UNKNOWN = "Needs information"

QUALIFICATION_KEYS = {
    "higher secondary certificate (10+2)": "higher_secondary",
    "higher_secondary": "higher_secondary",
    "a-levels / upper secondary": "a_levels",
    "a_levels": "a_levels",
    "international baccalaureate": "ib",
    "ib": "ib",
    "btec level 3": "btec",
    "btec": "btec",
    "bachelor's degree": "bachelors",
    "bachelors": "bachelors",
}

STREAM_KEYS = {
    "science & mathematics": "science",
    "science": "science",
    "commerce & economics": "commerce",
    "commerce": "commerce",
    "humanities & arts": "humanities",
    "humanities": "humanities",
}


_APOSTROPHES = str.maketrans({"\u2019": "'", "\u2018": "'", "\u02bc": "'", "`": "'"})


def normalise(value: str) -> str:
    return " ".join(value.translate(_APOSTROPHES).lower().replace(".", " ").split())


_SMALL_WORDS = {"and", "of", "for", "the", "in", "to", "with", "a", "an"}


def pretty(value: str) -> str:
    """Re-case a normalised subject name for display, keeping `and`/`of` lowercase."""
    words = []
    for index, word in enumerate(value.split()):
        if "-" in word:
            words.append("-".join(part.capitalize() for part in word.split("-")))
        elif index and word in _SMALL_WORDS:
            words.append(word)
        else:
            words.append(word.capitalize())
    return " ".join(words)


def _mentions(haystack: str, needle: str) -> bool:
    """Whole-token match, so `SCAT` never satisfies a `CAT` requirement."""
    tokens = re.split(r"[^a-z0-9]+", haystack)
    wanted = re.split(r"[^a-z0-9]+", needle)
    wanted = [token for token in wanted if token]
    if not wanted:
        return False
    for index in range(len(tokens) - len(wanted) + 1):
        if tokens[index:index + len(wanted)] == wanted:
            return True
    return False


def qualification_key(value: str) -> str | None:
    return QUALIFICATION_KEYS.get(normalise(value))


def stream_key(value: str) -> str | None:
    return STREAM_KEYS.get(normalise(value))


@dataclass
class Requirement:
    key: str
    label: str
    status: str
    detail: str

    def to_dict(self) -> dict:
        return {"key": self.key, "label": self.label, "status": self.status, "detail": self.detail}


@dataclass
class Verdict:
    status: str = ELIGIBLE
    requirements: list[Requirement] = field(default_factory=list)
    missing: list[str] = field(default_factory=list)

    def add(self, requirement: Requirement) -> None:
        self.requirements.append(requirement)
        if requirement.status == INELIGIBLE:
            self.status = INELIGIBLE
        elif requirement.status == UNKNOWN and self.status != INELIGIBLE:
            self.status = UNKNOWN

    def to_dict(self) -> dict:
        met = [r.label for r in self.requirements if r.status == ELIGIBLE]
        failed = [r.label for r in self.requirements if r.status == INELIGIBLE]
        unknown = [r.label for r in self.requirements if r.status == UNKNOWN]
        if self.status == INELIGIBLE:
            reason = "Requirements not met: " + ", ".join(failed) + "."
        elif self.status == UNKNOWN:
            reason = "Not enough information to decide: " + ", ".join(unknown) + "."
        else:
            reason = "Meets the published requirements: " + ", ".join(met) + "."
        return {
            "status": self.status,
            "reason": reason,
            "requirements": [r.to_dict() for r in self.requirements],
            "missing": self.missing,
            "met": met,
            "unmet": failed,
            "unknown": unknown,
        }


def student_subjects(academic: dict) -> list[str]:
    raw = academic.get("subjects") or ""
    return [normalise(part) for part in raw.split(",") if part.strip()]


def evaluate(student: dict, criteria: dict) -> Verdict:
    """Evaluate one student against one programme's criteria."""
    verdict = Verdict()

    # Criteria may store canonical keys (seed data) or the label an administrator
    # picked in the editor; both resolve to the same key here.
    accepted = {qualification_key(item) or normalise(item)
                for item in criteria.get("qualification") or []}
    if accepted:
        recorded = student.get("qualification") or ""
        key = qualification_key(recorded) if recorded else None
        if not recorded:
            verdict.missing.append("qualification")
            verdict.add(Requirement("qualification", "Qualification", UNKNOWN,
                                    "Your qualification is not recorded."))
        elif key and key in accepted:
            verdict.add(Requirement("qualification", "Qualification", ELIGIBLE,
                                    f"Your {recorded} is accepted."))
        else:
            verdict.add(Requirement("qualification", "Qualification", INELIGIBLE,
                                    f"This programme does not list {recorded} as an accepted qualification."))

    required_streams = criteria.get("stream_any") or []
    if required_streams:
        recorded = student.get("stream") or ""
        key = stream_key(recorded) if recorded else None
        if not recorded:
            verdict.missing.append("stream")
            verdict.add(Requirement("stream", "Stream", UNKNOWN, "Your stream is not recorded."))
        elif key in required_streams:
            verdict.add(Requirement("stream", "Stream", ELIGIBLE, f"Your {recorded} stream is accepted."))
        else:
            verdict.add(Requirement("stream", "Stream", INELIGIBLE,
                                    f"Requires one of: {', '.join(required_streams)}."))

    raw_all = criteria.get("subjects_all") or []
    originals = {normalise(s): s for s in raw_all}
    subjects_all = [normalise(s) for s in raw_all]
    if subjects_all:
        recorded = student_subjects(student)
        if not recorded:
            verdict.missing.append("subjects")
            verdict.add(Requirement("subjects_all", "Required subjects", UNKNOWN,
                                    "Your subjects are not recorded."))
        else:
            missing = [s for s in subjects_all if s not in recorded]
            if missing:
                verdict.add(Requirement("subjects_all", "Required subjects", INELIGIBLE,
                                        "Missing: " + ", ".join(originals.get(s, pretty(s)) for s in missing) + "."))
            else:
                verdict.add(Requirement("subjects_all", "Required subjects", ELIGIBLE,
                                        "You have " + ", ".join(originals.get(s, pretty(s)) for s in subjects_all) + "."))

    for index, group in enumerate(criteria.get("subjects_any") or []):
        wanted_raw = {normalise(s): s for s in group}
        wanted = [normalise(s) for s in group]
        recorded = student_subjects(student)
        if not recorded:
            verdict.missing.append("subjects")
            verdict.add(Requirement(f"subjects_any_{index}", "Subject option", UNKNOWN,
                                    "Your subjects are not recorded."))
            continue
        hits = [s for s in wanted if s in recorded]
        if hits:
            verdict.add(Requirement(f"subjects_any_{index}", "Subject option", ELIGIBLE,
                                    f"You have {wanted_raw.get(hits[0], pretty(hits[0]))}."))
        else:
            verdict.add(Requirement(f"subjects_any_{index}", "Subject option", INELIGIBLE,
                                    "Need one of: "
                                    + ", ".join(wanted_raw.get(s, pretty(s)) for s in wanted) + "."))

    min_marks = criteria.get("min_marks")
    if min_marks is not None:
        marks = student.get("marks")
        if marks in (None, ""):
            verdict.missing.append("marks")
            verdict.add(Requirement("min_marks", "Minimum marks", UNKNOWN,
                                    "Your marks are not recorded."))
        else:
            value = float(marks)
            if value >= float(min_marks):
                verdict.add(Requirement("min_marks", "Minimum marks", ELIGIBLE,
                                        f"{value:g}% meets the {float(min_marks):g}% requirement."))
            else:
                verdict.add(Requirement("min_marks", "Minimum marks", INELIGIBLE,
                                        f"{value:g}% is below the {float(min_marks):g}% requirement."))

    exam = criteria.get("exam") or {}
    if isinstance(exam, str):
        exam = {"name": exam} if exam else {}
    if exam.get("name"):
        recorded = normalise(student.get("exam") or "")
        if not recorded:
            verdict.missing.append("exam")
            verdict.add(Requirement("exam", "Entrance examination", UNKNOWN,
                                    f"{exam['name']} is required and is not recorded."))
        elif _mentions(recorded, normalise(exam["name"])):
            if exam.get("min_score") or exam.get("min_rank"):
                verdict.missing.append("exam_score")
                verdict.add(Requirement("exam", "Entrance examination", UNKNOWN,
                                        f"{exam['name']} recorded, but your score or rank is not."))
            else:
                verdict.add(Requirement("exam", "Entrance examination", ELIGIBLE,
                                        f"{exam['name']} requirement recorded."))
        else:
            verdict.add(Requirement("exam", "Entrance examination", INELIGIBLE,
                                    f"{exam['name']} is required."))

    return verdict


def evaluate_programme(student: dict, criteria: dict | None, rule_text: str = "",
                       source_url: str = "", academic_year: str = "") -> dict:
    if not criteria:
        return {
            "status": UNKNOWN,
            "reason": "No published eligibility rule is recorded for this programme.",
            "requirements": [],
            "missing": ["eligibility_rule"],
            "met": [],
            "unmet": [],
            "unknown": ["Eligibility rule"],
            "ruleText": rule_text,
            "sourceUrl": source_url,
            "academicYear": academic_year,
        }
    result = evaluate(student, criteria).to_dict()
    unmodelled = [str(item) for item in (criteria.get("unmodelled") or [])]
    if unmodelled and result["status"] in (ELIGIBLE, INELIGIBLE):
        # A condition this checker cannot test may be an alternative route into
        # the programme, so neither a green nor a red verdict is safe: green
        # would overstate certainty, red could reject an eligible student.
        refused = result["status"] == INELIGIBLE
        result["status"] = UNKNOWN
        result["reason"] = (
            "The published rule also includes conditions this checker cannot verify: "
            + ", ".join(unmodelled)
            + ("." if not refused else
               ", so a rejection cannot be confirmed either.")
        )
        result["unknown"] = result.get("unknown", []) + unmodelled
    result |= {"ruleText": rule_text, "sourceUrl": source_url, "academicYear": academic_year}
    return result
