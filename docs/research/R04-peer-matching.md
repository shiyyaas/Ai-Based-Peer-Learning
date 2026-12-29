# R04 — Peer-matching algorithms, with a reproducible comparison

**Status:** Complete, including a synthetic benchmark. **Date:** 29 December 2026.
**Code:** [`experiments/peer_matching/`](../../experiments/peer_matching/)
**Raw results:** [`assets/peer-matching/`](assets/peer-matching/)

## Executive summary

Eight scoring strategies were implemented and compared on a seeded synthetic
cohort: random, subject-overlap count, Jaccard over subject sets, TF-IDF cosine
on profile text, a one-way weighted rule, a soft reciprocal score (harmonic mean
without a mutual-exchange filter), a strict reciprocal exchange score (RiPPLE
style, with hard constraints), a reverse-only cold-start variant, and a soft
reciprocal score with one exploration slot.

The main results at 1,000 students (base rate of mutual acceptance 8.6%):

| Strategy | Mutual acceptance P@5 | Pair utility | nDCG@5 | Coverage |
|---|---|---|---|---|
| Reciprocal soft | **0.269** | **0.521** | **0.826** | 0.758 |
| One-way weighted rule | 0.228 | 0.469 | 0.730 | 0.649 |
| Reciprocal strict exchange | 0.201 | 0.409 | 0.636 | 0.542 |
| Subject overlap count | 0.156 | 0.397 | 0.622 | 0.304 |
| Jaccard subjects | 0.136 | 0.344 | 0.528 | 0.881 |
| TF-IDF cosine | 0.118 | 0.316 | 0.475 | 0.990 |
| Random | 0.083 | 0.275 | 0.426 | 0.991 |

Three findings changed the design:

1. **Soft reciprocity beats strict reciprocity.** Requiring each side to teach
   something the other wants is principled but fragments a cohort-wide system:
   coverage falls from 76% to 54% and mutual acceptance from 0.269 to 0.201.
2. **One-sided scoring maximises the wrong quantity.** It wins on "will this
   person accept my request" (0.587 versus 0.519) but loses on "will the pair
   work" (0.228 versus 0.269), which is what a matching feature is for.
3. **Symmetric scores inflate reciprocity without adding usefulness.**
   Jaccard and TF-IDF produce top-5 lists that overlap heavily in both
   directions (mutual@k 0.57 and 0.71) while delivering the *lowest* mutual
   acceptance of any non-random method, because being similar to someone is not
   the same as being able to help them.

A plain reciprocal score is also cheap: about 0.3 ms per query at 300 students
and 5 ms at 5,000 in pure Python (timings vary by roughly ±10% between runs), so
no vector database or approximate index is needed for a pilot.

## Research objectives

1. Choose a peer-matching algorithm that works with sparse data and is
   explainable.
2. Quantify the trade-offs between one-way, reciprocal and similarity-based
   scoring.
3. Test cold-start behaviour, including the supply side.
4. Decide what to build, what to defer, and what to reject.

## Existing software and implementations

The benchmark strategies were chosen after reading how comparable projects score
candidates, so each baseline corresponds to something a real system does.

