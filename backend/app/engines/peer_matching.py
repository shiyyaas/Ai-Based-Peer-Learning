"""Explainable reciprocal peer matching.

Ported from ``experiments/peer_matching/scorers.py`` (study R02-R04). The
research compared nine scorers on synthetic cohorts; ``reciprocal_soft`` had the
best mutual-acceptance rate without the strict variant's coverage collapse
(22.9% vs 9.3% random, 0.5-1.7% coverage for strict exchange).

The score is a harmonic mean of two one-way "what this pair can do for each
other" utilities. Harmonic aggregation penalises pairs where only one side
benefits, which is the behaviour the simulator rewarded.

Weights are provisional (see ``docs/research/DECISION-LOG.md``). They are
exposed through :class:`PeerWeights` so they can be tuned without touching the
call sites, and every component is returned in the explanation breakdown.
"""

from __future__ import annotations

from dataclasses import dataclass, field

LEVELS = ["beginner", "intermediate", "advanced"]


@dataclass(frozen=True)
class PeerWeights:
    subject_coverage: float = 0.45
    level_fit: float = 0.25
    availability: float = 0.20
    learning_format: float = 0.05
    language: float = 0.05

    def total(self) -> float:
        return (
            self.subject_coverage + self.level_fit + self.availability
            + self.learning_format + self.language
        )


DEFAULT_WEIGHTS = PeerWeights()
EPSILON = 1e-3

# The research scorer used a harmonic mean with an epsilon, which makes every
# one-sided pair tie at roughly 2 * epsilon. On real profiles one-sided pairs are
# common (most students teach something the other does not need), so ties would
# erase the ordering. One-sided pairs are therefore scored at a fixed fraction of
# their single utility: a mutual exchange of the same strength always wins, while
# a strong one-way match still sorts above a weak one.
ONE_SIDED_FACTOR = 0.25


@dataclass
class Candidate:
    """The public view of a student used for matching."""

    id: str
    name: str
    teaches: dict[str, str] = field(default_factory=dict)
    learns: dict[str, str] = field(default_factory=dict)
    availability: list[str] = field(default_factory=list)
    learning_format: str = ""
    language: str = ""
    course: str = ""
    school: str = ""
    subjects_offered: int = 0

    @classmethod
    def from_profile(cls, profile: dict) -> "Candidate":
        teaches, learns = {}, {}
        for item in profile.get("subjects") or []:
            target = teaches if item["role"] == "Can teach" else learns
            level = str(item.get("level", "intermediate")).lower()
            target[item["name"]] = level if level in LEVELS else "intermediate"
        return cls(
            id=profile["id"],
            name=profile["name"],
            teaches=teaches,
            learns=learns,
            availability=list(profile.get("availability") or []),
            learning_format=profile.get("format", ""),
            language=profile.get("language", ""),
            course=profile.get("course", ""),
            school=profile.get("school", ""),
            subjects_offered=len(teaches) + len(learns),
        )

    @property
    def is_sparse(self) -> bool:
        return self.subjects_offered <= 1


def level_fit(learner_level: str, teacher_level: str) -> float:
    """How useful a teacher at ``teacher_level`` is for a ``learner_level`` student.

    A teacher two levels ahead is ideal; teaching exactly at the learner's level
    is less useful, and teaching below it is counter-productive.
    """
    try:
        gap = LEVELS.index(teacher_level) - LEVELS.index(learner_level)
    except ValueError:
        return 0.45
    if gap >= 2:
        return 1.0
    if gap == 1:
        return 0.85
    if gap == 0:
        return 0.45
    return -0.6


def availability_overlap(a: list[str], b: list[str]) -> float:
    if not a or not b:
        return 0.0
    return len(set(a) & set(b)) / min(len(a), len(b))


def one_way(learner: Candidate, teacher: Candidate, weights: PeerWeights = DEFAULT_WEIGHTS) -> tuple[float, dict]:
    """How much ``teacher`` helps ``learner`` learn."""
    covered = [subject for subject in learner.learns if subject in teacher.teaches]
    if not covered:
        return 0.0, {"subjectsCovered": [], "levelFit": 0.0, "availability": 0.0}

    fits = [level_fit(learner.learns[s], teacher.teaches[s]) for s in covered]
    mean_fit = sum(fits) / len(fits)
    overlap = availability_overlap(learner.availability, teacher.availability)
    same_format = bool(learner.learning_format) and learner.learning_format == teacher.learning_format
    same_language = bool(learner.language) and learner.language == teacher.language

    score = (
        weights.subject_coverage * (len(covered) / max(1, len(learner.learns)))
        + weights.level_fit * max(0.0, mean_fit)
        + weights.availability * overlap
        + weights.learning_format * float(same_format)
        + weights.language * float(same_language)
    )
    return score, {
        "subjectsCovered": covered,
        "levelFit": round(mean_fit, 3),
        "availability": round(overlap, 3),
        "sameFormat": same_format,
        "sameLanguage": same_language,
    }


