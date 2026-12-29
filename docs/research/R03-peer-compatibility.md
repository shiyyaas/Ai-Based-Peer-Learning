# R03 — What makes a peer compatible, and how the profile represents it

**Status:** Complete. **Date:** 29 December 2026.

## Executive summary

- Peer compatibility is not one thing. Four modes appear in the literature and in
  products: help-seeking, help-giving (tutoring), reciprocal exchange, and
  study partnership. They need different signals and different UI.
- Direction matters. "Teaches Data Structures" and "wants to learn Data
  Structures" are different facts about a person, and a match is a statement
  about a *pair*, not about either individual.
- Three signals have direct evidence: subject/topic match, availability overlap,
  and a competency relationship (the helper should be ahead of the learner, but
  not so far ahead that explanation is impossible). Two more are plausible but
  unevidenced: personality/learning-style similarity and language preference.
- Personality and gender should not be used as similarity features. One inspected
  student project encodes gender as a numeric distance; that is both
  methodologically meaningless and ethically indefensible in a student-facing
  product.
- Missing data must be treated as *unknown*, not as *incompatible*. Our own
  experiment shows that requiring availability kills cold-start users, who have
  not filled it in yet.
- The recommended representation is a small typed profile plus a canonical
  subject taxonomy with aliases, a per-subject level, an availability grid and
  explicit visibility controls.

## Research objectives

1. Define the compatibility construct and its modes.
2. Choose profile fields with evidence, not intuition.
3. Specify how missing, ambiguous and conflicting data are handled.
4. Produce a schema and a scoring function that can be explained.

## Method

- Literature: reciprocal recommender review (Palomares et al. 2021), RiPPLE
  reciprocal peer recommendation (Potts et al. 2018), RECON cold start (Pizzato
  et al. 2010), learner-partner recommendation with an open learner model
  (Nguyen et al. 2019; Jiang et al. 2024).
- Code inspection of three study-buddy implementations and two peer-tutoring
  products (R01).
- Our own scorer ablation in [R04](R04-peer-matching.md).

## Existing software and implementations

