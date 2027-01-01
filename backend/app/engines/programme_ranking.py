"""Preference ranking for programmes the student is eligible for.

Eligibility is a gate, never a score. Only programmes whose verdict is
`Eligible` are ranked here; `Needs information` entries are returned separately
with the missing fields, and ineligible entries are not recommended at all.

Ported from ``experiments/programme_recommendation/rank.py``. Weights are
provisional (R09) and live in :data:`WEIGHTS` so they can be tuned from one
place.
"""

from __future__ import annotations

WEIGHTS = {
    "interest": 0.35,
    "location": 0.20,
    "affordability": 0.15,
    "level": 0.20,
    "confidence": 0.10,
}

LEVEL_LABELS = {
    "undergraduate": "Undergraduate",
    "integrated_masters": "Integrated Masters",
    "postgraduate": "Postgraduate",
    "diploma": "Diploma",
}


def interest_score(academic: dict, programme: dict) -> tuple[float, str]:
    wanted = (academic.get("course") or "").strip().lower()
    interest = (academic.get("interest") or "").strip().lower()
    haystack = " ".join(
        filter(None, [programme.get("name", ""), programme.get("field", ""),
                      programme.get("description", "")])
    ).lower()
    if not wanted and not interest:
        return 0.5, "Add a course interest to improve this match."
    hits = [term for term in (wanted, interest) if term and term in haystack]
    if hits:
        return 1.0, f"Matches your interest in {hits[0]}."
    if wanted and any(word in haystack for word in wanted.split()):
        return 0.6, f"Related to your interest in {wanted}."
    return 0.2, "Different field from the course you asked for."


def location_score(academic: dict, programme: dict) -> tuple[float, str]:
    home = (academic.get("district") or "").strip().lower()
    target = (programme.get("district") or "").strip().lower()
    if not home:
        return 0.5, "Your district is not recorded."
    if home == target:
        return 1.0, f"In your district ({programme.get('district')})."
    return 0.55, f"In {programme.get('district')} - a different district."


CHARGES_PER_YEAR = {
    "per year": 1.0, "per annum": 1.0, "annual": 1.0, "yearly": 1.0,
    "per semester": 2.0, "semester": 2.0, "per term": 3.0, "per quarter": 4.0,
    "per month": 12.0,
}
WHOLE_COURSE_PERIODS = {"one-time", "one time", "total", "per programme", "per program"}


def annual_fee(programme: dict) -> float | None:
    """Normalise a published fee to a yearly figure so budgets stay comparable."""
    fee = programme.get("feeAmount")
    if fee in (None, ""):
        return None
    value = float(fee)
    period = (programme.get("feePeriod") or "").strip().lower()
    if period in CHARGES_PER_YEAR:
        return value * CHARGES_PER_YEAR[period]
    if period in WHOLE_COURSE_PERIODS:
        months = programme.get("durationMonths") or 12
        return value / max(1.0, float(months) / 12)
    return value


def affordability(academic: dict, programme: dict) -> tuple[float, str]:
    budget = academic.get("budget")
    if budget in (None, ""):
        return 0.5, "Your budget is not recorded."
    fee_value = annual_fee(programme)
    if fee_value is None:
        return 0.5, "The fee for this programme is not published."
    budget_value = float(budget)
    if fee_value <= budget_value:
        return 1.0, (
            f"Fee of ₹{fee_value:,.0f} per year is within your ₹{budget_value:,.0f} budget."
        )
    ratio = max(0.0, 1.0 - (fee_value - budget_value) / max(1.0, budget_value))
    return round(ratio, 2), (
        f"Fee of ₹{fee_value:,.0f} per year is above your ₹{budget_value:,.0f} budget."
    )


def level_score(academic: dict, programme: dict) -> tuple[float, str]:
    target = (academic.get("level") or "").strip().lower()
    level = (programme.get("level") or "").lower()
    if not target:
        return 0.5, "Your target study level is not recorded."
    if target == level or target == LEVEL_LABELS.get(level, "").lower():
        return 1.0, f"Matches your target level ({LEVEL_LABELS.get(level, level)})."
    return 0.2, f"This is a {LEVEL_LABELS.get(level, level)} programme."


def confidence_score(programme: dict) -> tuple[float, str]:
    rule_verified = bool(programme.get("ruleVerified"))
    fee_known = programme.get("feeAmount") not in (None, "")
    if rule_verified and fee_known:
        return 1.0, "Eligibility rule and fee come from a verified source."
    if rule_verified:
        return 0.6, "Eligibility rule is verified; the fee is not published."
    return 0.3, "Eligibility rule is not verified for this academic year."


def score(academic: dict, programme: dict) -> dict:
    parts = {
        "interest": interest_score(academic, programme),
        "location": location_score(academic, programme),
        "affordability": affordability(academic, programme),
        "level": level_score(academic, programme),
        "confidence": confidence_score(programme),
    }
    total = sum(WEIGHTS[name] * value for name, (value, _) in parts.items())
    return {
        "score": round(total, 4),
        "reasons": [reason for _, (_value, reason) in parts.items()],
        "breakdown": {name: round(value, 3) for name, (value, _) in parts.items()},
    }
