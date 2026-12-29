# R05 — Education data: what exists, what we may use, and what we must build

**Status:** Complete first pass. **Date:** 29 December 2026.
**Question:** can we obtain trustworthy college, programme and eligibility data
within the licence and effort budget of a BCA project?

## Executive summary

- **No official dataset contains programme-level eligibility rules.** AISHE
  provides institution counts and characteristics; NIRF provides rankings; UGC
  provides recognition and fake-university lists. The rules that decide whether a
  student may apply to a specific programme live in university and entrance
  prospectuses, as prose, and are reissued every year.
- **AISHE is not a recognition list.** The report says so in its own front matter:
  inclusion "does not confer the status of recognition to the Institution by the
  Ministry of Education". Treating AISHE as proof that a college is legitimate
  would be a factual error we can avoid by cross-checking UGC.
- **Open Government Data Licence (GODL) permits reuse** of data published on
  data.gov.in, including derivative products, with attribution and no warranty.
  It explicitly excludes personal information.
- **The authoritative Kerala sources are annual PDFs.** The KEAM 2026 prospectus
  states that previous years' prospectuses are not valid, and MGU's CAP
  prospectus says the same. Any catalogue built from them must carry an academic
  year and expire.
- **Fees are the least reliable field** in every source we inspected. They should
  be shown as unknown rather than estimated.
- **Manual curation is unavoidable and must be budgeted.** At 5–10 minutes per
  programme record, a 100-record catalogue costs 8–17 hours for the first pass,
  before annual refresh. This sets the MVP catalogue cap.

## Research objectives

1. Inventory official and open sources with licence and freshness.
2. Determine the smallest schema that can express real eligibility rules.
3. Quantify coverage and missingness.
4. Decide what to use, link, or avoid.

## Existing software and implementations