| Implementation | Compatibility model | Evidence | What we take or avoid |
|---|---|---|---|
| [Study-Buddy](https://github.com/Padasdaf/Study-Buddy) | Per-course KMeans; Euclidean distance over label-encoded gender, study time, personality, learning style | E4 | Avoid: label encoding, gender, one-directional profile |
| [StudyBuddyMatchingWithAI](https://github.com/ASHRITHAPENKE/StudyBuddyMatchingWithAI) | Weighted sum of goal string similarity, exact study-time/type match, Jaccard personality | E4 | Take: configurable weights and matched/conflicting explanations |
| [skill_swap](https://github.com/sahilppatel1807/skill_swap) | Skill ownership plus request; no ranking | E4 | Take: per-subject offer/request; avoid: no learning goal on the requester |
| RiPPLE ([Potts et al. 2018](https://doi.org/10.1145/3170358.3170400)) | Hard constraints on requests/availability; role-based competency preferences; harmonic mean | E2 | Take: role model and harmonic aggregation; soften the hard constraints |
| [RECON](https://doi.org/10.1145/1864708.1864747) | Learned reciprocal compatibility with reverse scoring for new users | E2 | Take: reverse-only cold-start idea |

## Findings

### 1. There are four modes, and they are not interchangeable

| Mode | Who benefits | Evidence | Design consequence |
|---|---|---|---|
| **Help-seeking** (I need a helper) | Learner | Knack's request model; Jiang et al. helper recommendation | One-way ranking is valid; the learner chooses |
| **Help-giving** (I can help) | Helper (learning by teaching) | Topping: tutors gain too | Needs a low-commitment inbox and a cap on requests |
| **Reciprocal exchange** (I teach X, you teach Y) | Both | Potts et al. harmonic-mean reciprocal score | Highest-value match type, but rarer |
| **Study partnership** (same subject, similar level) | Both | Byl & Topping: reciprocal mentoring improves social integration | Similarity, not complementarity; separate ranking logic |

A single "match score" that silently mixes these four produces unexplainable
results. The product should let the student pick a mode, and the scorer should
switch one-way versus reciprocal aggregation accordingly.

### 2. Direction is the core data-modelling decision

Potts et al. formalise three roles with competency preferences: a learner may
prefer a partner around 30 points *above* them (seek support), around 10 points
*below* (provide support), or similar (study partner). This maps directly to a
profile with, per subject: *level* and *intent* (`can_teach` / `want_to_learn` /
`study_together`).

A one-directional profile ("skills I have") cannot express a request, which is
why the skill_swap repository models `Skill` owned by a user plus a `Request`
that names the skill and the two users. That is sufficient for a marketplace but
not for ranking, because the requested side has no stated learning goal.

### 3. Competency gap: enough, not maximal

Every inspected implementation gets this wrong in some way:

- Study-Buddy (Waterloo) clusters students by course and returns the *nearest*
  five by Euclidean distance on categorical traits. Nearest means most similar,
  which produces study partners but never a helper who is ahead.
- StudyBuddyMatchingWithAI compares study time and study type by equality and
  goals by string similarity. A student who knows more than you is neither
  rewarded nor penalised.
- RiPPLE's `joint competency` term requires the pair's combined competency to
  exceed a threshold τ, with a logistic softening parameter α, so that sparse
  cohorts still produce pairings instead of orphans.

Recommended: a role-aware level gap with a plateau. `beginner` helped by
`intermediate` or `advanced` scores high; `advanced` helped by `beginner` scores
below zero (a mismatch, not an insult); same level scores moderately for study
partnership. Our implementation uses 1.0 / 0.85 / 0.45 / −0.6 for gaps of ≥2, 1,
0 and <0 (see `experiments/peer_matching/scorers.py`).

### 4. Availability is a feasibility constraint, but "unknown" is not "never"

RiPPLE treats availability as a hard constraint because its sessions are scheduled
inside a course. Our experiment shows the cost of copying that rule into a
cohort-wide product: for new users with no availability set, the strict variant
had 1.7% coverage and a mutual-acceptance score of 0.021 versus 0.068 for the
soft variant, because everything scored zero.

Recommendation: availability enters as a *score component* when both sides have
it, and as a *prompt* ("add your free slots to improve matches") when they do
not. Only an explicit "I am not available this month" or a blocking relationship
should remove a candidate.

### 5. Signals we reject

| Signal | Why it is tempting | Why we reject it |
|---|---|---|
| Gender similarity | Present in Study-Buddy's feature vector | No evidence it improves learning; creates discriminatory ranking; DPDP treats it as personal data with no purpose here |
| Personality quiz similarity | Study-Buddy and StudyBuddyMatchingWithAI both use it | No validated evidence that personality similarity improves peer learning; adds a sensitive-data collection burden |
| GPA as a match feature | Simple proxy for competence | Punishes students who need help most; leaks academic records; DPDP data-minimisation conflict |
| Learning-style labels (VARK) | Familiar to teachers | The learning-styles hypothesis is contested; collecting it adds sensitivity without evidence |
| Free-text-only profiles | Easy to collect | Unstructured, hard to filter, invites contact details in text |

These are product decisions grounded in evidence absence plus risk, not claims
that the signals are proven harmful.

### 6. Language and mode

Kerala students mix Malayalam and English, and a helper who cannot explain in the
student's comfortable language is less useful. Language is therefore a soft
preference with an explicit "mixed" option rather than a filter. Mode
(online / in person / either) is a soft preference; "either" is compatible with
both.

## Proposed profile schema

```text
student
  id, display_name, institution_id?, year_of_study?, created_at
  languages[]            # english | malayalam | mixed
  preferred_mode          # online | in_person | either
  visibility              # discoverable | connections_only | hidden
  max_requests_per_week?  # helper load cap

availability_slot          # (student_id, weekday, part_of_day)
  weekday, part_of_day     # mon..sun x morning/afternoon/evening

subject                    # canonical taxonomy
  id, name, aliases[], domain, parent_id?

student_subject            # the join that carries direction and level
  student_id, subject_id
  intent                   # can_teach | want_to_learn | study_together
  level                    # beginner | intermediate | advanced
  evidence?                # free text, optional: "completed semester 3"
  verified?                # boolean, only if a coordinator verified it

connection_request
  id, from_student, to_student, subject_id, message, status, created_at, expires_at
  status                   # pending | accepted | declined | expired | cancelled

block
  blocker_id, blocked_id, created_at
```

Design notes:

- `intent` is per subject, not per user. A student can teach DBMS and want to
  learn Statistics.
- `level` uses three anchors rather than a 1–10 scale, because self-assessed
  fine-grained levels are not reliable. Anchors: "I am just starting", "I have
  done a course and can do exercises", "I can solve problems and explain them".
- `verified?` exists so a department could later vouch for a tutor, matching what
  Schoolhouse does with certification (E3). It is not in the MVP.
- No date of birth, no marks, no gender, no photo required.

### Representing ambiguity

| Situation | Naive handling | Correct handling |
|---|---|---|
| Student has no availability | Treated as never free | Unknown: score 0.5 and prompt to add slots |
| Student names a subject not in the taxonomy | Dropped | Offer closest matches; store raw text; flag for taxonomy addition |
| Two students both want to learn the same subject and neither teaches it | Scored 0 and hidden | Offer as "study partner" mode with a clearly different explanation |
| Conflicting intent (A teaches X to B, B also teaches X to A) | Averaged silently | Rank as study partnership; explain "you both know some X" |
| Blocked pair | Filtered late | Filtered before scoring, never shown, never counted in coverage |

## Compatibility function (recommended baseline)

For a learner *u* and candidate *v*:

```
one_way(u, v) = 0.45 * covered_fraction(u.learns, v.teaches)
              + 0.25 * max(0, level_fit(u.level, v.level))
              + 0.20 * availability_overlap(u, v)      # 0.5 if either unknown
              + 0.05 * mode_compatible(u, v)
              + 0.05 * language_compatible(u, v)

reciprocal(u, v) = 0 if neither direction > 0
                 = harmonic_mean(one_way(u, v), one_way(v, u)) + epsilon
```

- `covered_fraction` = share of the learner's wanted subjects that the candidate
  teaches. Exact subject ids after alias resolution.
- Harmonic mean, not arithmetic, because it penalises one-sided pairs (Potts et
  al. make the same choice for the same reason).
- The epsilon prevents a legitimate one-sided match from being ranked at exactly
  zero; the UI, not the score, decides whether to label it "helper" or "exchange".

Weights are provisional. They are exposed in one place so that R07's experiment
can tune them, and each component maps to one sentence in the explanation.

## Comparison with alternatives

| Approach | Explainability | Cold start | Coverage | Evidence | Decision |
|---|---|---|---|---|---|
| Exact filter on subject + availability | High | None (empty result) | Low | RiPPLE-style, in-course | Rejected as sole method |
| Weighted one-way rule | High | Medium | Medium | Our experiment | Kept as helper mode |
| Reciprocal harmonic (soft) | High | Low without mitigation | High | Potts et al.; our experiment | **Recommended default** |
| Reciprocal harmonic (strict mutual exchange) | High | Very low | 54% in our test | Potts et al. in a course context | Rejected for cohort-wide use |
| Embedding similarity on free text | Low–medium | Medium | High | Common in industry | Deferred (R14) |
| Collaborative filtering | Low | None | Medium once dense | Classical RecSys | Not possible without interaction history |

## Limitations

- No evidence from Kerala students about whether availability, language or
  institution proximity dominate. This must be measured (R02 assumptions A1–A3).
- The level labels are ordinal but the gap function is hand-set, not learned.
- The schema assumes a canonical subject taxonomy that does not yet exist; it
  must be built and versioned (see R05 and R12).

## Recommended decisions

1. Adopt the typed profile above; require subject, level and visibility at
   minimum, everything else optional.
2. Model intent per subject (`can_teach` / `want_to_learn` / `study_together`).
3. Use soft reciprocal scoring with harmonic aggregation as the default, plus an
   explicit one-way mode.
4. Treat missing data as unknown with a visible prompt, never as a negative.
5. Exclude gender, marks, personality and learning-style from matching.
6. Filter blocked pairs before scoring.

## Implementation implications

- One `student_subject` table drives both matching and search; keep it small and
  index `(subject_id, intent, level)`.
- Store the raw subject string alongside the resolved `subject_id` so taxonomy
  gaps are visible instead of silently lost.
- Expose the scoring weights in configuration and log the components for every
  recommendation, so explanations and later tuning use the same source.

## Evidence ledger

| Source | Level | Accessed | Claim supported | Reuse |
|---|---|---|---|---|
| [Palomares et al. 2021](https://doi.org/10.1016/j.inffus.2020.12.001) | E2 | 2026-12-29 | Reciprocal systems need mutual compatibility; aggregation via harmonic/weighted means | Cite |
| [Potts et al. 2018](https://doi.org/10.1145/3170358.3170400) | E2 | 2026-12-29 | Hard constraints on requests/availability; competency preferences by role; harmonic mean | Cite |
| [Pizzato et al. 2010, RECON](https://doi.org/10.1145/1864708.1864747) | E2 | 2026-12-29 | One-sided cold start strategy | Cite |
| [Nguyen et al. 2019, Perfect Match](https://dlnext.acm.org/doi/10.1145/3287324.3287344) | E2 | 2026-12-29 | Profile–preference matching with user-assigned weights | Cite |
| [Jiang et al. 2024](https://library.apsce.net/index.php/ICCE/article/view/4888) | E2 | 2026-12-29 | Helper quality indicators; repeated recommendation problem | Cite |
| [Byl & Topping 2023](https://doi.org/10.1016/j.stueduc.2023.101304) | E2 | 2026-12-29 | Reciprocal mentoring vs one-way tutoring outcomes | Cite |
| [Study-Buddy code](https://github.com/Padasdaf/Study-Buddy) | E4 | 2026-12-29 | Gender/personality encoded as distances | No licence — no reuse |
| [skill_swap models](https://github.com/sahilppatel1807/skill_swap) | E4 | 2026-12-29 | Skill + request modelling | No licence — no reuse |
| [Schoolhouse tutor certification](https://schoolhouse.world/faq/en/article/what-is-peer-tutoring-on-schoolhouseworld-1chutdl) | E3 | 2026-12-29 | Verified helpers as a product pattern | Quote, link |
