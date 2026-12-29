# R14 — Is more advanced machine learning justified?

**Status:** Complete. **Decision: no, not for the MVP.** **Date:** 29 December 2026.

## Executive summary

Every advanced option considered here needs something the project does not have:
interaction labels, learning traces, or a data scale large enough to train and
evaluate. The current baselines are explainable, testable in seconds, and already
perform well enough to start a pilot.

The decision is not "never". It is "not until there is data that can show an
improvement without sacrificing explainability". Specific triggers are listed at the
end.

## Research objectives

1. Decide whether any advanced model is justified for the MVP.
2. Identify the data each option would require.
3. Define the conditions under which the decision should be revisited.

## Existing software and implementations

| Implementation | Method | Evidence | Why not now |
|---|---|---|---|
| [KAERR](https://github.com/AllminerLab/Code-for-KAERR-master) | Knowledge-aware explainable reciprocal recommendation (AAAI 2024) | E4 | Needs an interaction-derived knowledge graph |
| [FairReciprocalRecommendation](https://github.com/CyberAgentAILab/FairReciprocalRecommendation) | Two-sided fairness in matching markets | E4 | Needs observed market outcomes |
| [ReciprocalMatchLab](https://github.com/bagheri365/ReciprocalMatchLab) | Two-sided ranking with leakage-safe evaluation | E4 | Useful reference for evaluation, not for the MVP model |
| [recommenders](https://github.com/recommenders-team/recommenders) | Reference implementations of classic recommenders | E4 | Dependency weight; the baselines are already reproduced |

## Options considered

| Option | What it would add | Minimum data | Explainability | Dependency cost | Verdict now |
|---|---|---|---|---|---|
| Logistic regression on the same features | Learned weights instead of hand-set ones | A few hundred accepted/declined requests | High (coefficients) | scikit-learn (BSD-3) | **First upgrade when data exists** |
| Collaborative filtering | Patterns from who accepted whom | Thousands of interactions, many users per subject | Low–medium | Medium | Not yet |
| Learning to rank (e.g. LambdaMART) | Better ordering with many features | Thousands of impressions with relevance | Low | Medium–high | Not yet |
| Semantic embeddings for subjects | Handles synonyms and near-duplicates ("DBMS" vs "Database Systems") | None (pretrained) | Medium (nearest neighbours can be shown) | Model download, ~90 MB | Plausible, but a synonym table is cheaper first |
| Graph neural network (KAERR, MotifGNN) | Exploits structure in interaction graphs | Dense interaction graph | Low | High (PyTorch, GPU helpful) | No |
| Multi-task model (MMoE for concepts + partners) | Jointly recommends topics and partners | Learning-platform traces (knowledge concepts) | Low | High | No, and out of scope |
| Fair reciprocal recommendation (exposure-aware optimisation) | Fairness guarantees in matching markets | Interaction data plus a fairness objective | Medium | High | Conceptually relevant; exposure caps are the cheap version |
| LLM-generated explanations or matching | Fluent text | – | **Low** (can invent facts) | API cost, privacy risk | No: explanations must be rendered from components (R09) |

## Evidence

| Study / implementation | Contribution | Why it is not enough for us |
|---|---|---|
| [KAERR, AAAI 2024](https://github.com/AllminerLab/Code-for-KAERR-master) | Knowledge-aware explainable reciprocal recommendation | Needs a knowledge graph built from interaction data |
| [MMoE joint recommendation of knowledge concepts and learning partners, *Electronics* 2024](https://doi.org/10.3390/electronics13071272) | Joint modelling of concepts and partners | Needs learning-platform traces (what a student studied, when) |
| [Fair Reciprocal Recommendation in Matching Markets, RecSys 2024](https://github.com/CyberAgentAILab/FairReciprocalRecommendation) | Two-sided fairness in matching | Requires a market with observed outcomes; we have none |
| [RECON](https://doi.org/10.1145/1864708.1864747) | Reciprocal recommender with cold-start handling at 90,000 users | Scale and data we will not have |
| RiPPLE ([Potts et al. 2018](https://doi.org/10.1145/3170358.3170400)) | Reciprocal peer recommendation with role-based competency | Uses course-scoped requests and availability; its own evaluation needed a structured course |
| [Recommenders library](https://github.com/recommenders-team/recommenders) (MIT) | Reference implementations and notebooks | PyTorch-scale dependency for baselines our own code already matches in behaviour |

Published benchmarks in these papers are **not** our results, and none of them
report performance on Kerala students. Their numbers do not transfer.

## What would have to be true

| Requirement | Current state | Gap |
|---|---|---|
| Enough labels | 0 real requests | Need ≥ 500 logged requests with outcomes before fitting anything |
| Enough density per subject | No cohort yet | Need ≥ 50 interactions per active subject for CF to be meaningful |
| A frozen evaluation protocol | Defined in R07 | Must be pre-registered before any model is fitted |
| Explainability requirement | Hard product requirement | A model must expose per-feature contributions or be rejected |
| Reproducibility | Seeds, scripts and CI exist | Must extend to the model pipeline |

## The cheap order of upgrades

1. **Synonym table for subjects** (no ML): handles most near-duplicate failures at
   near-zero cost. Do this first.
2. **Logistic regression** on the existing components, once labels exist. Compare
   against the hand-weighted rule using the R07 metrics; ship only if it wins
   out-of-sample by a margin that matters and remains explainable.
3. **Embedding-based subject similarity** using `all-MiniLM-L6-v2` (Apache-2.0,
   384-dim, CPU-friendly) if synonyms and string matching still fail on real data.
   Keep the rule-based scorer as the fallback and compare.
4. **Learning to rank** only if the product has many features and thousands of
   impressions.
5. **Graph or deep models** only as a research extension, not as MVP.

## Findings

1. None of the advanced options can be evaluated with data available at launch.
2. The explainability requirement rules out several options regardless of accuracy.
3. The most valuable "AI upgrade" is not a model; it is a curated synonym table and
   a fitted logistic regression.
4. Adding PyTorch-scale dependencies would slow development and complicate
   deployment for no measured gain.

## Limitations

- This is a decision under uncertainty; a future cohort might produce labels faster
  than expected.
- No experiment was run with embeddings, so the claim that TF-IDF is "good enough"
  is based on the synthetic benchmark only.

## Recommended decisions

1. **No advanced ML in the MVP.**
2. Build a subject synonym/alias table before considering embeddings.
3. Logging from day one so a future model can be trained and evaluated.
4. Revisit when the triggers below are met.

## Triggers to revisit

| Trigger | Action |
|---|---|
| ≥ 500 logged requests with outcomes | Fit logistic regression; evaluate against the rule baseline |
| ≥ 50 interactions per active subject and stable cohort | Consider collaborative filtering as a reranker |
| Subject mismatch reported by ≥ 10% of users | Add embeddings or expand the synonym table |
| A supervisor requires a model-based contribution | Use an explainable reranker, not a new architecture; keep the baseline for comparison |

## Implementation implications

- Keep the scorer interface stable (`score(me, candidate) -> components`) so a
  learned model can be dropped in behind it.
- Store every impression and outcome; models are worthless without them.
- Pin model versions and record them in the result files if embeddings are ever
  added.

## Evidence ledger

| Source | Level | Accessed | Claim supported | Reuse |
|---|---|---|---|---|
| [KAERR (AAAI 2024) code](https://github.com/AllminerLab/Code-for-KAERR-master) | E4 | 2026-12-29 | Knowledge-aware reciprocal recommendation exists; data requirements | Repository terms |
| [MMoE joint recommendation (Electronics 2024)](https://doi.org/10.3390/electronics13071272) | E2 | 2026-12-29 | Joint concept/partner recommendation | Cite (open access) |
| [Fair Reciprocal Recommendation (RecSys 2024)](https://github.com/CyberAgentAILab/FairReciprocalRecommendation) | E4 | 2026-12-29 | Fairness in reciprocal matching | Repository terms |
| [Potts et al. 2018](https://doi.org/10.1145/3170358.3170400) | E2 | 2026-12-29 | Course-scoped reciprocal recommendation | Cite |
| [Pizzato et al. 2010](https://doi.org/10.1145/1864708.1864747) | E2 | 2026-12-29 | Scale of data used by a production reciprocal recommender | Cite |
| [all-MiniLM-L6-v2 model card](https://huggingface.co/sentence-transformers/all-MiniLM-L6-v2) | E1 | 2026-12-29 | Apache-2.0, 384-dim | Apache-2.0 |
| [recommenders library](https://github.com/recommenders-team/recommenders) | E4 | 2026-12-29 | Library scope | MIT |