| Implementation | Data position | Evidence | What we take or avoid |
|---|---|---|---|
| [Career Prayanam](https://careerprayanam.education.kerala.gov.in/) | Curated Kerala courses, institutions, fees and eligibility; daily updates; no stated reuse licence | E1 | Take: the information model; avoid: copying the content |
| [Avanti college-predictor](https://github.com/avantifellows/college-predictor) | Hand-kept CSVs with per-record `admission_source`, version plus SHA registry, bug ledger | E4 | Take: provenance and versioning practices (no code; GPL-3.0) |
| [MGU CAP portal](https://cap.mgu.ac.in/) | Application and allotment system; prospectus PDFs | E1 | Take: programme and rule text as the authoritative source |
| [CEE Kerala](https://www.cee.kerala.gov.in/keam2026/) | Entrance examination and prospectus | E1 | Take: professional-course eligibility rules |
| [AISHE](https://aishe.gov.in/document/aishe-final-report-2021-22/) and [UGC](https://www.ugc.gov.in/universitydetails/Fakeuniversity) | Institution registry and recognition lists | E1 | Take: institution master and verification flags |

## Source inventory

| Source | What it contains | Level | Terms / licence | Freshness | Use decision |
|---|---|---|---|---|---|
| [AISHE 2021-22 final report](https://aishe.gov.in/document/aishe-final-report-2021-22/) | 1,168 universities, 45,473 colleges, 12,002 standalone institutions; enrolment 4.33 crore; management type; state | E1 | Government publication; report downloadable, no open-data licence stated for the PDF | Annual survey, ~2-year lag | **Use** for institution master data (name, type, state), with the non-recognition caveat |
| [AISHE on data.gov.in](https://data.gov.in/dataset-group-name/AISHE) | Machine-readable AISHE-derived datasets | E1 | [GODL](https://www.data.gov.in/Godl) | Varies per dataset | **Use** if a dataset with the needed fields exists; verify field-level content before import (not completed in this pass) |
| [UGC recognised universities](https://www.ugc.gov.in/universitydetails/universityother?type=MuOh4z0uqRaY2k8Ag10I0g%3D%3D) | Central, state, deemed university lists; Section 2(f)/12B | E1 | UGC website; reuse for verification with attribution | Periodic | **Use** as a `recognised` flag |
| [UGC fake universities](https://www.ugc.gov.in/universitydetails/Fakeuniversity) | State-wise list, February 2026, including two Kerala entries | E1 | UGC website | Periodic | **Use** as a `flagged_fake` check |
| [NIRF 2025 report and framework](https://www.nirfindia.org/nirfpdfcdn/2025/pdf/Report/IR2025_Report.pdf) | Rankings; five parameter groups with weights 0.30/0.30/0.20/0.10/0.10; data from institutions plus Scopus/WoS/Derwent | E1 | Published report | Annual | **Optional metadata only**; institution-level, participation-based, partly self-reported |
| [MGU UG CAP prospectus 2026](https://cap.mgu.ac.in/ugcap/docs/UG_Prospectus.pdf) | UG and integrated PG programmes in affiliated colleges; eligibility per programme; CAP rules | E1 | University publication | **Annual; previous years invalid** | **Primary source** for programme and rule records |
| [MGU PG CAP prospectus 2026](https://cap.mgu.ac.in/pgcap/docs/PG_Prospectus.pdf) | PG programme eligibility (e.g. MCA with CGPA condition) | E1 | University publication | Annual | **Primary source** for PG programmes |
| [KEAM 2026 prospectus](https://www.cee.kerala.gov.in/keam2026/pdf/Prospectus.pdf) | Professional course eligibility: age, nativity, subjects, minimum scores, rank lists | E1 | Government publication | **Annual; previous years invalid** | **Primary source** for professional-course rules |
| [Career Prayanam](https://careerprayanam.education.kerala.gov.in/) | Careers, courses, institutions, fees, eligibility, admission routes | E1 content, but **no open licence stated** | Government portal; no reuse terms published in the pages inspected | Daily updates claimed | **Link only**; do not scrape or copy |
| [Avanti college-predictor data](https://github.com/avantifellows/college-predictor/tree/main/data-sources) | 514 exams; curated programme records with `admission_source` URLs; version + SHA registry | E4 | GPL-3.0 repository | Active | **Reference for schema and cross-check only**; do not copy code or data into our repo |
| AICTE approved-institution data | Technical institution approvals | Not verified in this pass | — | — | **Pending**; needed only if we add professional/technical institutions beyond MGU |

## Findings

### 1. Two layers are needed: institution and programme

The data model must separate:

- **Institution:** name, type (government / aided / self-financing / university
  department), district, affiliation, recognition flags (UGC, AISHE id, fake-list
  check).
- **Programme offering:** institution × programme × academic year, with seats,
  fee (often unknown), and the eligibility rule.

A "college recommendation" in Kerala is really a **programme-institution pair**,
because eligibility is programme-specific and allotment is programme-specific.
The MGU CAP prospectus supports this: one application, a preference list over
programme/college options.

### 2. Eligibility is prose, and it is conjunctive

Examples transcribed verbatim from the MGU UG CAP prospectus 2026:

- **BCA (Honours):** "Candidates shall be required to have passed the Plus
  Two/equivalent examination with Computer Science/Mathematics/Statistics/
  Accountancy/.../Informatics Practices as one of the optional subjects."
- **B.Sc. (Honours) Computer Science:** "Candidates shall be required to have
  passed the Plus Two/equivalent examination in science stream with
  Mathematics/Computer Science/Informatics Practices as compulsory subjects."
- **Integrated MCA:** "Candidates shall be required to have passed the Plus
  Two/equivalent examination with not less than 45% marks and with
  Mathematics/Statistics/Accountancy/.../Artificial Intelligence and Data Science
  as one of the optional subjects."
- **B.Com (Honours):** "open only to candidates who have passed the Plus Two or
  equivalent examination recognized by this University with Book-Keeping and
  Accountancy and any two of the following subjects..."

And from the KEAM 2026 prospectus:

- Students must have "completed 17 years of age as on the 31st December 2026",
  with "no relaxation in the minimum age".
- "Appearance of a candidate in the Entrance Examination, or inclusion of a
  candidate in the rank lists or allotment does not entitle him/her for admission
  to a course, unless the rules regarding eligibility for admission ... are
  satisfied."

The B.Com rule shows a condition our schema cannot express: *a named subject plus
two of a list*. This is why [R06](R06-college-recommendation.md) records it as a
known modelling gap rather than pretending the rule engine is complete.

### 3. Freshness is a hard requirement, not a nice-to-have

Both prospectuses say prior years are invalid. KEAM: "The Prospectus issued in
previous years is not valid for the year 2026." MGU: "The prospectuses issued in
previous years shall not be valid for the year 2026."

Consequences:

- Every rule record carries `academic_year` and `valid_until`.
- Expired records are hidden, not silently served.
- The UI shows the academic year next to the rule.

### 4. Recognition and inclusion are different facts

AISHE explicitly disclaims recognition. UGC maintains the authoritative lists,
including fake universities (two in Kerala as of February 2026). A verification
feature is therefore cheap and genuinely useful:

```text
verification = {
  ugc_recognised: true | false | unknown,
  ugc_fake_list: true | false,
  aishe_registered: true | false | unknown,
}
```

"Unknown" must be displayable. Claiming "verified" when only AISHE registration
is known would repeat the disclaimer's exact warning.

### 5. No API for programmes means manual curation

There is no machine-readable feed of MGU programme eligibility. The prospectus is
a PDF with tables; programmes appear in appendices. Options:

| Option | Effort | Accuracy | Risk |
|---|---|---|---|
| Scrape Career Prayanam | Low | Unknown | No licence; ToS risk; data may not include rule text |
| Parse prospectus PDFs automatically | Medium–high | Medium | Tables drift; prose rules still need human reading |
| Manual transcription of a bounded set | Medium | **High** | Slower, but auditable |
| Copy Avanti's curated CSV | Low | Medium | GPL-3.0; different scope (mostly entrance-exam routes) |

**Decision:** manual transcription of a bounded set, with a source URL and page
number per record, reviewed once by a second person.

### 6. Fees and seats

Fee data is fragmented: government/aided/self-financing differ per programme and
per year, and several prospectuses state fees elsewhere. In the consulted pages,
no authoritative fee table was found for the sampled programmes. Seats appear in
appendix tables for some programmes.

**Decision:** `fee_inr` and `seats` are nullable; when absent the UI says "not
published in the source we checked" rather than showing an estimate.

## Proposed schema

```text
institution
  id, name, type, district, state, affiliation, aishe_id?, ugc_recognised?, ugc_fake?

programme
  id, canonical_name, degree_level, duration_years, subject_area, interest_tags[]

programme_offering                 # the join that students actually apply to
  id, institution_id, programme_id, academic_year
  seats?, fee_inr?, admission_route, entrance_exam?, source_url, source_page
  retrieved_at, verified_by, verification_status, valid_until

eligibility_rule
  id, programme_offering_id, qualification_level      # plus_two | degree
  stream_any[], subjects_required_any[], subjects_required_all[]
  min_marks_percent?, entrance_exam?, other_conditions_text
  rule_text_verbatim, source_url, source_page, rule_version, academic_year

source_registry
  id, publisher, title, url, edition, retrieved_at, sha256, licence, notes
```

Design notes:

- `qualification_level` fixes a gap found in the experiment: the MCA subject rule
  applies to the *degree*, not to Plus Two.
- `rule_text_verbatim` is mandatory. It is the audit trail if a student disputes
  a verdict, and it is what the explanation shows.
- `source_registry` with a SHA-256 mirrors Avanti's `VERSIONS.json` pattern, which
  exists because extracted data went stale undetected (E4).

## Coverage and missingness

The eight-programme sample in [R06](R06-college-recommendation.md) is deliberately
small and has known holes:

| Field | Coverage in sample | Note |
|---|---|---|
| Eligibility rule text | 8/8 | transcribed from prospectuses |
| Stream condition | 3/8 | most UG programmes state no stream condition |
| Subject condition | 7/8 | one programme states none |
| Minimum marks | 1/8 | only Integrated MCA states 45% |
| Entrance exam | 1/8 | only B.Tech (KEAM) |
| Fee | 0/8 verified | illustrative values only |
| Seats | 0/8 | not in the consulted pages |

This is what "verified but incomplete" looks like, and the product must be able
to say it.

## Comparison of acquisition options

| Option | Effort | Accuracy | Legal risk | Maintenance | Verdict |
|---|---|---|---|---|---|
| Manual transcription with review | Medium | High | Low | Annual, bounded | **Chosen** |
| Automated PDF table extraction | Medium–high | Medium | Low | Breaks when layout changes | Deferred |
| Scrape Career Prayanam | Low | Unknown | No reuse licence found | Unknown | Rejected |
| Copy Avanti curated data | Low | Medium | GPL-3.0 | External dependency | Rejected |
| Commission a dataset | Low effort for us | Unknown | Contract-dependent | None | Not available to this project |

## Effort estimate (R16)

| Task | Unit effort | 100 records |
|---|---|---|
| Transcribe rule and metadata | 5–10 min | 8–17 h |
| Second-person review | 2 min | 3–4 h |
| Source registry entry and hash | 1 min | 1.5 h |
| Annual refresh after a new prospectus | 30–50% of first pass | 5–9 h |
| **Total first pass** | | **13–22 h** |

A 100-record catalogue is therefore feasible inside one semester; a 1,000-record
catalogue is not.

## Legal and ethical notes

- GODL requires an attribution statement naming provider, year, dataset, URL and
  licence. A machine-readable `attribution` field should be attached to every
  imported dataset.
- Career Prayanam publishes no reuse licence in the inspected pages. We link to
  it; we do not copy its content.
- NIRF scores are institution-level and participation-based. Using them as a
  quality signal in a recommendation would misrepresent a programme-level
  decision; they are displayed as context with the source.
- The UGC fake-university list names real institutions. It must be shown exactly
  as published, with the date, never paraphrased into an accusation.

## Limitations and gaps

- AICTE data was not inspected; if the catalogue later covers polytechnics or
  AICTE-approved technical institutions, a new source pass is needed.
- Data.gov.in field-level content for AISHE datasets was not verified; only the
  catalogue and licence were checked.
- No check was made of whether university prospectuses permit redistribution of
  their tables. The project will store rule text as short quotations with source
  links and attribution rather than redistributing the documents.
- Reservation, nativity (Keralite/NK I/NK II) and category rules are not modelled;
  they materially change eligibility for many students.

## Recommended decisions

| Decision | Choice |
|---|---|
| Institution layer | AISHE names and types + UGC recognition and fake-list flags |
| Programme layer | Manual transcription for one university (MGU) plus one entrance route (KEAM) |
| Catalogue cap | 100–150 programme offerings for the MVP |
| Fees | Nullable; "not published in the source we checked" |
| Rankings | NIRF displayed as context only, never in the eligibility score |
| Expiry | Every rule carries `academic_year` and `valid_until`; expired rows are hidden |
| Reuse of Career Prayanam | Link only |
| Reuse of Avanti data | Reference for schema; no copying |

## Implementation implications

- Build `source_registry` first; every other table references it.
- Provide an admin "verify / expire / supersede" action from the first release.
- Store the verbatim rule text in the database, not only in a document, so the
  explanation can quote it.
- Seed with programmes whose rules are unambiguous, and show "unknown" where a
  rule needs a category or nativity input we do not collect.

## Evidence ledger

| Source | Level | Accessed | Claim supported | Reuse terms |
|---|---|---|---|---|
| [AISHE 2021-22 report](https://aishe.gov.in/document/aishe-final-report-2021-22/) | E1 | 2026-12-29 | Institution and enrolment counts; non-recognition disclaimer | Link, quote |
| [AISHE 2021-22 PDF (MoE)](https://www.dohe-education.gov.in/static/uploads/2025/09/1abcda540a90235e846eaa3fa4b97249.pdf) | E1 | 2026-12-29 | Exact disclaimer wording; response rates | Link, quote |
| [PIB release, 25 Jan 2024](https://www.pib.gov.in/Pressreleaseshare.aspx?PRID=1999713&lang=2&reg=48) | E1 | 2026-12-29 | 1,168 universities; 45,473 colleges; 4.33 crore enrolment | Quote, link |
| [GODL](https://www.data.gov.in/Godl) | E1 | 2026-12-29 | Reuse rights, attribution, exemptions | Quote, link |
| [UGC fake universities](https://www.ugc.gov.in/universitydetails/Fakeuniversity) | E1 | 2026-12-29 | Fake-university list and Kerala entries | Link |
| [UGC university lists](https://www.ugc.gov.in/universitydetails/universityother?type=MuOh4z0uqRaY2k8Ag10I0g%3D%3D) | E1 | 2026-12-29 | Recognition lists | Link |
| [NIRF 2025 report](https://www.nirfindia.org/nirfpdfcdn/2025/pdf/Report/IR2025_Report.pdf) | E1 | 2026-12-29 | Parameter weights; data sources | Link, summarise |
| [NIRF 2025 overall framework](https://www.nirfindia.org/nirfpdfcdn/2025/framework/Overall.pdf) | E1 | 2026-12-29 | 0.30/0.30/0.20/0.10/0.10 weights | Link, summarise |
| [MGU UG CAP 2026](https://cap.mgu.ac.in/ugcap/docs/UG_Prospectus.pdf) | E1 | 2026-12-29 | Programme eligibility rules; annual validity | Link, short quotes |
| [MGU PG CAP 2026](https://cap.mgu.ac.in/pgcap/docs/PG_Prospectus.pdf) | E1 | 2026-12-29 | PG eligibility; annual validity | Link, short quotes |
| [KEAM 2026 prospectus](https://www.cee.kerala.gov.in/keam2026/pdf/Prospectus.pdf) | E1 | 2026-12-29 | Age, nativity, subjects, rank lists; annual validity | Link, short quotes |
| [Career Prayanam](https://careerprayanam.education.kerala.gov.in/) | E1 content, licence unstated | 2026-12-29 | Kerala course/institution information exists | Link only |
| [Avanti data sources](https://github.com/avantifellows/college-predictor/tree/main/data-sources) | E4 | 2026-12-29 | Programme schema, version registry | GPL-3.0 |
