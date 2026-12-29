"""Measure brute-force latency of the recommended reciprocal scorer.

Run: python3 scaling.py
Writes results_scaling.csv (cohort size, ms per query).
"""

import csv
import time
from pathlib import Path

from generate_cohort import build_cohort
from scorers import ReciprocalSoft

SIZES = [300, 1000, 2000, 5000]
QUERIES = 30


def main():
    rows = []
    for n in SIZES:
        cohort = build_cohort(n)
        public = [s.public_view() for s in cohort]
        scorer = ReciprocalSoft()
        start = time.perf_counter()
        for i in range(min(QUERIES, n)):
            scorer.rank(public[i], public[:i] + public[i + 1:], k=5)
        elapsed = time.perf_counter() - start
        per_query = elapsed / min(QUERIES, n) * 1000
        rows.append({"cohort_size": n, "queries": min(QUERIES, n), "ms_per_query": round(per_query, 2)})
        print(f"n={n:5d}  {per_query:8.2f} ms/query  (brute force, Python)")

    out = Path(__file__).with_name("results_scaling.csv")
    with out.open("w", newline="") as fh:
        writer = csv.DictWriter(fh, fieldnames=["cohort_size", "queries", "ms_per_query"])
        writer.writeheader()
        writer.writerows(rows)


if __name__ == "__main__":
    main()
