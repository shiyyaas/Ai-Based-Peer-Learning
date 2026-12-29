# R12 — Keeping the catalogue true (and R16: how much of it we can afford)

**Status:** Complete as a process design, with a sample ingestion test.
**Date:** 29 December 2026.

## Executive summary

A recommendation product is only as good as its least-recently-checked record.
The Kerala sources are reissued annually and declare previous editions invalid, so
"the data went stale" is not an edge case — it is the normal state of the world.

The proposed process has six steps and three roles, and every record carries its
own provenance and validity window. The sample ingestion during R06 already
demonstrated the process working: transcribing eight real rules surfaced (a) an
"any-of" versus "all-of" schema bug that marked a Biology student eligible for
B.Tech, and (b) a B.Com rule that the schema still cannot express. Both are
recorded rather than hidden, which is the point of the process.

R16 answers the capacity question: at 5–10 minutes per record plus review, a
100–150 record catalogue is 13–22 hours for the first pass and 5–9 hours per annual
refresh. That is the affordable ceiling for a BCA project.

## Research objectives

1. Design a maintenance workflow a two-person team can actually run.
2. Define quality gates that fail loudly.
3. Set a catalogue size the team can keep true.
4. Record the failure modes seen in comparable projects.

## Existing software and implementations

| Implementation | Maintenance practice | Evidence | What we take or avoid |
|---|---|---|---|
| [Avanti college-predictor](https://github.com/avantifellows/college-predictor) | Per-file version, row count and SHA-256; a data changelog; a per-state source-of-truth ledger | E4 | Take: hash registry and changelog; avoid: GPL code |
| [Career Prayanam](https://careerprayanam.education.kerala.gov.in/) | Government editorial team updating daily | E1 | Take: the refresh expectation; avoid assuming we can match it |
| [MGU CAP](https://cap.mgu.ac.in/ugcap/docs/UG_Prospectus.pdf) | Annual prospectus reissue | E1 | Take: the annual edition as the unit of maintenance |
| [UGC fake universities](https://www.ugc.gov.in/universitydetails/Fakeuniversity) | Periodic list updates with dates | E1 | Take: dated snapshots |

## The process

```text
1 discover source      -> source_registry row (publisher, url, edition, sha256, licence)
2 transcribe           -> programme_offering + eligibility_rule rows (verbatim text)
3 review               -> second person checks text against the PDF page
4 publish              -> verification_status = verified, valid_until set
5 monitor              -> scheduled check: source changed? academic year ended?
6 supersede or expire  -> new version row, old row marked superseded/expired
```

Rules:

- A record cannot be published without `source_url`, `source_page`,
  `rule_text_verbatim`, `academic_year` and `verified_by`.
- Editing a rule creates a **new version**; it never overwrites the text a student
  may have relied on.
- The student-facing page shows the academic year and the retrieval date.
- Expired records are hidden from recommendations but remain queryable for audit.

## Roles

| Role | Who | Can do |
|---|---|---|
| Maintainer | Project team | Add sources, transcribe, edit drafts |
| Reviewer | Second team member or a faculty guide | Verify, expire, supersede |
| Student | End user | Read only; can report a wrong record |

Two people is enough if the reviewer is genuinely independent on the day. One
person verifying their own transcription is how errors survive.

## Quality gates (CI or admin-time)

| Gate | Check | Failure action |
|---|---|---|
| Provenance | `source_url` non-empty and returns 200 | Block publish |
| Verbatim | `rule_text_verbatim` non-empty and ≥ 20 characters | Block publish |
| Year | `academic_year` matches the current admission cycle | Warn; block if expired |
| Rule engine | Record passes the golden set of the rule type it uses | Block publish |
| Duplicates | No other offering with same institution + programme + year | Block publish |
| Unknowns | At most 2 of {fee, seats, stream, subjects} missing | Warn only; unknown is honest |
| Explanation | Card renders at least three reasons and a source | Block publish |

## Identity and deduplication

- Institutions: normalise case, punctuation and common suffixes ("College",
  "Govt.", "Government"); key on `(normalised_name, district)`. Keep the official
  spelling in a display field.
- Programmes: key on `(institution_id, canonical_programme_name, degree_level,
  academic_year)`. "BCA" and "Bachelor in Computer Applications" are the same
  canonical programme; the alias list lives with the programme.
- Source conflicts: prefer the university/entrance-commission prospectus over a
  portal, and the newer edition over the older. If two official sources disagree,
  store both and flag `conflict`; do not silently pick one.

## Refresh calendar

| Source | Edition pattern | Refresh trigger |
|---|---|---|
| KEAM prospectus | New edition each admission year (application window in January) | New PDF published; hash changes |
| MGU UG CAP prospectus | New edition each academic year | New PDF published |
| MGU PG CAP prospectus | New edition each academic year | New PDF published |
| UGC fake-university list | Periodic updates | Page hash changes; monthly manual check |
| AISHE | Annual | Only when rebuilding the institution master |

A SHA-256 of each source PDF goes in `source_registry` and is re-checked monthly.
This mirrors the version file in Avanti's repository, which exists because a
checked-in extracted file had gone stale without anyone noticing (E4, R01).

## Failure modes and what they look like

| Failure | Symptom | Guard |
|---|---|---|
| Silent PDF change | Rule text differs from the stored quote | Hash check + reviewer diff |
| Stale extracted data | Numbers look plausible but are last year's | `academic_year` gate; never serve expired rows |
| Renamed programme | Duplicate entries; old link dead | Alias table; conflict flag |
| Affiliation change | College moved to another university | Institution affiliation is a versioned field |
| Fee change | Budget ranking shifts | Fees are nullable and dated; unknown by default |
| Source disappears | 404 on the citation | Source registry keeps the hash and retrieval date even if the URL dies |
| Reviewer rubber-stamping | Errors pass review | Sample 10% of verified records for re-review each cycle |

## Comparison of maintenance strategies

| Strategy | Freshness | Effort | Auditability | Verdict |
|---|---|---|---|---|
| Manual, versioned, reviewed (chosen) | Annual, bounded | 13–22 h per 100 records | High: verbatim text plus source page | **Chosen** |
| Annual scrape of the portal | Depends on the portal | Low | Low: no stable identifiers or licence | Rejected |
| Never expire, always serve latest | Fails as soon as a new prospectus appears | None | None | Rejected |
| Crowd-sourced corrections | Unpredictable | Low | Medium with a review step | Later |
| Licensed third-party dataset | Good if available | Cost | Depends on contract | Not available to this project |

## R16 — How much catalogue can we afford?

| Task | Unit effort | 50 records | 100 records | 150 records |
|---|---|---|---|---|
| Transcribe | 5–10 min | 4–8 h | 8–17 h | 13–25 h |
| Independent review | 2 min | 1.7 h | 3.3 h | 5 h |
| Source registration and hashing | 1 min | 0.8 h | 1.7 h | 2.5 h |
| Build admin UI and checks | one-off | 8–12 h | 8–12 h | 8–12 h |
| **First pass total** | | **15–23 h** | **21–34 h** | **29–45 h** |
| Annual refresh (30–50%) | | 5–11 h | 6–17 h | 9–22 h |

Conclusion: 100–150 records is the realistic ceiling for the MVP, and the admin UI
is a fixed cost that must be in scope from the start. A 1,000-record catalogue
would consume most of the project.

## Findings

1. Manual curation is not a compromise; it is the only defensible option without a
   licensed programme-level dataset.
2. The sample ingestion test caught two real modelling errors in eight records.
   That is an argument for transcribing a small number carefully rather than a
   large number quickly.
3. Provenance fields are also the explanation fields; building them once serves
   both audit and UX.
4. Expiry must be enforced by the application, not by a reviewer's memory.
5. The admin interface is small but not optional: without it, edits happen in the
   database and the audit trail disappears.

## Limitations

- The process was exercised on eight records, not on a full prospectus.
- No automated PDF parsing was attempted; table extraction from prospectuses is
  fragile and was judged out of scope.
- The 5–10 minute transcription estimate is based on this project's own sample, not
  on a timed study.

## Recommended decisions

1. Adopt the six-step workflow with two roles and a mandatory independent review.
2. Enforce the quality gates; treat a missing source as a publish blocker.
3. Cap the MVP catalogue at 100–150 offerings, all from MGU plus the KEAM route.
4. Version rules; never edit in place.
5. Re-check source hashes monthly and after every prospectus release.
6. Log conflicts instead of resolving them silently.

## Implementation implications

- Build `source_registry` and the versioned `eligibility_rule` first; the admin UI
  is a thin layer over them.
- Add a startup check that refuses to serve rules past `valid_until`.
- Keep a `data_changelog` file in the repository, like Avanti's audit log, so a
  reviewer can see what changed between releases.
- Write the transcription instructions (what to copy, what to normalise, what to
  leave unknown) as a short document for future maintainers.

## Evidence ledger

| Source | Level | Accessed | Claim supported | Reuse |
|---|---|---|---|---|
| [MGU UG CAP prospectus](https://cap.mgu.ac.in/ugcap/docs/UG_Prospectus.pdf) | E1 | 2026-12-29 | Annual validity statement | Quote |
| [KEAM 2026 prospectus](https://www.cee.kerala.gov.in/keam2026/pdf/Prospectus.pdf) | E1 | 2026-12-29 | Annual validity statement | Quote |
| [Avanti VERSIONS.json](https://github.com/avantifellows/college-predictor/blob/main/data-sources/VERSIONS.json) | E4 | 2026-12-29 | Version + SHA-256 registry pattern | GPL-3.0 |
| [Avanti NEET source-of-truth ledger](https://github.com/avantifellows/college-predictor/blob/main/docs/NEET_SOURCE_OF_TRUTH.md) | E4 | 2026-12-29 | Stale-extract and misclassification failure modes | GPL-3.0 |
| [R06 experiment](R06-college-recommendation.md) | E5 (own) | 2026-12-29 | Two modelling errors found in eight records | Project |
