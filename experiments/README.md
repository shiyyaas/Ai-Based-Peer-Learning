# Experiments

Two small, reproducible experiments back the research in `docs/research/`.
Both run offline on synthetic or illustrative data. Neither is a product.

## 1. `peer_matching/` — which scorer finds useful peers?

- `generate_cohort.py` — seeded synthetic cohort (default 300 students) with
  public profile fields plus two hidden attributes used only to simulate
  acceptance labels.
- `scorers.py` — random, subject-overlap, Jaccard, TF-IDF cosine, one-way
  weighted rule, reciprocal soft, strict reciprocal exchange, reverse-only cold
  start, and a reciprocal score with an exploration slot.
- `evaluate.py` — P@k (one-sided and mutual), pair utility, nDCG, mutual@k,
  coverage, no-match rate, new-user visibility, latency.
- `scaling.py` — brute-force latency by cohort size.
- `explain_example.py` — one worked "why this match" example.
- `make_chart.py` — renders the SVG figure used in R04.
- `test_scorers.py` — 10 unit tests.

```bash
cd experiments/peer_matching
python3 -m unittest test_scorers      # unit tests
python3 evaluate.py --n 300           # full benchmark, writes results_*.json
python3 scaling.py                    # writes results_scaling.csv
python3 explain_example.py            # writes explain_example.json
python3 make_chart.py                 # writes docs/research/assets/.../peer_mutual_acceptance.svg
```

Requires `numpy` and `scikit-learn`.

## 2. `programme_recommendation/` — eligibility before preference

- `catalogue.json` — eight programmes. Eligibility rules are transcribed from
  the MGU 2026 CAP prospectuses and the KEAM 2026 prospectus; institution
  names, districts and fees are explicitly illustrative.
- `eligibility.py` — three-valued rule engine (eligible / ineligible / unknown)
  with a reason and a missing-information list per rule.
- `rank.py` — explainable preference ranking over eligible programmes only,
  plus the eligibility-blind baseline used for comparison.
- `evaluate.py` — 12 crafted student profiles, 96 hand-derived expected
  verdicts, constraint-violation comparison.
- `test_eligibility.py` — 11 unit tests.

```bash
cd experiments/programme_recommendation
python3 -m unittest test_eligibility
python3 evaluate.py
```

No third-party packages are needed for experiment 2.
