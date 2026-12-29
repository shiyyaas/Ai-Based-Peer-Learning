# R11 — Security, privacy, safety and fairness

**Status:** Complete as a design position. **Not legal advice.**
**Date:** 29 December 2026.

## Executive summary

Three legal facts shape the product more than any technical control:

1. **A "child" is anyone under 18** under the Digital Personal Data Protection
   Act, 2023. Before processing a child's personal data, a Data Fiduciary must
   obtain **verifiable consent of the parent or lawful guardian**, and must not
   track, behaviourally monitor or target advertising at children (Section 9).
2. **Most first-year undergraduates are 17–18.** KEAM requires applicants to have
   completed 17 by 31 December of the admission year, so a share of the target
   audience is legally a child.
3. **The DPDP Rules, 2025 were notified on 13–14 November 2025** with a phased
   timetable: the Data Protection Board first, Consent Managers within a year, and
   Data Fiduciary obligations within eighteen months.

**Recommended decision for the MVP: restrict registration to users aged 18 or
over**, with a self-declared age band and a hard block for "under 18". This avoids
building a parental-consent verification mechanism that a student project cannot
operate credibly, at the cost of excluding some first-year students. The limitation
must be stated in the README and the report. The alternative — a parental consent
flow — is documented but not recommended for the MVP.

Beyond privacy, the main risks are harassment, fake profiles and contact
harvesting, followed by wrong eligibility advice. Controls for each are listed
below.

## Research objectives

1. Establish which legal obligations apply to a student peer platform in India.
2. Decide the registration-age policy.
3. Build a threat model with proportionate controls.
4. Set data-minimisation and retention rules.
5. Address fairness in exposure and in recommendation.

## Legal and policy sources

| Fact | Source | Level |
|---|---|---|
| "child" means an individual who has not completed eighteen years | DPDP Act 2023, s.2(f) | E1 |
| Verifiable parental consent required before processing a child's data | DPDP Act 2023, s.9(1) | E1 |
| No processing likely to cause detrimental effect on a child's well-being | s.9(2) | E1 |
| No tracking or behavioural monitoring of children, no targeted advertising at children | s.9(3) | E1 |
| Data Fiduciary determines purpose and means of processing | s.2(i) | E1 |
| DPDP Rules 2025 notified; phased implementation | PIB release, 14 Nov 2025; MeitY rules page | E1 |
| Government-stated phases: Board; Consent Managers within one year; Data Fiduciary obligations within eighteen months | Lok Sabha answer, 12 Aug 2026 | E1 |
| Secondary summary dating consent-manager rules to 13 Nov 2026 and fiduciary compliance to 13 May 2027 | Bar & Bench law-firm note | E3 |

This section records what the sources say. It is not a legal opinion, and the
project should take advice before any public launch with real student data.

## Existing software and implementations

