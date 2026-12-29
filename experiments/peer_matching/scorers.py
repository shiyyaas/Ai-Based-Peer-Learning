"""Candidate peer scorers, from simplest baseline to reciprocal scoring.

Every scorer sees only the public profile fields. None may use the hidden
``concept_vec`` / ``private_pref`` used by the label generator.
"""

from __future__ import annotations

import math
from typing import Iterable

import numpy as np
from sklearn.feature_extraction.text import TfidfVectorizer

from generate_cohort import LEVELS, availability_overlap, role_fit


def _profile_text(s: dict) -> str:
    parts = []
    for sub, lvl in s["teach_level"].items():
        parts.append(f"teaches {sub} {lvl}")
    for sub, lvl in s["learn_level"].items():
        parts.append(f"learns {sub} {lvl}")
    parts.extend(f"available {slot}" for slot in s["availability"])
    parts.append(s["mode"])
    parts.append(s["language"])
    return " ".join(parts)


class Scorer:
    name = "base"

    def rank(self, me: dict, candidates: list[dict], k: int = 5) -> list[tuple[int, float]]:
        raise NotImplementedError

    def _rank_from_scores(self, scores: list[float], k: int) -> list[tuple[int, float]]:
        order = sorted(range(len(scores)), key=lambda i: -scores[i])[:k]
        return [(i, scores[i]) for i in order]


class RandomScorer(Scorer):
    name = "random"

    def __init__(self, seed: int = 3):
        self.rng = np.random.default_rng(seed)

    def rank(self, me, candidates, k=5):
        scores = self.rng.random(len(candidates)).tolist()
        return self._rank_from_scores(scores, k)


class ExactSubjectCount(Scorer):
    """Count of subjects I want to learn that the candidate teaches."""
    name = "subject_overlap_count"

    def rank(self, me, candidates, k=5):
        want = set(me["learns"])
        scores = [len(want & set(c["teaches"])) for c in candidates]
        return self._rank_from_scores([float(s) for s in scores], k)


class JaccardSubjects(Scorer):
    """Jaccard over the union of teach+learn subject sets (direction-blind)."""
    name = "jaccard_subjects"

    def rank(self, me, candidates, k=5):
        mine = set(me["teaches"]) | set(me["learns"])
        scores = []
        for c in candidates:
            theirs = set(c["teaches"]) | set(c["learns"])
            union = mine | theirs
            scores.append(len(mine & theirs) / len(union) if union else 0.0)
        return self._rank_from_scores(scores, k)


class TfidfCosine(Scorer):
    """Cosine similarity over TF-IDF of the free-text profile."""
    name = "tfidf_cosine"

    def __init__(self):
        self.vectorizer = TfidfVectorizer(ngram_range=(1, 2), sublinear_tf=True)
        self._matrix = None
        self._candidates = None

    def fit(self, candidates: list[dict]):
        self._candidates = candidates
        texts = [_profile_text(c) for c in candidates]
        self._matrix = self.vectorizer.fit_transform(texts)
        return self

    def rank(self, me, candidates, k=5):
        if self._matrix is None or candidates is not self._candidates:
            self.fit(candidates)
        q = self.vectorizer.transform([_profile_text(me)])
        sims = (self._matrix @ q.T).toarray().ravel()
        return self._rank_from_scores(sims.tolist(), k)


def _one_way_learner_score(learner: dict, teacher: dict) -> tuple[float, dict]:
    """How well ``teacher`` fits what ``learner`` needs. Returns score, factors."""
    covered = [s for s in learner["learns"] if s in teacher["teaches"]]
    if not covered:
        return 0.0, {"reason": "no subject the candidate teaches"}
    levels = [role_fit(learner["learn_level"][s], teacher["teach_level"][s]) for s in covered]
    level_fit = sum(levels) / len(levels)
    avail = availability_overlap(learner["availability"], teacher["availability"])
    mode_ok = learner["mode"] == teacher["mode"] or "either" in (learner["mode"], teacher["mode"])
    lang_ok = learner["language"] == teacher["language"] or "mixed" in (
        learner["language"], teacher["language"]
    )
    score = (
        0.45 * (len(covered) / max(1, len(learner["learns"])))
        + 0.25 * max(0.0, level_fit)
        + 0.20 * avail
        + 0.05 * float(mode_ok)
        + 0.05 * float(lang_ok)
    )
    return score, {
        "subjects_covered": covered,
        "level_fit": round(level_fit, 3),
        "availability_overlap": round(avail, 3),
        "mode_compatible": mode_ok,
        "language_compatible": lang_ok,
    }


