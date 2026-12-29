# R06 — Higher-education recommendation: eligibility first, preference second

**Status:** Complete, including a reproducible rule-engine experiment.
**Date:** 29 December 2026.
**Code:** [`experiments/programme_recommendation/`](../../experiments/programme_recommendation/)
**Raw results:** [`assets/programme-recommendation/`](assets/programme-recommendation/)

## Executive summary

Higher-education recommendation is three different questions that are easy to
confuse:

1. **Am I eligible?** A fact that can be checked against a published rule.
2. **Is this a good fit for me?** A preference judgement.
3. **Will I get in?** A prediction that needs historical cut-off data and a
   validated model.

Most commercial "college predictors" answer question 3 for rank-based entrance
exams. For Kerala undergraduate admission under MGU, question 3 is not answerable
from public data: allotment depends on the applicant pool, options and socially
determined norms. Our design therefore answers 1 and 2 and explicitly refuses 3.

The experiment tested a three-valued rule engine (eligible / ineligible /
unknown) plus an explainable preference ranking on 8 programmes and 12 crafted
student profiles:

- **96 of 96 hand-derived eligibility verdicts matched** the engine.
- **0 ineligible programmes appeared in any top-5.**
- An eligibility-blind content baseline put an ineligible programme in 17 of 60
  top-5 slots (**28.3%** constraint violation).
- All 12 profiles produced complete explanations with a source-quoted rule and
  **no admission prediction**.

## Research objectives

1. Separate verified eligibility from predicted suitability from admission chance.
2. Choose a ranking method that a student can understand and defend.
3. Test the rule engine on awkward profiles.
4. Decide what belongs in the MVP.

## Existing software and implementations

