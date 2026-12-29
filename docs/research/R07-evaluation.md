# R07 — How to evaluate this without misleading anyone

**Status:** Complete as a protocol. No real-user evaluation has been run.
**Date:** 29 December 2026.

## Executive summary

Three different things need evaluating, and they must never be reported as one
number:

1. **Eligibility correctness** — deterministic; measured against a hand-built
   golden set. Already done: 96/96 cells in [R06](R06-college-recommendation.md).
2. **Recommendation quality** — ranking behaviour; needs labels. At launch we
   have none, so evaluation proceeds in stages, each labelled for what it can and
   cannot support.
3. **Product usefulness** — whether students complete the task and come back;
   measured with task tests and activation metrics, not with ranking metrics.

The most common failure in student projects is to report a synthetic precision
number as if it were real accuracy. This protocol makes that impossible: every
result table must state its label source and its sample size, and synthetic runs
carry the word "simulated" in the caption.

## Research objectives

1. Define metrics appropriate to reciprocal matching and to rule-based
   eligibility.
2. Specify a staged evaluation ladder that fits a BCA timeline.
3. Give sample-size guidance so a pilot can detect a difference or admit it
   cannot.
4. List the biases and leakage risks specific to this problem.

## Existing software and implementations

| Implementation | Evaluation practice | Evidence | What we take or avoid |
|---|---|---|---|
| RiPPLE ([Potts et al. 2018](https://doi.org/10.1145/3170358.3170400)) | Reciprocality (mutual top-k precision), coverage, quality, scalability | E2 | Take all four metric families |
| [RECON](https://doi.org/10.1145/1864708.1864747) | Success rate and recall on held-out interactions | E2 | Take the held-out design; we have no interactions yet |
| [StudyBuddyMatchingWithAI](https://github.com/ASHRITHAPENKE/StudyBuddyMatchingWithAI) | Unit tests only; no ranking evaluation | E4 | Avoid: tests without quality measurement |
| [Study-Buddy](https://github.com/Padasdaf/Study-Buddy) | No evaluation | E4 | Avoid |
| [Avanti college-predictor](https://github.com/avantifellows/college-predictor) | Data audits and cross-checks against independent sources | E4 | Take: audit-ledger discipline for eligibility data |

## Metric definitions

### Peer matching

| Metric | Definition | Why it is here | Failure it prevents |
|---|---|---|---|
| P@k (mutual) | Share of top-k pairs where both sides would accept | Closest available proxy for a useful match | Optimising for one side only |
| Pair utility | Mean simulated or rated utility of top-k | Lower variance than binary labels | Over-reading a noisy 0/1 result |
| nDCG@k | Graded ranking quality | Rewards ordering, not just membership | "Good items somewhere in the list" |
| Coverage | Share of students appearing in someone's top-k | Measures whether the system works for everyone | Winner-takes-all exposure |
| No-match rate | Share of users shown nothing | Measures empty states | Silent exclusion |
| New-user visibility | Share of new profiles shown to anyone | Cold-start supply | Users who never receive contact |
| Mutual@k | Share of my top-k who also rank me | Structural reciprocity | Similarity masquerading as reciprocity |
| Latency (ms/query) | Time to produce a list | Feasibility | Unusable product |

Mutual acceptance is the primary metric. Precision on the requesting side alone
systematically rewards selfish ranking, as shown in [R04](R04-peer-matching.md).

### Eligibility

| Metric | Definition | Result so far |
|---|---|---|
| Verdict accuracy | Agreement with hand-derived expectations on a golden set | 96/96 (R06) |
| False-eligible rate | Cases where the engine says eligible but the rule fails | 0 observed; the target is 0 |
| Unknown rate | Share of programme-student pairs with an unresolved rule | 0–7 of 8 per profile in R06 |
| Provenance completeness | Share of records with source URL, date, academic year | 8/8 rules, 0/8 verified fees |
| Freshness | Share of records inside their validity window | Not yet applicable |

A false eligible is the most damaging error in the whole product: a student
builds a preference list around a programme they cannot enter. It should be
treated as a release blocker, not a metric to trade off.

### Product

| Metric | Definition | Target to be set after the first pilot |
|---|---|---|
| Activation | Profile completed to the minimum (subject + level + visibility) | — |
| Request rate | Requests sent per activated user per week | — |
| Acceptance rate | Accepted / sent requests | — |
| Session completion | Accepted connections that report a meeting | — |
| Return rate | Users active in week 2 and week 4 | — |
| Task success | Share of users completing "find an eligible programme" unaided | — |
| Trust rating | Post-task question: "how confident are you in this answer?" | — |

## The staged ladder

| Stage | Labels | What it can support | What it cannot support | Status |
|---|---|---|---|---|
| S0 Golden set | Hand-derived, per rule | Eligibility correctness | Anything about students | **Done** |
| S1 Synthetic | Simulated acceptance | Relative ranking behaviour, latency, coverage | Real accuracy; user preference | **Done** (R04) |
| S2 Judged relevance | 2 independent raters score top-5 for 30 profiles | Plausibility, inter-rater agreement | Acceptance; learning | Not started |
| S3 Pilot | Real requests and responses | Acceptance@k, coverage, cold start | Learning outcomes | Not started |
| S4 Comparative study | Randomised or matched design | Whether the recommender causes better outcomes | Generality | Out of scope |

### S2 in detail (cheap and high value)

- 30 synthetic-but-realistic profiles.
- Each rater sees a profile and 5 recommended peers without scores, and rates
  each pair 0–2 for "would this pair plausibly help each other?".
- Two raters, independent; report Cohen's kappa. Below 0.4 the task itself is
  ill-defined and the rubric needs rewriting before any model comparison.
- Report agreement and disagreements, not just the mean.

### S3 in detail (pilot)

- Run in one department or one class cohort for 4 weeks.
- Log every impression, request, acceptance and decline.
- Primary comparison: reciprocal ranking versus a random ordering of compatible
  candidates, assigned per user. This isolates the ranking effect from the
  effect of simply having the feature.
- Report acceptance@5 with confidence intervals, plus coverage and new-user
  visibility.

## Sample size

Approximate two-proportion sample size (α = 0.05 two-sided, power 0.80), per arm:

| Baseline acceptance | Target | Requests per arm |
|---|---|---|
| 20% | 25% | ~1,090 |
| 20% | 28% | ~440 |
| 20% | 30% | ~290 |
| 30% | 40% | ~350 |

A pilot in one department will not reach 290 requests per arm quickly. Two honest
options: (a) pre-register a smaller effect as exploratory and report it as such,
or (b) run the comparison at the pair level with enough impressions and use a
paired design. Do not run an underpowered test and describe a 3-point difference
as an improvement.

For eligibility, the sample is the rule set, not users: every programme × every
profile archetype is a test case, and the target is complete coverage of rule
types rather than a random sample.

## Biases and leakage specific to this project

| Risk | How it appears | Mitigation |
|---|---|---|
| Tuning and testing on the same synthetic labels | Inflated scores that do not transfer | Report synthetic results as sensitivity only; never tune weights on the pilot data used to evaluate |
| Popularity/exposure feedback | The same students get chosen, so they get chosen more | Exposure caps; measure coverage and new-user visibility |
| Position bias | Users accept what is on top | Randomise position within the top-5 in the pilot, or log position and correct |
| Similarity mistaken for usefulness | Symmetric scores look reciprocal | Report mutual acceptance, not mutual@k alone (R04) |
| Cherry-picked k | Reporting whichever k looks best | Fix k = 5 before running; report k = 3 and 10 as sensitivity |
| Selection bias in raters | Raters are the developers | Independent raters, or at least disclose who rated |
| Data staleness | Old rules scored as current | Evaluation dataset records `academic_year`; expired rows excluded |
| Survivorship in interviews | Only engaged students are interviewed | Recruit at least two non-adopters |

## Reporting template

Every result section must contain:

1. **Label source** (hand-derived / simulated / judged / observed).
2. **Sample size** and how it was chosen.
3. **Split** and random seed where applicable.
4. **Metric table with confidence intervals**, not just point estimates.
5. **Error analysis**: at least three concrete failing cases.
6. **What this result does not show.**
7. **Reproduction command** or file path.

## What we will not claim

- No claim of improved grades or learning outcomes without a controlled study.
- No claim of "prediction accuracy" for admission.
- No claim that a synthetic benchmark represents Kerala students.
- No claim of novelty for features that exist in Knack, Schoolhouse, Unibuddy or
  Career Prayanam.

## Findings

1. Three evaluations are needed and must be reported separately: eligibility
   correctness, ranking quality, and product usefulness.
2. Label scarcity is the limiting factor; the staged ladder lets each stage be
   honest about what it supports.
3. Reciprocal metrics must include coverage and new-user visibility, or the
   evaluation will miss the failure mode that matters most in a small cohort.
4. A false eligible is a release blocker, not a trade-off.
5. A pilot in one department cannot detect small effects; the analysis plan must
   say so in advance.

## Limitations

- No evaluation beyond S1 has been run.
- The sample-size guidance is an approximation for independent proportions; real
  acceptance is clustered by user and by subject, which requires a different
  analysis.
- Inter-rater agreement has not been measured because no raters have been recruited.

## Recommended decisions

1. Use the three-track evaluation (eligibility, ranking, product) with separate
   reporting.
2. Make false-eligible a release blocker.
3. Run S2 before S3; it is cheap and catches a bad rubric early.
4. Fix k and metrics before any pilot; publish the analysis plan.
5. Keep synthetic results clearly labelled forever, including in the final
   report and any slides.

## Implementation implications

- Log impressions, requests, acceptances and declines from day one; without
  impressions, acceptance@k cannot be computed.
- Store the score components with each impression so post-hoc analysis does not
  need to recompute them.
- Add a `label_source` field to any evaluation table in code or docs.
- Build the golden-set test into CI so a rule change cannot silently regress.

## Evidence ledger

| Source | Level | Accessed | Claim supported | Reuse |
|---|---|---|---|---|
| [Potts et al. 2018](https://doi.org/10.1145/3170358.3170400) | E2 | 2026-12-29 | Reciprocal precision, coverage, scalability, quality metrics | Cite |
| [Deschênes 2020](https://link.springer.com/article/10.1186/s41239-020-00219-w) | E2 | 2026-12-29 | Evaluate beyond accuracy; user studies and online experiments | Open access |
| [Abdi et al. 2020](https://dl.acm.org/doi/10.1145/3375462.3375520) | E2 | 2026-12-29 | Explanations can help or hurt engagement and perceived fairness | Cite |
| [Pizzato et al. 2010](https://doi.org/10.1145/1864708.1864747) | E2 | 2026-12-29 | Success rate and recall as reciprocal metrics; cold-start measurement | Cite |
| [R04](R04-peer-matching.md), [R06](R06-college-recommendation.md) | E5 (own) | 2026-12-29 | Baseline numbers and golden-set result | Project |
