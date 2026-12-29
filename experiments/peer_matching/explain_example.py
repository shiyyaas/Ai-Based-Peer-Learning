"""Produce one worked explanation example for the research write-up.

Run: python3 explain_example.py
Prints and saves explain_example.json: the top recommendation for a student,
with the factors that produced the score and the factors that blocked two
other candidates.
"""

import json
from pathlib import Path

from generate_cohort import build_cohort
from scorers import _one_way_learner_score

OUT = Path(__file__).with_name("explain_example.json")




def main():
    cohort = build_cohort(300)
    public = [s.public_view() for s in cohort]

    def best_two_sided(i):
        me_i = public[i]
        best = 0.0
        for j, cand in enumerate(public):
            if j == i:
                continue
            mine, _ = _one_way_learner_score(me_i, cand)
            theirs, _ = _one_way_learner_score(cand, me_i)
            if mine > 0 and theirs > 0:
                best = max(best, 2 * mine * theirs / (mine + theirs))
        return best

    # pick the complete profile with the strongest genuine two-way match, so the
    # example shows a reciprocal match rather than a one-sided one
    candidates = [
        i for i, p in enumerate(public)
        if p["learns"] and p["teaches"] and len(p["availability"]) >= 2
    ]
    idx = max(candidates, key=best_two_sided)
    me = public[idx]

    rows = []
    for j, cand in enumerate(public):
        if j == idx:
            continue
        mine, mine_f = _one_way_learner_score(me, cand)
        theirs, theirs_f = _one_way_learner_score(cand, me)
        if mine <= 0 and theirs <= 0:
            score = 0.0
        else:
            eps = 1e-3
            score = 2 * (mine + eps) * (theirs + eps) / (mine + theirs + 2 * eps)
        rows.append({
            "candidate": cand["student_id"],
            "score": round(score, 4),
            "you_to_them": {"score": round(mine, 4), **mine_f},
            "them_to_you": {"score": round(theirs, 4), **theirs_f},
        })
    rows.sort(key=lambda r: -r["score"])

    payload = {
        "student": me,
        "top_matches": rows[:3],
        "blocked_examples": [r for r in rows if r["score"] == 0][:2],
        "how_to_read": (
            "score = harmonic mean of the two one-way scores. A pair scores 0 when "
            "neither side has a subject the other wants to learn."
        ),
    }
    OUT.write_text(json.dumps(payload, indent=2))
    print(json.dumps(payload["top_matches"][0], indent=2))


if __name__ == "__main__":
    main()