def reciprocal(me: Candidate, other: Candidate, weights: PeerWeights = DEFAULT_WEIGHTS) -> tuple[float, dict, dict]:
    forward, forward_factors = one_way(me, other, weights)
    reverse, reverse_factors = one_way(other, me, weights)
    if forward > 0 and reverse > 0:
        score = 2 * forward * reverse / (forward + reverse)
    elif forward > 0 or reverse > 0:
        score = ONE_SIDED_FACTOR * max(forward, reverse)
    else:
        score = 0.0
    return score, forward_factors, reverse_factors


def _reason_text(me: Candidate, other: Candidate, factors: dict, reverse: dict) -> list[str]:
    reasons: list[str] = []
    if factors["subjectsCovered"]:
        names = ", ".join(
            f"{subject} ({other.teaches[subject].title()})" for subject in factors["subjectsCovered"]
        )
        reasons.append(f"{other.name} teaches {names} - exactly what you want to learn.")
    if reverse["subjectsCovered"]:
        names = ", ".join(reverse["subjectsCovered"])
        reasons.append(f"You can help {other.name} with {names}.")
    if factors.get("availability"):
        shared = sorted(set(me.availability) & set(other.availability))
        if shared:
            reasons.append(f"Shared availability: {', '.join(shared).lower()}.")
    if factors.get("sameLanguage"):
        reasons.append(f"You both study in {other.language}.")
    if factors.get("sameFormat"):
        reasons.append(f"Same preferred format: {other.learning_format}.")
    if factors["subjectsCovered"] and reverse["subjectsCovered"]:
        reasons.append("A two-way exchange: both of you teach and learn.")
    if other.is_sparse:
        reasons.append("Newer profile with fewer listed subjects - a good moment to connect.")
    if not reasons:
        reasons.append("Same study area, but no direct subject overlap yet.")
    return reasons


def rank(
    me: Candidate,
    candidates: list[Candidate],
    *,
    k: int = 20,
    weights: PeerWeights = DEFAULT_WEIGHTS,
    exclude: set[str] | None = None,
    explore_slot: bool = True,
    include_unmatched: bool = False,
) -> list[dict]:
    """Rank candidates and explain every result.

    Cold start: when the caller teaches nothing, the reciprocal mean collapses
    to the reverse-only component. The research's exposure variant showed this
    keeps new users visible, so one slot is reserved for the best sparse
    candidate when a full page is requested.
    """
    exclude = exclude or set()
    cold_start = not me.teaches
    scored: list[dict] = []
    for other in candidates:
        if other.id in exclude or other.id == me.id:
            continue
        if not include_unmatched and not other.teaches and not other.learns:
            continue
        score, forward, reverse = reciprocal(me, other, weights)
        if cold_start:
            reverse_only, _ = one_way(other, me, weights)
            score = max(score, 0.8 * reverse_only)
        scored.append({
            "candidate": other,
            "score": round(score, 4),
            "forward": forward,
            "reverse": reverse,
            "coldStart": cold_start,
        })

    scored.sort(key=lambda item: (-item["score"], item["candidate"].name))
    chosen = [item for item in scored[:k] if item["score"] > 0 or include_unmatched]

    if explore_slot and k >= 2:
        already = {item["candidate"].id for item in chosen}
        explore = [
            item for item in scored
            if item["candidate"].id not in already and item["candidate"].is_sparse
            and item["forward"]["subjectsCovered"]
        ]
        if explore:
            chosen = chosen[: k - 1] + [explore[0]]
            chosen.sort(key=lambda item: (-item["score"], item["candidate"].name))

    results = []
    for item in chosen:
        other = item["candidate"]
        results.append({
            "peerId": other.id,
            "score": item["score"],
            "reasons": _reason_text(me, other, item["forward"], item["reverse"]),
            "breakdown": {
                **item["forward"],
                "reverseSubjects": item["reverse"]["subjectsCovered"],
                "coldStart": item["coldStart"],
            },
            "teachesWhatIWant": item["forward"]["subjectsCovered"],
            "iTeachWhatTheyWant": item["reverse"]["subjectsCovered"],
            "mutual": bool(item["forward"]["subjectsCovered"] and item["reverse"]["subjectsCovered"]),
        })
    return results