| Implementation | Recommendation logic | Evidence | What we take or avoid |
|---|---|---|---|
| [Avanti college-predictor](https://github.com/avantifellows/college-predictor) | Opening/closing rank lookup by exam, category, round, gender and home state; `curated_programmes.csv` carries admission route and source | E4 | Take: programme schema and source per record; avoid: prediction and GPL code |
| [Dronacharya](https://github.com/Harsh19012003/Dronacharya) | Filter colleges by marks, branch and location from a 2020 cut-off CSV | E4 | Avoid: stale data, no rule model, security flaws |
| [Careers360](https://university.careers360.com/college-predictor) and [Shiksha](https://www.shiksha.com/college-admission-counselling) | Score/rank-based shortlists with specialisation filters | E3 | Take: the preference dimensions; avoid: implicit probability claims |
| [MGU CAP](https://cap.mgu.ac.in/ugcap/docs/UG_Prospectus.pdf) | Allotment by options, academic performance and socially determined norms | E1 | Take: the preference-list workflow |

## Approaches compared

| Approach | What it claims | Data needed | Explainable | Risk | Verdict |
|---|---|---|---|---|---|
| Cut-off prediction (rank vs opening/closing rank) | Probability of allotment | Multi-year official cut-offs by category, round, state | Medium (shows the cut-off) | High if stale or wrong rank space | Rejected for MGU UG; possible later for KEAM with official data |
| Hard eligibility rules + preference ranking | "You can apply; here is why it fits" | Rule text, preferences | **High** | Low: rules are auditable | **Recommended** |
| Content-based similarity (TF-IDF / embeddings) | "Similar to things you liked" | Text corpus | Low | Shows ineligible options; we measured 28.3% violations | Rejected as primary |
| Multi-criteria utility (weighted sum) | "Best overall fit" | Preference fields | High if components shown | Weights are arbitrary unless tuned | **Used inside the eligible set** |
| Constraint programming / optimisation | Optimal preference list | Rules + utility | Medium | Overkill for 8–150 records | Deferred |
| Learning to rank | Learned ordering | Interaction labels | Low | No data; unexplainable | Deferred (R14) |

### Why not predict admission for MGU undergraduate programmes

- MGU's CAP allots by "the options submitted by the applicant, academic
  performance, and other socially determined norms applicable to admissions". It
  is not a rank-list system with published opening and closing ranks per round.
- No official multi-year cut-off dataset for MGU UG programmes was found in the
  sources inspected. Building a predictor on unverified numbers would be
  fabrication.
- Even for KEAM, where rank lists and allotments exist, the published prospectus
  warns that appearing in the rank list or allotment "does not entitle him/her
  for admission ... unless the rules regarding eligibility ... are satisfied".

This is a scope decision, not a claim that prediction is impossible in general.

## Experiment design

### Catalogue

Eight programme offerings whose **eligibility rules are transcribed from official
prospectuses** (MGU UG/PG CAP 2026, KEAM 2026). Institution names, districts and
fees are **explicitly illustrative**; the catalogue's `_README` says so, and the
result file repeats it. The point is to test rule logic, not to ship real records.

### Rule engine

Three-valued logic with reasons:

```text
for each rule in programme.eligibility:
    if student data missing      -> UNKNOWN  + missing field name
    elif rule passes             -> ELIGIBLE + reason
    else                         -> INELIGIBLE + reason

status = INELIGIBLE if any rule failed
       = UNKNOWN    if none failed and any unknown
       = ELIGIBLE   otherwise
```

Supported rule types: stream-any, subjects-required-any, subjects-required-all,
minimum marks, entrance exam, degree prerequisite. The "all-of" type was added
during the experiment after a Biology student was wrongly marked eligible for
B.Tech under an "any-of" encoding ("Physics and Chemistry" matched, "Mathematics"
did not). That bug is the strongest argument in this study for explicit rule
schemas.

### Ranking

Only ELIGIBLE programmes are ranked. UNKNOWN programmes are listed separately
with the fields needed to resolve them. INELIGIBLE ones are counted, not shown.

```
score = 0.35 * interest_match
      + 0.20 * location
      + 0.15 * affordability
      + 0.20 * level_fit
      + 0.10 * data_confidence
```

`data_confidence` is included so that a verified rule with an illustrative fee
scores lower than a fully verified record. This makes data quality visible in the
ranking rather than hidden in a disclaimer.

### Profiles

Twelve hand-built profiles covering: strong science, mid commerce, low-mark arts,
empty profile, low marks with PCM, a PG applicant, PCM with a KEAM result,
commerce with computer subjects, unknown stream but known subjects, science
without mathematics, arts with economics, and a very tight budget.

Expectations were derived **by hand** before running the engine. Two of the
initial 96 expectations were wrong and were corrected after tracing the rules
(one assumed a commerce student had mathematics; one ignored that the B.Tech
all-of rule fails before the exam rule is reached). The engine was not changed to
match the expectations in either case. That correction history is part of the
result's credibility.

## Results

### Accuracy

| Metric | Value |
|---|---|
| Eligibility cells checked | 96 (8 programmes × 12 profiles) |
| Verdicts matching hand derivation | **96 / 96 (100%)** |
| Ineligible programmes in proposed top-5 | **0 / 60 slots** |
| Ineligible programmes in baseline top-5 | 17 / 60 slots (**28.3%**) |
| Profiles with complete explanations | 12 / 12 |

### Per profile

| Profile | Eligible | Unknown | Ineligible | Proposed ineligible in top-5 | Baseline violations |
|---|---|---|---|---|---|
| science_strong | 6 | 2 | 0 | 0 | 0 |
| commerce_mid | 5 | 0 | 3 | 0 | 2 |
| arts_low | 1 | 0 | 7 | 0 | 4 |
| empty_profile | 1 | 7 | 0 | 0 | 0 |
| science_low_marks | 5 | 2 | 1 | 0 | 0 |
| pg_applicant | 1 | 7 | 0 | 0 | 0 |
| science_with_keam | 6 | 2 | 0 | 0 | 0 |
| commerce_with_cs | 5 | 1 | 2 | 0 | 2 |
| unknown_stream_with_subjects | 5 | 3 | 0 | 0 | 0 |
| science_biology | 1 | 0 | 7 | 0 | 4 |
| arts_economics | 2 | 0 | 6 | 0 | 4 |
| science_tight_budget | 6 | 1 | 1 | 0 | 1 |

The `empty_profile` and `pg_applicant` rows are the important ones. With no
information, seven of eight programmes return UNKNOWN rather than a guess, and
the only programme with no conditions is offered. That is the behaviour we want:
the system asks for the missing field instead of inventing confidence.

### What an explanation looks like

For the `science_strong` profile (science stream, Mathematics/Physics/Chemistry/
Computer Science, 82%, Kottayam, ₹30,000 budget, UG target, interests computing
and software), the top recommendation is P-BCA-01 with score 0.96, followed by
P-IMCA-01 (0.658), P-BSCS-01 (0.647), P-BCA-02 (0.613) and P-BSCE-01 (0.537).
P-BTECH-01 and P-MCA-01 are listed separately as needing information. The first
card in full:

```json
{
  "programme_id": "P-BCA-01",
  "programme_name": "Bachelor in Computer Applications (Honours)",
  "institution": "Illustrative Government Arts & Science College, Kottayam",
  "score": 0.96,
  "components": {"interest_match": 1.0, "location": 1.0, "affordability": 1.0,
                 "level_fit": 1.0, "data_confidence": 0.6},
  "why": ["Matches your interest in computing, software.",
          "In your district (Kottayam).",
          "Fee ₹12,000 is within your ₹30,000 budget.",
          "Matches your target level (UG).",
          "Eligibility rule is verified; fee is illustrative and must be confirmed."],
  "admission_likelihood": "not_predicted",
  "admission_note": "Eligibility is checked against stated rules. Cut-offs, seat availability and reservation rosters are not evaluated, so this is not a chance of admission.",
  "source": {"rule": "Plus Two/equivalent with Computer Science/Mathematics/Statistics/... as one of the optional subjects.",
             "verified": true}
}
```

Note that the fee is within budget *and* flagged as illustrative. That combination
is deliberate: honesty should not be a separate warning panel that students skip.

## Findings

1. **Hard eligibility before ranking is not a detail; it changes the output.**
   The eligibility-blind baseline is not a strawman: it is what a standard
   content-based recommender does, and it surfaces an ineligible programme in
   more than a quarter of top-5 slots.
2. **"Unknown" is a feature.** Representing missing data as unknown lets the
   product ask one precise question ("add your Plus Two percentage") instead of
   silently excluding or wrongly including programmes.
3. **Rule schemas must be richer than they look.** Any-of, all-of, minimum marks,
   entrance exam and qualification level are all present in eight programmes from
   one university. A "pick two of" rule (B.Com) is still not expressible.
4. **Subject-name variation is a real failure mode.** "Accountancy" versus
   "Book-Keeping and Accountancy" are different strings; exact matching is
   brittle and a synonym table is required.
5. **Data confidence belongs in the ranking.** Weighting verified records higher
   makes the ranking reflect what we actually know.
6. **Refusing to predict admission removes the largest ethical risk** while
   preserving most of the user value (which programmes can I apply to, in what
   order).

## Known modelling gaps (recorded, not hidden)

1. `P-BCOM-01` encodes "Book-Keeping and Accountancy plus two of a list" as a
   flat any-of list, so an Economics-only student is marked eligible. The real
   rule is stricter.
2. Eligibility fields are Plus-Two-centric; PG subject rules should be evaluated
   against the completed degree. `qualification_level` is proposed in R05 but not
   implemented in the experiment.
3. Keralite / Non-Keralite nativity and reservation category rules are not
   encoded, although the KEAM prospectus defines three nativity categories.
4. Subject matching is exact-string after normalisation; no synonym table.
5. No seats, no fees verified, no cut-offs: the catalogue cannot support
   admission-chance estimation and does not pretend to.

## Proposed production design

```text
1. Resolve the student's qualification level (Plus Two or degree).
2. For each programme offering in the current academic year:
     evaluate rules -> verdict + reasons + missing fields
3. Group: eligible | needs information | not eligible (hidden, counted)
4. Rank eligible by preference utility (weights in config, shown per card)
5. Render each card with: rule quote, source link, academic year, verified flag,
   "not an admission guarantee"
6. Save to a preference list with explicit ordering and a note on how CAP works
```

## Comparison of decisions

| Decision | Choice | Why |
|---|---|---|
| Eligibility verdict | Three-valued with per-rule reasons | Measured 100% on a golden set; prevents false confidence |
| Ranking scope | Eligible only; unknown in a separate list | Removes 28.3% violation rate of the baseline |
| Ranking method | Weighted utility with visible components | Explainable; tunable with student feedback |
| Admission chance | Not predicted | No official cut-off data for MGU UG; high harm if wrong |
| Cut-off prediction later | Only for KEAM, only with official historical data and evaluation | Evidence-gated |
| Data confidence | Part of the score and the card | Makes provenance actionable |

## Alternatives and fallbacks

- **If students find the preference weights wrong**, expose them as sliders
  ("distance matters more than fee") rather than retuning silently.
- **If the catalogue grows**, add an "eligible programmes near me" geographic
  filter before adding any learned ranking.
- **If official KEAM cut-offs become available**, a separate, clearly labelled
  "previous year's closing rank" panel is the maximum safe addition; it is not a
  probability.

## Limitations

- Eight programmes from one university; not representative of Kerala or India.
- Rules were transcribed by one person; a second review is planned but not done.
- The 12 profiles are designed to be awkward; they are not a random sample, so
  the 100% figure is a correctness result on a golden set, not an accuracy
  estimate on real users.
- Weights were not tuned with students and are labelled provisional.
- The baseline is a simple similarity model, not a strong learned ranker; a
  well-built hybrid could reduce the violation rate, but only by also modelling
  eligibility.

## Recommended decisions

1. Ship eligibility as a rule engine with three-valued output and per-rule
   reasons; do not compress it into a score.
2. Rank only eligible programmes; show unknown ones with the missing fields.
3. Never display a chance of admission; state clearly what is and is not checked.
4. Carry `data_confidence` in the ranking and show the source on every card.
5. Add `qualification_level` and a subject synonym table before expanding the
   catalogue.
6. Revisit cut-off prediction only for entrance-exam routes with official
   historical data and a validation plan.

## Implementation implications

- Store rules as data, not code, so adding a programme is a data operation.
- Unit-test the engine with a golden set like the one in
  `test_eligibility.py`; every new rule type needs a positive, negative and
  unknown case.
- Version rules by academic year; a rule change is a new record, not an edit.
- Keep the "not an admission guarantee" note in the API payload, so it cannot be
  dropped by a future client.

## Evidence ledger

| Source | Level | Accessed | Claim supported | Reuse |
|---|---|---|---|---|
| [MGU UG CAP 2026 prospectus](https://cap.mgu.ac.in/ugcap/docs/UG_Prospectus.pdf) | E1 | 2026-12-29 | Allotment rules; programme eligibility text | Link, short quotes |
| [MGU PG CAP 2026 prospectus](https://cap.mgu.ac.in/pgcap/docs/PG_Prospectus.pdf) | E1 | 2026-12-29 | PG eligibility; CGPA clause | Link, short quotes |
| [KEAM 2026 prospectus](https://www.cee.kerala.gov.in/keam2026/pdf/Prospectus.pdf) | E1 | 2026-12-29 | Rank list and allotment do not entitle admission | Link, quote |
| [NIRF 2025 framework](https://www.nirfindia.org/nirfpdfcdn/2025/framework/Overall.pdf) | E1 | 2026-12-29 | Ranking is institution-level | Link, summarise |
| [Careers360 predictor](https://university.careers360.com/college-predictor) | E3 | 2026-12-29 | Rank-based prediction is a common product pattern | Link |
| [Avanti college-predictor](https://github.com/avantifellows/college-predictor) | E4 | 2026-12-29 | Cut-off lookup design; data pitfalls | GPL-3.0 |
| This study's experiment | E5 (own measurement) | 2026-12-29 | All result numbers | Project |