class WeightedRule(Scorer):
    """One-way weighted rule score (the learner's view only)."""
    name = "weighted_rule_oneway"

    def rank(self, me, candidates, k=5):
        scores = [_one_way_learner_score(me, c)[0] for c in candidates]
        return self._rank_from_scores(scores, k)


class ReciprocalStrictExchange(Scorer):
    """Strict reciprocal exchange (RiPPLE-style, Potts et al. LAK'18).

    Hard constraints: each side must have something the other wants to learn,
    and the pair must share an availability slot. The reciprocal score is then
    the harmonic mean of the two one-way scores, which penalises pairs where
    only one side benefits.
    """

    name = "reciprocal_strict_exchange"

    def __init__(self, reverse_only_cold_start: bool = False):
        self.reverse_only_cold_start = reverse_only_cold_start

    def _pair(self, me: dict, other: dict) -> float:
        if availability_overlap(me["availability"], other["availability"]) <= 0:
            return 0.0
        mine_to_other, _ = _one_way_learner_score(me, other)
        other_to_me, _ = _one_way_learner_score(other, me)
        if mine_to_other <= 0 or other_to_me <= 0:
            return 0.0
        return 2 * mine_to_other * other_to_me / (mine_to_other + other_to_me)

    def rank(self, me, candidates, k=5):
        is_cold = not me["teaches"]
        scores = []
        for c in candidates:
            if is_cold and self.reverse_only_cold_start:
                # RECON's cold-start rule: we cannot tell whom this user will
                # like, so rank the people who would like *them*.
                score, _ = _one_way_learner_score(c, me)
            else:
                score = self._pair(me, c)
            scores.append(score)
        return self._rank_from_scores(scores, k)


class ReciprocalSoft(Scorer):
    """Reciprocal score without the mutual-exchange hard filter.

    Uses the same harmonic aggregation but keeps pairs that help one side
    strongly, with a small epsilon so a one-sided pair still scores above zero.
    Feasibility constraints (blocked users, impossible availability) belong in
    a separate filter, not in the ranking score.
    """

    name = "reciprocal_soft"

    def _pair(self, me: dict, other: dict) -> float:
        mine, _ = _one_way_learner_score(me, other)
        theirs, _ = _one_way_learner_score(other, me)
        if mine <= 0 and theirs <= 0:
            return 0.0
        eps = 1e-3
        return 2 * (mine + eps) * (theirs + eps) / (mine + theirs + 2 * eps)

    def rank(self, me, candidates, k=5):
        return self._rank_from_scores([self._pair(me, c) for c in candidates], k)


class ReciprocalSoftExposure(ReciprocalSoft):
    """Reciprocal soft score plus one exploration slot for under-exposed peers.

    New and sparse profiles cannot appear in anyone else's ranking because they
    have not offered to teach anything yet. Reserving one slot gives them a
    first contact without discarding the reciprocal ranking for the rest.
    """

    name = "reciprocal_soft_exposure"

    def __init__(self, explore_slots: int = 1):
        self.explore_slots = explore_slots

    def rank(self, me, candidates, k=5):
        scored = [(i, self._pair(me, c)) for i, c in enumerate(candidates)]
        scored.sort(key=lambda pair: -pair[1])
        chosen = [i for i, s in scored[: k - self.explore_slots] if s > 0]
        rest = [i for i, _ in scored if i not in chosen]
        explore = [
            i for i in rest
            if candidates[i]["profile_completeness"] != "complete"
        ]
        explore.sort(key=lambda i: -_one_way_learner_score(me, candidates[i])[0])
        chosen.extend(explore[: self.explore_slots])
        for i, _ in scored:
            if len(chosen) >= k:
                break
            if i not in chosen:
                chosen.append(i)
        return [(i, self._pair(me, candidates[i])) for i in chosen[:k]]


def build_scorers() -> list[Scorer]:
    reverse_cold = ReciprocalStrictExchange(reverse_only_cold_start=True)
    reverse_cold.name = "reciprocal_strict_reverse_coldstart"
    return [
        RandomScorer(),
        ExactSubjectCount(),
        JaccardSubjects(),
        TfidfCosine(),
        WeightedRule(),
        ReciprocalSoft(),
        ReciprocalStrictExchange(),
        reverse_cold,
        ReciprocalSoftExposure(),
    ]