| Implementation | Security posture | Evidence | What we take or avoid |
|---|---|---|---|
| [Dronacharya](https://github.com/Harsh19012003/Dronacharya) | SMTP password in source; a login path that iterates users without verifying a password; unused geocoding key in comments | E4 | Avoid everything; used as the concrete counter-example |
| [skill_swap](https://github.com/sahilppatel1807/skill_swap) | PBKDF2 password hashing; ownership checks on accept and decline | E4 | Take: per-object permission checks |
| [Unibuddy](https://help.unibuddy.co/en/articles/16354442-meet-your-future-uni-friends-with-social-matching-in-community) | Matches limited to three per week; no public contact details | E3 | Take: scarcity as an anti-abuse control |
| RiPPLE and Jiang et al. | Exposure concentration among high performers | E2 | Take: fairness as a security-adjacent requirement |

## Comparison of age-gate options and the decision

| Option | Compliance burden | Reach | Risk | Decision |
|---|---|---|---|---|
| **18+ only, self-declared, hard block below 18** | Low | Excludes some first-years | A determined minor can lie; no verification | **Recommended for MVP** |
| Parental consent flow with verification | High: identity of guardian, revocation, records | Full reach | Cannot be done credibly by a student project; weak verification is worse than none | Not now |
| No age check | None | Full reach | Non-compliance with s.9 | Rejected |

Implementation notes for the 18+ option:

- Ask for an age band, not a date of birth ("under 18 / 18 or older"). Less data.
- If "under 18" is selected, show a clear message and do not create an account.
- Do not claim "verified adults". Say "accounts are for users 18 and over".
- Revisit if the owner wants to pilot in a first-year classroom; that requires the
  parental-consent design.

## Data minimisation

| Field | Purpose | Retention | Visibility |
|---|---|---|---|
| Display name or nickname | Identify the peer | Until account deletion | Peers only |
| Institution, year | Relevance, context | Until deletion | Optional, peers only |
| Subjects + level + intent | Matching | Until deletion | Peers only |
| Availability slots | Feasibility | Until deletion | Peers only |
| Language, mode preference | Matching | Until deletion | Peers only |
| Plus Two stream/subjects/percentage | Eligibility only | Until deletion | **Never shown to peers** |
| District | Proximity ranking | Until deletion | Peers see approximate area only if the student allows |
| Messages | Coordination | Until deletion or 12 months of inactivity | Thread participants |
| Session rating | Helper quality | Until deletion | Aggregated only |
| IP address / logs | Security | 30 days | Staff only, no third-party analytics |

Explicitly not collected: date of birth, gender, photo, phone number, email to
peers, marks shown publicly, caste/category (unless later required for
reservation-aware eligibility, which would need a separate purpose and consent).

## Threat model

| Threat | Scenario | Impact | Control |
|---|---|---|---|
| Fake profile / catfishing | Someone poses as a student to contact others | Harassment, trust loss | Institution-optional but encouraged; report/block; rate limits; no direct contact details |
| Harassment after a decline | Repeated requests, abusive messages | Harm | Block cancels all; request limits; decline cooldown; report with message id |
| Contact harvesting / scraping | Automated collection of student profiles | Privacy breach | Auth required for all profile data; rate limiting; no public profile pages; no search-engine indexing |
| Credential stuffing | Reused passwords | Account takeover | Argon2id hashing, login rate limit, generic error messages |
| Session hijacking | Stolen cookie | Impersonation | HttpOnly, Secure, SameSite=Lax cookies; short session lifetime; rotate on login |
| CSRF | Forged state-changing request | Unauthorised actions | CSRF tokens on forms; SameSite cookies |
| IDOR | Changing an id in a URL to read someone else's messages | Privacy breach | Object-level authorisation on every read |
| Injection | Malicious input in profile or message | Data loss | ORM parameterisation; output escaping in templates |
| Spam / solicitation | Tutoring ads, paid offers | Abuse | Rate limits, contact-detail detection, report category |
| Wrong eligibility | A student relies on an incorrect verdict | Wasted year, financial harm | Three-valued verdict, verbatim rule, source link, "not a guarantee", golden-set CI |
| Data loss | DB failure | Loss of users' work | Daily backup, tested restore |
| Dependency compromise | Malicious package update | Full compromise | Pinned versions, review before upgrades, no `postinstall` scripts from untrusted sources |

Out of scope for the MVP but noted: denial-of-service protection beyond basic rate
limits, image uploads (and their malware risk), and end-to-end encrypted messaging.

## Authentication and authorisation

- Passwords: Argon2id (or bcrypt with a work factor ≥ 12) via a maintained
  library; never custom hashing.
- Sessions: server-side, opaque random id, `HttpOnly`, `Secure`, `SameSite=Lax`,
  2-week idle expiry, rotation on privilege change.
- Authorisation: a single helper `require_owner(student_id, current_user)` used by
  every object-level read; tests for cross-user access.
- Admin: separate role, separate login path, no self-service elevation.
- No API keys or SMTP passwords in source. The Dronacharya repository (R01) is the
  concrete counter-example: a Gmail app password committed in `app.py`, and a login
  function that never checks the password.

## Fairness

| Risk | Mechanism | Mitigation |
|---|---|---|
| Popular helpers get all requests; others get none | Reciprocal ranking rewards strong profiles | Weekly exposure cap; "new helper" label; rotate ties by exposure count |
| New users invisible | Reciprocal ranking requires a teaching offer | One-way helper mode; onboarding prompt; R04 exposure experiment |
| Course or department imbalance | Dense departments dominate matches | Report coverage per department in the pilot |
| Language or mode filtering excludes students | Preference filters can silently shrink the pool | Treat as soft preference with explicit "either/mixed" |
| Sensitive attributes used for matching | Gender, marks, personality | Excluded from scoring (R03) |
| Eligibility rules that depend on category/nativity | Not modelled yet | Show "unknown" rather than assuming a category; never guess |

Fairness is measured, not asserted: coverage and new-user visibility are metrics
in [R07](R07-evaluation.md).

## Data-subject rights (practical implementation)

| Right | Implementation in MVP |
|---|---|
| Access | "Download my data" produces a JSON with profile, subjects, requests, messages |
| Correction | Editable profile fields |
| Erasure | "Delete account" removes personal rows; messages replaced with "[deleted user]" |
| Withdraw consent | Delete account doubles as withdrawal; explained in the notice |
| Grievance | A contact address and a stated response time in the footer |

The consent notice must be standalone, plain language, and list what is collected
and why, consistent with the Rules' notice requirements.

## Incident response (minimal)

1. Detect: error monitoring and user reports.
2. Contain: revoke sessions, disable the affected account, rotate secrets.
3. Assess: what data, how many users, what harm.
4. Notify: affected users promptly; the Board where required.
5. Record: a short post-incident note in the repository (no personal data).

## Findings

1. The age decision is the highest-leverage privacy choice, and it is cheap if made
   before building registration.
2. Data minimisation removes most of the risk: no marks to peers, no date of birth,
   no photos, no public profiles.
3. The most likely real-world harm is not a data breach but harassment between
   students; block/report/rate limits matter more than exotic controls.
4. Wrong eligibility advice is a safety issue, not just a quality issue.
5. The DPDP transition period is an opportunity: build to the obligations now,
   because retrofitting consent records and erasure is much harder.

## Limitations

- Not legal advice; no lawyer reviewed this.
- Verification of a user's student status is not designed. A determined outsider
  can register.
- No penetration test.
- The Rules' detailed requirements (notice format, consent manager interaction,
  breach reporting form) were read through government summaries and secondary
  commentary, not the full gazette text.

## Recommended decisions

1. 18+ registration for the MVP, with a clear limitation statement.
2. Minimise data as in the table; marks never visible to peers.
3. Argon2id, server-side sessions, CSRF tokens, object-level authorisation.
4. Block, report, rate limit and contact-detail warnings in the first release.
5. No third-party analytics, ad scripts or trackers.
6. Verbatim rule quotes plus "not an admission guarantee" on every programme card.
7. Exposure caps and coverage metrics as fairness controls.
8. Secrets only in environment variables; a pre-commit check for obvious secrets.

## Implementation implications

- Add `is_adult` (or `age_band`) to the student table and enforce at registration.
- Build the authorisation helper and its tests before any messaging feature.
- Log request ids and error codes, never message bodies or marks.
- Add a `deleted_at` soft-delete path and a hard-delete job, so erasure is real.
- Write the consent notice as a versioned document in the repository.

## Evidence ledger

| Source | Level | Accessed | Claim supported | Reuse |
|---|---|---|---|---|
| [DPDP Act 2023 (Gazette)](https://egazette.gov.in/WriteReadData/2023/248045.pdf) | E1 | 2026-12-29 | Child definition; s.9 consent and monitoring limits; Data Fiduciary definition | Quote, link |
| [MeitY DPDP Rules 2025 page](https://www.meity.gov.in/documents/act-and-policies/digital-personal-data-protection-rules-2025-gDOxUjMtQWa) | E1 | 2026-12-29 | Rules notified 14.11.2025; enforcement timeline documents | Link |
| [PIB, 14 Nov 2025](https://www.pib.gov.in/PressReleasePage.aspx?PRID=2190014&lang=2&reg=3) | E1 | 2026-12-29 | Rules notified; 18-month phased compliance | Quote, link |
| [Lok Sabha Q.3943, 12 Aug 2026](https://sansad.in/getFile/lsapps/loksabhaquestions/annex/188/AU3943_458sox.pdf) | E1 | 2026-12-29 | Phase description; penalties up to ₹250 crore | Quote, link |
| [Bar & Bench note](https://www.barandbench.com/law-firms/view-point/meity-notifies-final-digital-personal-data-protection-rules-2025) | E3 | 2026-12-29 | Dates for consent managers and fiduciary compliance | Cite as secondary |
| [KEAM 2026 prospectus](https://www.cee.kerala.gov.in/keam2026/pdf/Prospectus.pdf) | E1 | 2026-12-29 | 17-year minimum age | Quote, link |
| [Dronacharya app.py](https://github.com/Harsh19012003/Dronacharya/blob/master/app.py) | E4 | 2026-12-29 | Concrete credential and auth failures | No licence |