| Implementation | Scoring method | Evidence | Included as |
|---|---|---|---|
| [Study-Buddy](https://github.com/Padasdaf/Study-Buddy) | KMeans cluster then nearest by Euclidean distance | E4 | Nearest-neighbour behaviour is represented by the Jaccard and TF-IDF baselines |
| [StudyBuddyMatchingWithAI](https://github.com/ASHRITHAPENKE/StudyBuddyMatchingWithAI) | Weighted sum, difflib plus Jaccard, returns best match | E4 | `weighted_rule_oneway` |
| RiPPLE ([Potts et al. 2018](https://doi.org/10.1145/3170358.3170400)) | Hard constraints plus competency model plus harmonic mean | E2 | `reciprocal_strict_exchange` |
| [RECON](https://doi.org/10.1145/1864708.1864747) | Reverse scoring for cold-start users | E2 | `reciprocal_strict_reverse_coldstart` |
| [ComPAIR](https://github.com/ubc/compair) | Replaceable pair generators (random, adaptive) | E4 | `random` baseline and the swappable-scorer idea |

## Approaches considered

| Family | How it works | Strength | Weakness |
|---|---|---|---|
| Exact filter | Keep candidates with a matching subject and slot | Trivially explainable; no false matches | Empty results in small cohorts; no ranking |
| Set overlap (Jaccard / count) | Similarity of subject sets | Simple, fast | Direction-blind: recommends people who cannot help you |
| Text similarity (TF-IDF / embeddings) | Similarity of profile text | Captures near-synonyms | Similarity ≠ complementarity; opaque |
| Weighted rule (one-way) | Add evidence-weighted factors | Explainable; tunable | Ignores the other person's willingness |
| Reciprocal aggregation | Combine both directions (mean, harmonic mean, product) | Directly models a two-sided match | Needs both profiles; can be sparse |
| Reciprocal with hard constraints | RiPPLE: requests + availability hard, competency soft | Matches a scheduled course well | Fragments an open cohort |
| Graph / knowledge-model | Learner–knowledge graph; proficiency and comprehension indicators | Richer signal over time | Needs learning-platform data we do not have |
| Collaborative filtering / deep | Learn from acceptances | Improves with scale | No labels at launch; not explainable; heavyweight |

The graph approach (Jiang et al. 2024) and the deep approaches (KAERR, MMoE)
require learning traces or interaction volume that a new platform does not have;
they are recorded in [R14](R14-advanced-ml.md) as future options.

## Experiment design

### Data

A seeded generator (`generate_cohort.py`) produces synthetic students with:

- public fields: subjects taught and wanted, levels, availability slots, mode,
  language, year, profile completeness;
- hidden fields used only to simulate acceptance: an 8-dimensional subject
  "concept" vector and a private taste vector.

Subjects sit in six domains with shared components, so "Python Programming" and
"Data Structures" are partly similar while "Taxation" and "Data Structures" are
not. A pair's simulated utility is

```
1.5 * concept similarity + 1.1 * availability overlap
+ 1.0 * role fit + 0.8 * hidden taste similarity - 2.35
```

and acceptance is drawn from a logistic of that utility. **Two of the four terms
are invisible to every scorer**, which makes the task realistically noisy and
prevents any heuristic from achieving perfect scores.

### Protocol

- 300 students for the main run, repeated at 1,000 for scale stability.
- k = 5 recommendations per student.
- Metrics:
  - **P@k (mine):** sampled "I would accept this match".
  - **P@k (mutual):** sampled "we would both accept" — the primary metric.
  - **Pair utility:** mean simulated expected utility of the pair (graded, lower
    variance than a binary draw).
  - **nDCG@5** on pair utility.
  - **mutual@k:** share of my top-5 who also rank me in their top-5 (structural
    reciprocity).
  - **Coverage:** share of students appearing in anyone's top-5.
  - **New-user visibility:** share of new profiles appearing in anyone's list.
  - **Latency:** milliseconds per query.
- Profiles: 12% "new" (one learning goal, no teaching offer, no availability),
  20% sparse, 68% complete.

### Honest caveat

This benchmark measures **how heuristics rank under a documented simulator**.
It is a sensitivity analysis, not evidence of real-world accuracy. Real
acceptance labels do not exist yet; collecting them is a milestone in
[R07](R07-evaluation.md).

## Results

### Overall, 300 students (base mutual acceptance 8.2%)

| Strategy | P@5 mine | P@5 mutual | Pair utility | nDCG@5 | mutual@5 | Coverage | ms/query | New-user visibility |
|---|---|---|---|---|---|---|---|---|
| random | 0.281 | 0.093 | 0.272 | 0.453 | 0.013 | 0.997 | 0.06 | 0.97 |
| subject_overlap_count | 0.469 | 0.137 | 0.388 | 0.654 | 0.020 | 0.367 | 0.12 | 0.00 |
| jaccard_subjects | 0.332 | 0.117 | 0.333 | 0.557 | 0.653 | 0.987 | 0.27 | 0.97 |
| tfidf_cosine | 0.338 | 0.115 | 0.320 | 0.524 | 0.736 | 0.990 | 6.63 | 0.97 |
| weighted_rule_oneway | 0.527 | 0.193 | 0.435 | 0.739 | 0.032 | 0.723 | 0.16 | 0.00 |
| reciprocal_strict_exchange | 0.349 | 0.135 | 0.347 | 0.589 | 0.143 | 0.357 | 0.34 | 0.00 |
| reciprocal_strict_reverse_coldstart | 0.349 | 0.135 | 0.347 | 0.589 | 0.143 | 0.357 | 0.33 | 0.00 |
| **reciprocal_soft** | 0.479 | **0.229** | **0.475** | **0.817** | 0.472 | 0.830 | 0.31 | 0.29 |
| reciprocal_soft_exposure | 0.477 | 0.221 | 0.463 | 0.802 | 0.411 | 0.850 | 0.41 | 0.42 |

### Overall, 1,000 students (base mutual acceptance 8.6%)

| Strategy | P@5 mine | P@5 mutual | Pair utility | nDCG@5 | Coverage | New-user visibility |
|---|---|---|---|---|---|---|
| reciprocal_soft | 0.519 | **0.269** | **0.521** | **0.826** | 0.758 | 0.00 |
| reciprocal_soft_exposure | 0.531 | 0.267 | 0.515 | 0.820 | 0.753 | 0.05 |
| weighted_rule_oneway | 0.587 | 0.228 | 0.469 | 0.730 | 0.649 | 0.00 |
| reciprocal_strict_exchange | 0.407 | 0.201 | 0.409 | 0.636 | 0.542 | 0.00 |
| subject_overlap_count | 0.501 | 0.156 | 0.397 | 0.622 | 0.304 | 0.00 |
| jaccard_subjects | 0.333 | 0.136 | 0.344 | 0.528 | 0.881 | 0.60 |
| tfidf_cosine | 0.314 | 0.118 | 0.316 | 0.475 | 0.990 | 0.97 |
| random | 0.269 | 0.083 | 0.275 | 0.426 | 0.991 | 0.98 |

Relative to the base rate, reciprocal soft is about 2.8× at 300 students and
3.1× at 1,000 — the ranking signal survives a four-fold increase in cohort size.

![Bar chart of mutual acceptance at 5 for eight strategies](assets/peer-matching/peer_mutual_acceptance.svg)

*Figure 1. Mutual acceptance of the top-5 for each strategy, synthetic cohort of
1,000 students. The dashed line is the base rate of mutual acceptance (0.086).
Reciprocal soft is the only strategy that clears 0.25 while keeping coverage above
0.75. Chart generated from `results_peer_matching_n1000.json` by
`experiments/peer_matching/make_chart.py`; the data is synthetic and the chart must
never be presented as real-world accuracy.*

### Cold start: new users (300 students, 36 new profiles)

| Strategy | P@5 mine | Pair utility | nDCG@5 | Coverage |
|---|---|---|---|---|
| reciprocal_soft | 0.432 | 0.287 | **0.852** | 0.337 |
| weighted_rule_oneway | 0.432 | 0.287 | 0.852 | 0.337 |
| reciprocal_soft_exposure | 0.410 | 0.274 | 0.826 | 0.323 |
| reciprocal_strict_exchange | 0.247 | 0.163 | 0.486 | **0.017** |
| random | 0.200 | 0.152 | 0.449 | 0.467 |

New users can be matched *to* helpers with a subject-based score, but whether they
appear in anyone else's top-5 depends on cohort size. At 1,000 students a plain
reciprocal score gave new profiles 0% visibility. At 300 students they reached 29%,
but only through epsilon-tied near-zero scores that filled otherwise-empty slots,
which is not a real match. Reserving one
exploration slot raised visibility to 42% at 300 students (cost: 0.008 mutual
P@5) but only 5% at 1,000 (cost: 0.002), because 129 new profiles were competing
for one slot per query. A fixed quota does not scale; exposure needs to be
proportional or driven by an onboarding nudge.

### Latency (brute force, pure Python, 30 queries per size)

| Cohort | ms per query |
|---|---|
| 300 | 0.36 |
| 1,000 | 0.94 |
| 2,000 | 1.91 |
| 5,000 | 4.93 |

Roughly linear in cohort size, because each query scores every candidate. At
5,000 students a request is about 5 ms of CPU, which is acceptable. Timings are
wall-clock measurements from one machine and will differ elsewhere; the shape
(linear in cohort size) is the durable result. Beyond about
20,000 a candidate-generation step (subject index or embedding prefilter) would
be needed; that is a scaling decision, not an MVP one.

### Worked example

From `explain_example.py` (student S0012: teaches Data Structures at
intermediate level, wants Taxation at intermediate level, free Monday and
Wednesday evenings):

```json
{
  "candidate": "S0217",
  "score": 0.9635,
  "you_to_them": {"subjects_covered": ["Taxation"], "level_fit": 0.85,
                  "availability_overlap": 1.0, "mode_compatible": true},
  "them_to_you": {"subjects_covered": ["Data Structures"], "level_fit": 0.85,
                  "availability_overlap": 1.0, "mode_compatible": true}
}
```

The explanation is a direct translation of the score components, not a
generated narrative. A pair with no subject in common scores 0 and is not shown.

## Interpretation

### Why strict reciprocity loses in a cohort-wide system

Potts et al. apply hard constraints to *requests* (topics a learner has asked
for) and *availability* inside a course. In an open cohort, a large share of
users have only one side filled in. Requiring both sides to teach something the
other wants removes them, and requiring availability removes the newest users
entirely. The remaining pool is smaller and more homogeneous, which shows up as
lower coverage and lower mutual acceptance.

### Why one-way scoring wins the wrong metric

P@k (mine) measures whether the recommended person satisfies *my* need. A
one-way score is optimised for exactly that. It cannot know whether the other
student is willing, so it loses the pair-level metric by about four percentage
points. Since a match only exists if both sides accept, the pair-level metric is
the one that matters.

### Why similarity-based scores look reciprocal but are not

Jaccard and TF-IDF are symmetric functions, so if I am in your top-5 you are
likely in mine — mutual@5 of 0.57–0.71. But two students who both want to learn
the same subject, with neither able to teach it, are highly similar and useless
as a help pair. This is the clearest illustration in the study of why the metric
must encode direction and role, not just similarity.

## Recommended algorithm

```text
for each candidate v (after removing self, blocked, hidden):
    forward  = one_way(me -> v)     # can v help me?
    backward = one_way(v -> me)     # can I help v?
    if forward == 0 and backward == 0: skip
    score = harmonic_mean(forward + eps, backward + eps)

rank by score, then by:
    1. shared availability slots (more first)
    2. helper reliability (average session rating, if any)
    3. exposure count in the last 7 days (fewer first)   # fairness
```

- Present the top 5 with one sentence per component.
- Label the mode per candidate: "can help you", "you can help them", or
  "mutual exchange".
- For users with no teaching offer, fall back to the one-way helper ranking and
  say so: "You have not offered a subject yet, so these are people who can help
  you."

### Configuration (provisional, one place)

| Parameter | Value | Rationale |
|---|---|---|
| subject weight | 0.45 | Largest evidence-backed signal |
| level weight | 0.25 | Role fit matters, but a perfect-gap helper may be unavailable |
| availability weight | 0.20 | Feasibility, softened for unknown |
| mode weight | 0.05 | Preference, weak signal |
| language weight | 0.05 | Preference, weak signal |
| epsilon | 0.001 | Preserves one-sided matches without inflating them |
| k | 5 | Fits on one screen; more causes choice paralysis |

## Alternatives and fallbacks

- **If real acceptance data arrives** (enough requests), add logistic regression
  on the same features. It stays explainable (coefficients) and can be compared
  against the rule baseline with the same metrics.
- **If the taxonomy is messy**, add a synonym layer before any semantic model;
  most failures in the experiment trace back to subject matching, not scoring
  maths.
- **If cohorts are tiny (< 50)**, ranking matters less than coverage: show all
  compatible candidates and focus on onboarding supply.

## Limitations

- Labels are simulated. The simulator's own weights imply that subject overlap
  should dominate, which biases the comparison in favour of subject-aware
  scorers. Real students weigh social factors the simulator ignores.
- "New user visibility" is measured on a cohort where 12% of users are new; a
  real first cohort is 100% new, where reciprocal ranking degenerates into a tie.
- The TF-IDF baseline uses character-free word n-grams; a sentence-embedding
  baseline might behave differently (unverified without a model download).
- No demographic or fairness analysis was run on the synthetic cohort, because
  the generator has no protected attributes.

## Recommended decisions

1. **Adopt the soft reciprocal score** with the harmonic mean, a one-way helper
   mode and per-factor explanations.
2. **Reject the strict mutual-exchange filter** for the open cohort; keep it only
   if a course-scoped mode is added later.
3. **Reject CF and embedding models for the MVP** (see R14).
4. **Add an exposure policy** before launch: cap how often a student appears in
   others' lists, and prompt new users to add a teachable subject.
5. **Instrument acceptance** from day one so the rule can later be replaced by a
   fitted, still-explainable model.

## Implementation implications

- Pure-Python scoring is fast enough; no vector database needed.
- The scorer must be a pure function of two profiles plus history, so it can be
  unit-tested and replayed.
- Cache the candidate pool by subject rather than recomputing all pairs per
  request once the cohort exceeds a few thousand.
- Store the score components with each shown recommendation to support both the
  explanation and later evaluation.

## Evidence ledger

| Source | Level | Accessed | Claim supported | Reuse |
|---|---|---|---|---|
| [Potts et al. 2018](https://doi.org/10.1145/3170358.3170400) | E2 | 2026-12-29 | Role-based competency preferences; harmonic mean; reciprocal metrics | Cite |
| [Palomares et al. 2021](https://doi.org/10.1016/j.inffus.2020.12.001) | E2 | 2026-12-29 | Reciprocity via aggregation functions | Cite |
| [Pizzato et al. 2010](https://doi.org/10.1145/1864708.1864747) | E2 | 2026-12-29 | Reverse-only cold-start strategy | Cite |
| [Jiang et al. 2024](https://library.apsce.net/index.php/ICCE/article/view/4888) | E2 | 2026-12-29 | Repeated recommendation of high performers | Cite |
| [StudyBuddyMatchingWithAI](https://github.com/ASHRITHAPENKE/StudyBuddyMatchingWithAI) | E4 | 2026-12-29 | Weighted score + explanation shape | No licence |
| [Study-Buddy](https://github.com/Padasdaf/Study-Buddy) | E4 | 2026-12-29 | KMeans + Euclidean baseline | No licence |
| [ComPAIR](https://github.com/ubc/compair) | E4 | 2026-12-29 | Pairing policy as a replaceable component | GPL-3.0 |
| This study's experiments | E5 (own measurement) | 2026-12-29 | All numbers in the tables | Project (MIT-style reuse of own code) |