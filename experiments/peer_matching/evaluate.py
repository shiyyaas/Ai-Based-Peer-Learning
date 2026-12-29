"""Benchmark peer-matching scorers on the synthetic cohort.

Why several metrics
-------------------
A peer match can fail for two different reasons: the person I am shown does not
suit me, or I do not suit them. A one-sided metric (my acceptance only) rewards
selfish scoring; a symmetric-but-direction-blind score inflates reciprocity
without checking whether anyone can actually help. So we report:

P@K (mine)   : sampled label "I would accept this match"
P@K (mutual) : sampled label "we would both accept this match"  <- primary
pair utility : mean simulated expected utility of the pair (graded, low noise)
mutual@K     : share of my top-K who also rank me in their top-K (structural)
no_match     : share of learners whose best score is 0
coverage     : share of students appearing in someone's top-K
"""

from __future__ import annotations

import argparse
import json
import math
import time
from pathlib import Path

import numpy as np

from generate_cohort import build_cohort, build_labels
from scorers import build_scorers

HERE = Path(__file__).parent


def dcg(gains: list[float]) -> float:
    return sum(g / math.log2(i + 2) for i, g in enumerate(gains))


def evaluate(scorers, students, labels, k=5, subset: str | None = None) -> dict:
    public = [s.public_view() for s in students]
    n = len(students)
    learner_idx = [
        i for i in range(n)
        if subset is None or students[i].profile_completeness == subset
    ]
    mutual_pool = {
        (i, j): labels[(i, j)]["accepted"] and labels[(j, i)]["accepted"]
        for (i, j) in labels
    }
    pair_utility = {
        (i, j): (labels[(i, j)]["expected"] + labels[(j, i)]["expected"]) / 2
        for (i, j) in labels
    }

    rankings: dict[str, dict[int, list[int]]] = {}
    rows = []
    for scorer in scorers:
        if hasattr(scorer, "fit"):
            scorer.fit(public)
        start = time.perf_counter()
        per_user = {}
        for i in learner_idx:
            cand_idx = [j for j in range(n) if j != i]
            cands = [public[j] for j in cand_idx]
            ranked = scorer.rank(public[i], cands, k=k)
            per_user[i] = [cand_idx[pos] for pos, _ in ranked]
        elapsed = time.perf_counter() - start
        rankings[scorer.name] = per_user
        rows.append((scorer, per_user, elapsed))

    results = {}
    for scorer, per_user, elapsed in rows:
        p_mine, p_mutual, ndcg, mutual_at, pair_u, no_match = [], [], [], [], [], 0
        for i, top in per_user.items():
            p_mine.append(sum(labels[(i, j)]["accepted"] for j in top) / k)
            p_mutual.append(sum(mutual_pool[(i, j)] for j in top) / k)
            gains = [pair_utility[(i, j)] for j in top]
            pair_u.append(float(np.mean(gains)) if gains else 0.0)
            ideal = sorted(
                (pair_utility[(i, jj)] for jj in range(n) if jj != i), reverse=True
            )[:k]
            ndcg.append(dcg(gains) / dcg(ideal) if dcg(ideal) else 0.0)
            mutual_at.append(sum(1 for j in top if i in rankings[scorer.name].get(j, [])) / k)
            if not top:
                no_match += 1
        results[scorer.name] = {
            "precision_at_k_mine": round(float(np.mean(p_mine)), 4),
            "precision_at_k_mutual": round(float(np.mean(p_mutual)), 4),
            "precision_mutual_ci95": [
                round(float(np.percentile(p_mutual, 2.5)), 4),
                round(float(np.percentile(p_mutual, 97.5)), 4),
            ],
            "pair_utility_at_k": round(float(np.mean(pair_u)), 4),
            "ndcg_pair_at_k": round(float(np.mean(ndcg)), 4),
            "mutual_at_k": round(float(np.mean(mutual_at)), 4),
            "no_match_rate": round(no_match / max(1, len(per_user)), 4),
            "coverage": round(len({j for top in per_user.values() for j in top}) / max(1, n), 4),
            "new_user_visibility": round(
                len({j for top in per_user.values() for j in top
                     if students[j].profile_completeness == "new"})
                / max(1, sum(s.profile_completeness == "new" for s in students)), 4
            ),
            "seconds_total": round(elapsed, 3),
            "ms_per_query": round(elapsed / max(1, len(per_user)) * 1000, 2),
            "queries": len(per_user),
        }
    return results


def print_section(title, payload):
    print(f"\n== {title} ==")
    header = f"{'scorer':30}{'P@k':>7}{'P@k mut':>9}{'pairU':>7}{'nDCG':>7}{'mutual':>8}{'nomatch':>9}{'cover':>7}{'ms/q':>7}{'newvis':>8}"
    print(header)
    for name, m in payload.items():
        print(
            f"{name:30}{m['precision_at_k_mine']:7.3f}{m['precision_at_k_mutual']:9.3f}"
            f"{m['pair_utility_at_k']:7.3f}{m['ndcg_pair_at_k']:7.3f}{m['mutual_at_k']:8.3f}"
            f"{m['no_match_rate']:9.3f}{m['coverage']:7.3f}{m['ms_per_query']:7.2f}"
            f"{m['new_user_visibility']:>8.2f}"
        )


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--n", type=int, default=300)
    ap.add_argument("--k", type=int, default=5)
    ap.add_argument("--out", default="results_peer_matching.json")
    args = ap.parse_args()

    students = build_cohort(args.n)
    labels = build_labels(students)
    scorers = build_scorers()

    payload = {
        "meta": {
            "cohort_size": args.n,
            "k": args.k,
            "synthetic": True,
            "note": "Labels are simulated. Comparisons are relative, not real accuracy.",
            "profile_mix": {
                "new": sum(s.profile_completeness == "new" for s in students),
                "sparse": sum(s.profile_completeness == "sparse" for s in students),
                "complete": sum(s.profile_completeness == "complete" for s in students),
            },
            "base_rate_mutual_acceptance": round(
                float(np.mean([v for v in _mutual(labels).values()])), 4
            ),
        },
        "overall": evaluate(scorers, students, labels, k=args.k),
        "cold_start_new_users": evaluate(scorers, students, labels, k=args.k, subset="new"),
        "sparse_profiles": evaluate(scorers, students, labels, k=args.k, subset="sparse"),
    }
    (HERE / args.out).write_text(json.dumps(payload, indent=2))
    print_section(f"overall (n={args.n}, k={args.k})", payload["overall"])
    print_section("cold start: new users", payload["cold_start_new_users"])
    print_section("sparse profiles", payload["sparse_profiles"])
    print(f"\nbase mutual-acceptance rate: {payload['meta']['base_rate_mutual_acceptance']}")


def _mutual(labels):
    return {(i, j): labels[(i, j)]["accepted"] and labels[(j, i)]["accepted"] for (i, j) in labels}


if __name__ == "__main__":
    main()
