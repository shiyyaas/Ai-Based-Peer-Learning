"""Explainable preference ranking for programmes the student is eligible for.

Eligibility is a gate, not a score. This module ranks only programmes whose
verdict is ELIGIBLE, and lists UNKNOWN ones separately with the missing fields.
Weights are provisional and must be tuned with real student feedback (R09).
"""

from __future__ import annotations

WEIGHTS = {
    "interest_match": 0.35,
    "location": 0.20,
    "affordability": 0.15,
    "level_fit": 0.20,
    "data_confidence": 0.10,
}


def interest_match(student: dict, programme: dict) -> tuple[float, str]:
    mine = set(student.get("interest_tags", []))
    theirs = set(programme.get("interest_tags", []))
    if not mine or not theirs:
        return 0.3, "Interest tags are incomplete."
    overlap = mine & theirs
    score = len(overlap) / len(mine | theirs)
    if overlap:
        return score, f"Matches your interest in {', '.join(sorted(overlap))}."
    return 0.0, "No shared interest tag."


def location_score(student: dict, programme: dict) -> tuple[float, str]:
    home = (student.get("district") or "").lower()
    target = (programme.get("district") or "").lower()
    if not home:
        return 0.5, "Your district is not recorded."
    if home == target:
        return 1.0, f"In your district ({programme['district']})."
    return 0.6, f"In {programme['district']} — different district, same state."


def affordability(student: dict, programme: dict) -> tuple[float, str]:
    budget = student.get("annual_budget_inr")
    fee = programme.get("annual_fee_inr")
    if budget is None:
        return 0.5, "Your budget is not recorded."
    if fee is None:
        return 0.5, "Fee is not recorded for this programme."
    if fee <= budget:
        return 1.0, f"Fee ₹{fee:,} is within your ₹{budget:,} budget."
    ratio = max(0.0, 1.0 - (fee - budget) / max(1, budget))
    return ratio, f"Fee ₹{fee:,} is above your ₹{budget:,} budget."


def level_fit(student: dict, programme: dict) -> tuple[float, str]:
    target = (student.get("target_level") or "").upper()
    level = programme.get("degree_level", "").upper()
    if not target:
        return 0.5, "Target level is not recorded."
    if target == level:
        return 1.0, f"Matches your target level ({level})."
    return 0.2, f"This is a {level} programme; you asked for {target}."


def data_confidence(programme: dict) -> tuple[float, str]:
    if programme.get("rule_verified") and programme.get("fee_status") == "verified":
        return 1.0, "Eligibility rule and fee are verified against an official source."
    if programme.get("rule_verified"):
        return 0.6, "Eligibility rule is verified; fee is illustrative and must be confirmed."
    return 0.3, "Eligibility rule is not verified; treat as a lead, not a fact."


def score_programme(student: dict, programme: dict) -> dict:
    parts = {
        "interest_match": interest_match(student, programme),
        "location": location_score(student, programme),
        "affordability": affordability(student, programme),
        "level_fit": level_fit(student, programme),
        "data_confidence": data_confidence(programme),
    }
    total = sum(WEIGHTS[name] * value for name, (value, _) in parts.items())
    reasons = [text for _, (_, text) in parts.items() if text]
    return {
        "programme_id": programme["programme_id"],
        "programme_name": programme["programme_name"],
        "institution": programme["institution"],
        "score": round(total, 4),
        "components": {name: round(value, 3) for name, (value, _) in parts.items()},
        "why": reasons,
        "admission_likelihood": "not_predicted",
        "admission_note": (
            "Eligibility is checked against stated rules. Cut-offs, seat availability and "
            "reservation rosters are not evaluated, so this is not a chance of admission."
        ),
        "source": {
            "rule": programme.get("eligibility_rule_text"),
            "verified": bool(programme.get("rule_verified")),
        },
    }


def recommend(student: dict, programmes: list[dict], verdicts: dict[str, str], k: int = 5) -> dict:
    eligible = [p for p in programmes if verdicts[p["programme_id"]] == "eligible"]
    unknown = [p for p in programmes if verdicts[p["programme_id"]] == "unknown"]
    ineligible = [p for p in programmes if verdicts[p["programme_id"]] == "ineligible"]

    ranked = sorted((score_programme(student, p) for p in eligible), key=lambda r: -r["score"])
    return {
        "recommendations": ranked[:k],
        "needs_more_information": sorted(
            (
                {
                    "programme_id": p["programme_id"],
                    "programme_name": p["programme_name"],
                    "institution": p["institution"],
                }
                for p in unknown
            ),
            key=lambda r: r["programme_id"],
        ),
        "excluded_count": len(ineligible),
    }


def content_only_baseline(student: dict, programmes: list[dict], k: int = 5) -> list[dict]:
    """Rank by interest overlap and name similarity only, ignoring eligibility.

    This is the naive approach the research is arguing against; it is included
    so the constraint-violation rate can be measured rather than assumed.
    """
    from difflib import SequenceMatcher

    rows = []
    for p in programmes:
        mine = set(student.get("interest_tags", []))
        theirs = set(p.get("interest_tags", []))
        overlap = (len(mine & theirs) / len(mine | theirs)) if (mine and theirs) else 0.0
        name_sim = SequenceMatcher(
            None,
            " ".join(student.get("interest_tags", []) + [student.get("plus_two_stream") or ""]).lower(),
            (p["programme_name"] + " " + " ".join(p.get("interest_tags", []))).lower(),
        ).ratio()
        rows.append({"programme_id": p["programme_id"], "score": round(0.6 * overlap + 0.4 * name_sim, 4)})
    return sorted(rows, key=lambda r: -r["score"])[:k]
