# R18 — Website UI research and screen specification

**Date:** 29 December 2026  
**Status:** Research and proposed UI inventory; no UI implementation, live user test or Stitch screens generated.  
**Authority:** [CORE.md](../../CORE.md), [DESIGN.md](../../DESIGN.md), [MVP](MVP-AND-ROADMAP.md), [R08](R08-collaboration-features.md), [R09](R09-explainability-and-ux.md), [R17](R17-tech-stack-stitch-supabase.md).

## Quick navigation

- [Executive summary](#1-executive-summary)
- [Research method and evidence boundaries](#2-research-method-and-evidence-boundaries)
- [Existing product UI evidence](#3-existing-product-ui-evidence)
- [Proposed information architecture](#4-proposed-information-architecture)
- [Screen inventory](#5-pages-contents-and-buttons-proposed-screen-inventory)
- [Original layout wireframes](#6-how-the-key-screens-should-look-original-visual-arrangement)
- [Dialogs and reusable states](#7-dialogs-and-reusable-ui-states-not-separate-pages)
- [Interaction journeys](#8-interaction-journeys)
- [Design handoff order](#9-design-handoff-order)
- [Accessibility and validation](#10-accessibility-and-validation)
- [Evidence ledger](#11-evidence-ledger)

---

## 1. Executive summary

The product is a responsive **website**, with a public introduction and a student workspace centered on two major tasks: finding learning peers and choosing higher-education programmes. Existing platforms reveal useful patterns: subject-led discovery, peer profiles, request/inbox workflows, structured college filters, programme detail, and an ordered shortlist.

Recommend a shared account and dashboard, two clearly separated discovery sections, a consent-based request/message area, and a separate administration workspace for maintaining catalogue data and moderation. The supplied [DESIGN.md](../../DESIGN.md) retains the original blue-purple palette, fonts, spacing and component style with project-specific semantic tokens. Stitch is only where the owner creates visual designs; there is no Stitch integration in the application.

This study adds **22 proposed core screen types plus one optional comparison screen**, not 23 compulsory routes: dialogs and state variants reuse the same templates. Eligibility and catalogue data constraints, existing MVP scope and the 18+ proposal remain in force pending approval.

## 2. Research method and evidence boundaries

Read existing R01/R08/R09/R12/R17 and project scope before expanding the research. Examined public product pages, official step-by-step help documents, and actual UI templates/components in two GitHub projects. Documentation/software features are reported as evidence, not proof of usability. Authenticated competitor areas were not logged into; screenshots referenced by help articles were not independently visually inspected. Some public page text was retrieved from indexed search because direct page access failed. Do not claim pixel-level observations or copy competitor designs, text, icons, images or brand assets.

Questions: What pages exist? How do users move between them? Which data is visible? What controls initiate actions? Which patterns fit our scope? Which should be avoided? How can we translate them into an original responsive website?

## 3. Existing product UI evidence

### 3.1 Peer learning and student connection

#### [Knack — find tutor](https://help.joinknack.com/en/articles/3636895-finding-a-tutor), [search](https://help.joinknack.com/en/articles/5104786-searching-for-a-specific-tutor), [requests](https://help.joinknack.com/en/articles/3636985-responding-to-session-requests)

- **Pages and regions:** Tutor finder, search results, tutor profile, sessions
- **Controls and workflow:** Course/name search, help-request form, request session, accept; unavailable-course state
- **What we can learn:** Task-focused subject search, profile detail, explicit request status and action
- **What to avoid:** Payments, paid tutoring, actual session booking or video

#### [Unibuddy — Connect](https://help.unibuddy.co/en/articles/6676727-how-can-i-send-new-friends-a-direct-message-in-community), [Social Matching](https://help.unibuddy.co/en/articles/16354442-meet-your-future-uni-friends-with-social-matching-in-community)

- **Pages and regions:** Profile setup, Connect tab, profile previews, member list, inbox, desktop members sidebar
- **Controls and workflow:** Area-of-study filter, show results, message, profile completion, block/report
- **What we can learn:** Profile cards show relevant commonality, filter controls, conversation access, safety actions
- **What to avoid:** Unrestricted DM before consent; popularity/weekly match mechanics; social community extras

#### [Schoolhouse.world — register](https://schoolhouse.world/faq/en/article/how-do-i-register-for-a-sessionseries-y2npmd), [schedule](https://schoolhouse.world/faq/en/article/how-do-i-join-a-session-on-schoolhouse-nu40hl/)

- **Pages and regions:** Sidebar, session discovery, schedule/home
- **Controls and workflow:** Search, subject filter, register, upcoming sessions
- **What we can learn:** Clear main navigation, subject filters and primary action next to the relevant result
- **What to avoid:** Session registration/Zoom/classes, group sessions and schedules in MVP

#### [SkillSwap — UI template files](https://github.com/sahilppatel1807/skill_swap/tree/main/templates)

- **Pages and regions:** Skill directory, profile, inbox requests, messages, auth and settings
- **Controls and workflow:** Search, category chips, edit profile, add/edit/delete skill, incoming/sent tabs, accept/decline, disabled request states; message composer only with connections
- **What we can learn:** Existing source confirms a skill-card grid, two-tab requests and a two-pane chat; use the workflow pattern in our original layouts
- **What to avoid:** Their code, CSS, phrasing, brand; license not established


**Source-code evidence:** [skills.html](https://github.com/sahilppatel1807/skill_swap/blob/main/templates/skills.html) defines a heading, category filter row, search and skills grid, with each card changing its action depending on connection state. [profile.html](https://github.com/sahilppatel1807/skill_swap/blob/main/templates/profile.html) uses profile and skill editing forms. [requests.html](https://github.com/sahilppatel1807/skill_swap/blob/main/templates/requests.html) separates received and sent requests; [chat.html](https://github.com/sahilppatel1807/skill_swap/blob/main/templates/chat.html) shows connections on one side, conversation and input on the other, disabling messaging with no accepted connection. This matches R08's approved-direction workflow.

### 3.2 College and programme discovery

#### [Shiksha — college directory](https://www.shiksha.com/colleges/thiruvananthapuram), [counselling](https://www.shiksha.com/college-admission-counselling)

- **Pages and regions:** College listings, programme summary, contextual guidance
- **Controls and workflow:** Course count, exams, tuition information, compare and brochure actions; preference-based shortlist guidance
- **What we can learn:** Scan-friendly cards and structured details; transparent missing fees, compare and source links
- **What to avoid:** Sponsored placement blocks, paid or external counselling, unverified reviews, salary figures

#### [Collegedunia — BCA Kerala](https://collegedunia.com/course/bachelor-of-computer-applications-bca-colleges-in-kerala), [affiliated-college list](https://collegedunia.com/university/25646-kerala-university-ku-thiruvananthapuram/affiliated-bca-colleges-in-thiruvananthapuram)

- **Pages and regions:** Directory results table, filter lists, institution results
- **Controls and workflow:** City, degree, specialization, fee, affiliation filters; fee sorts; reset filters, view all courses, compare, brochure, apply
- **What we can learn:** Filters with visible reset, result counts, institution→course relationship, consistent metadata
- **What to avoid:** Advertising, rankings, placement scores, lead generation, internal application processing

#### [Careers360 university predictor](https://university.careers360.com/college-predictor)

- **Pages and regions:** Input-to-result recommendation flow, college comparison
- **Controls and workflow:** Exam/rank inputs, specialization filter, comparison
- **What we can learn:** Form → result, editable inputs and distinctions between required vs preferred values
- **What to avoid:** Admission probability, rank prediction or unsupported cutoffs

#### [Career Prayanam — Kerala government](https://careerprayanam.education.kerala.gov.in/), [advanced search](https://careerprayanam.education.kerala.gov.in/Home/filter), [FAQ](https://careerprayanam.education.kerala.gov.in/faq)

- **Pages and regions:** Course search, career-cluster browsing, advanced search, institution tab
- **Controls and workflow:** Course selector, search field, cluster filter, institution details
- **What we can learn:** Separate browse and search, Kerala-specific terminology, eligibility/duration/fees/source links
- **What to avoid:** Copying government portal content or restricted datasets; unrelated aptitude tests, jobs and counselling

#### [MGU CAP 2025 prospectus](https://cap.mgu.ac.in/ugcap/docs/UG_Prospectus_2025.pdf#page=50)

- **Pages and regions:** Option registration screenshot described by indexed PDF
- **Controls and workflow:** Rearrange/remove programme-college options and save preferences
- **What we can learn:** An ordered list of **programme + institution** choices with explicit persistence; not simply a college bookmark
- **What to avoid:** Reproducing official portal UI, submitting applications or assuming historical rule currency

#### [Avanti College Predictor](https://github.com/avantifellows/college-predictor)

- **Pages and regions:** College browser, comparison, preferences/choice builder from actual Next.js files
- **Controls and workflow:** Search by college/city/branch, dropdown filters and sort, remove active filter, result count, pick college and branch, add/remove options; wizard for location, branch and priorities
- **What we can learn:** Clear search controls, progressive preference form, compare equal offerings
- **What to avoid:** GPL-licensed code reuse, cut-off predictor, full admissions simulation, salary estimates without data


**Source-code evidence:** [pages/colleges.js](https://github.com/avantifellows/college-predictor/blob/main/pages/colleges.js) defines search, state, sort, institution type, stream and exam controls with result/loading/error states. [pages/compare.js](https://github.com/avantifellows/college-predictor/blob/main/pages/compare.js) defines up to three selected college+branch combinations and a horizontally scrollable comparison table. [components/ChoiceBuilder.js](https://github.com/avantifellows/college-predictor/blob/main/components/ChoiceBuilder.js) asks location, branch, priorities and goals progressively. We should use simpler local constraints, not replicate that interface.

### 3.3 Cross-module relationship

[Unibuddy Discover](https://unibuddy.com/discover/) allows students to search ambassadors by location, course and institution. Our proposed equivalent is **Find peers for this programme** from a programme detail page, using only opt-in discoverable students. A student must still send a request and receive acceptance before messaging. It is not an admissions consultancy or ambassador marketplace.

### 3.4 Research synthesis

| Repeated product pattern | Our decision |
|---|---|
| Sidebar/tab navigation, searchable results | Use a shared responsive shell with separate Peer Learning and Higher Education sections |
| Card previews and a detail route | Show actionable evidence at preview level, progressively disclose detail |
| Explicit request lifecycle and inbox | Requests and Messages are distinct destinations; accepted connections only |
| Search & filters plus optional preference form | Keep browse independent from personalized recommendations; allow edit to rerank |
| College directory and programme-specific details | Represent actual offering (course at an institution) as the unit of eligibility and saving |
| Compare or shortlist | Ordered preference list is core; comparison is useful but optional and requires verified comparable fields |
| Personalization based on profile | One account, separately editable learning and academic qualification data. Do not ask marks for peer matching |
| Empty/no-result screens | Explain next actions and unknown data; never invent candidates or hide uncertainty |

## 4. Proposed information architecture

```text
Public
  Home / Sign in / Create account / Account recovery / Privacy & terms

Student workspace
  Overview
  Peer learning
    Find peers → Peer profile → Request dialog
    Requests (Received / Sent)
    Messages (accepted connections)
  Higher education
    Explore (Catalogue / Recommended)
    Academic profile & preferences
    Institution details → Programme offering details
    Saved preferences (ordered)
    Compare (optional)
  Profile & settings
    Learning profile / Availability / Account & privacy

Protected admin workspace
  Overview
  Catalogue (Institutions / Programmes & offerings / Sources)
  Catalogue record editor & verification
  Reports / moderation
```

Use public nav (Home, How it works as a section link, Sign in, Get started). In an authenticated view, desktop sidebar: Overview, Find peers, Requests, Messages, Higher education, Saved choices; bottom Profile/settings and logout. Group related items under section labels, keep current route visibly active. Phone: compact header and a drawer or accessible menu; use the same route labels and no native-app assumptions. A bottom tab bar is not necessary on a responsive website.

Public landing may explain both functions; personal recommendations, peer browsing and messages require sign-in. Catalogue access can initially be authenticated; public catalogue exploration is a later decision, and private student or academic data is never public.

## 5. Pages, contents, and buttons (proposed screen inventory)

Screen IDs below are for design tracking, not UI-visible numbering. Pages may share a template, and related state variants are not new features. Actions shown must have a real purpose; do not show buttons for planned-but-not-implemented actions.

### Screen index

| Area | Count | Detailed screens |
|---|---:|---|
| Public and account | 5 | [P01 Landing](#p01--landing), [P02 Sign in](#p02--sign-in), [P03 Create account](#p03--create-account), [P04 Recovery](#p04--recovery), [P05 Privacy and terms](#p05--privacy--terms) |
| Student workspace | 8 | [S01 Overview](#s01--overview), [S02 Onboarding](#s02--learning-profile-onboarding), [S03 Profile](#s03--students-own-profile), [S04 Find peers](#s04--find-peers), [S05 Peer profile](#s05--peer-profile), [S06 Requests](#s06--requests), [S07 Messages](#s07--messages), [S08 Settings](#s08--settings) |
| Higher education | 5 | [E01 Higher education](#e01--higher-education), [E02 Academic profile](#e02--academic-qualifications--goals), [E03 Institution details](#e03--institution-details), [E04 Programme details](#e04--programme-offering-detail), [E05 Preference list](#e05--ordered-preference-list) |
| Admin workspace | 4 | [A01 Admin overview](#a01--admin-overview), [A02 Catalogue](#a02--catalogue-manager), [A03 Record editor](#a03--record-editor), [A04 Moderation](#a04--moderation) |
| Optional | 1 | [E06 Comparison](#e06--optional-comparison) |

**Total: 22 core screen types + 1 optional screen.**

### A. Public and account screens

#### P01 — Landing

**Route:** `/`

- **Screen content and layout:** Public header, two-column introduction (peer learning / higher study), simple how-it-works steps, footer
- **Primary action:** Get started
- **Additional actions and states:** Sign in; learn how it works; privacy/terms; no invented testimonials/stats

#### P02 — Sign in

**Route:** `/login`

- **Screen content and layout:** Centered light auth card; email, password
- **Primary action:** Sign in
- **Additional actions and states:** Create account, forgot password; invalid credentials/loading/verification required

#### P03 — Create account

**Route:** `/register`

- **Screen content and layout:** Name/display name, email, password, 18+ confirmation, policy acknowledgement
- **Primary action:** Create account
- **Additional actions and states:** Sign in; validation; email confirmation; under-18 gate

#### P04 — Recovery

**Route:** `/recover`

- **Screen content and layout:** Email request/reset password form variants
- **Primary action:** Send reset link / Set password
- **Additional actions and states:** Back to sign in; neutral sent message, invalid/expired link, retry

#### P05 — Privacy & terms

**Route:** `/legal`

- **Screen content and layout:** Readable text document with headings; explain profile visibility, data usage, reporting
- **Primary action:** Return / Back
- **Additional actions and states:** Separate privacy/terms tabs or routes on one template; no made-up legal assurances


### B. Shared student workspace

#### S01 — Overview

**Route:** `/app`

- **Screen content and layout:** Light sidebar, two prominent task cards, recent pending requests, saved-choice preview; only actual counts
- **Primary action:** Find peers / Explore higher education
- **Additional actions and states:** Resume setup, open requests/saved choices; new user state

#### S02 — Learning profile onboarding

**Route:** `/app/setup`

- **Screen content and layout:** Short stepper: institution/course (optional where applicable), subject intent/level, mode/language/availability, visibility
- **Primary action:** Continue / Finish
- **Additional actions and states:** Back, add/remove subject, skip optional inputs; save draft or exit

#### S03 — Student's own profile

**Route:** `/app/profile`

- **Screen content and layout:** Display name, institution/course/year, teach/learn subjects, availability and visibility sections
- **Primary action:** Edit profile / Save changes
- **Additional actions and states:** Add subject, edit/remove, manage availability; unsaved changes; no marks here

#### S04 — Find peers

**Route:** `/app/peers`

- **Screen content and layout:** Search & filters (subject, intent, level, mode, language, availability), result count, card grid/list, explanations
- **Primary action:** Send request
- **Additional actions and states:** Profile, clear filters, edit learning preferences; request pending/accepted/declined/no-match

#### S05 — Peer profile

**Route:** `/app/peers/:id`

- **Screen content and layout:** Avatar/initials, discoverable name/course, offered/wanted topics and level, overlap, shared availability, plain-language reason
- **Primary action:** Send request
- **Additional actions and states:** Back, block/report; Message only if accepted; unavailable/private profile

#### S06 — Requests

**Route:** `/app/requests`

- **Screen content and layout:** Received/Sent tabs, request cards with subject, date, preview and state
- **Primary action:** Accept (received)
- **Additional actions and states:** Decline, cancel (sent pending), view profile, message after accepted; expired/empty/loading

#### S07 — Messages

**Route:** `/app/messages`

- **Screen content and layout:** Desktop two-pane accepted connection list and conversation; mobile list→thread
- **Primary action:** Send message
- **Additional actions and states:** Back to inbox, block/report; disabled composer without accepted connection, retry send, unread state derived from data if implemented

#### S08 — Settings

**Route:** `/app/settings`

- **Screen content and layout:** Account, visibility and safety, blocked accounts, privacy/data controls
- **Primary action:** Save preferences
- **Additional actions and states:** Change password, unblock, export data, delete account confirmation, sign out


### C. Higher-education workspace

#### E01 — Higher education

**Route:** `/app/education`

- **Screen content and layout:** Catalogue/Recommended tabs; search, district, study level, subject/course, institution type and fee (if verified), filter count, sort
- **Primary action:** Get recommendations / View details
- **Additional actions and states:** Edit preferences, clear filters, save eligible offering; optional compare toggle; separate Eligible and Needs information views

#### E02 — Academic qualifications & goals

**Route:** `/app/education/preferences`

- **Screen content and layout:** Step 1 previous qualification/subjects/marks as applicable; step 2 intended course/level, interests, location, budget, institution type; step 3 review
- **Primary action:** Save & find recommendations
- **Additional actions and states:** Back, skip optional preferences, clear previous draft, edit; missing required field explanation

#### E03 — Institution details

**Route:** `/app/education/institutions/:id`

- **Screen content and layout:** Name, district, type, university affiliation/verified identity, official source link, available verified offerings
- **Primary action:** View programme
- **Additional actions and states:** Filter offerings, open official institution website; no fabricated imagery or facts

#### E04 — Programme offering detail

**Route:** `/app/education/programmes/:id`

- **Screen content and layout:** Programme + institution, duration/fee if verified, academic year, eligibility verdict and rule text/reasons, preferences fit, official source, missing data, peer entry
- **Primary action:** Save choice (only eligible) / Complete missing information
- **Additional actions and states:** Open source, back, find opt-in peers for programme; expired rule warning, unknown fee, ineligible explanation

#### E05 — Ordered preference list

**Route:** `/app/education/saved`

- **Screen content and layout:** Saved programme+institution pairs, verified year, verdict, rank order, missing/stale flags
- **Primary action:** Save order
- **Additional actions and states:** Move up/down (keyboard-friendly), remove, view details; unsaved, empty, outdated rule state; explicitly not an application submission

#### E06 — Optional comparison

**Route:** `/app/education/compare`

- **Screen content and layout:** Up to 2–3 programme offerings side by side; compare the same fields and fees on the same basis; show unknown
- **Primary action:** Compare selected
- **Additional actions and states:** Add/remove option, save eligible choices; mobile stacked comparison or scroll with row labels; defer if insufficient accurate data


### D. Admin workspace

#### A01 — Admin overview

**Route:** `/admin`

- **Screen content and layout:** Verified/draft/expired offering counts, outstanding review queue, open reports; links to records
- **Primary action:** Review pending records
- **Additional actions and states:** Open catalogue/reports; empty status, permission denied

#### A02 — Catalogue manager

**Route:** `/admin/catalogue`

- **Screen content and layout:** Tabs for institutions, offerings/programmes and source registry; search, year/status/district filters, table of review state
- **Primary action:** Add record
- **Additional actions and states:** Edit/view, filter, verify if authorized, expire/supersede via confirmation; no destructive row buttons without confirmation

#### A03 — Record editor

**Route:** `/admin/catalogue/:id`

- **Screen content and layout:** Context-specific fields: institution/programme relationship, qualifications/rules, source URL/page, year, expiry, fees only when verified, status; preview card
- **Primary action:** Save draft / Submit for review
- **Additional actions and states:** Verify/publish if authorized and quality gates pass, return for correction, cancel/expire; validation, unsupported rule warning

#### A04 — Moderation

**Route:** `/admin/reports`

- **Screen content and layout:** Reports list, status filters, restricted details, reason/context, reviewer action log
- **Primary action:** Review report
- **Additional actions and states:** Resolve/dismiss or restrict as authorized, record reason, do not expose private reports to other users


R12 proposes curation and review roles; interface permissions are server-enforced. Do not create an institutional admin role, separate researcher portal or extra dashboard without approval. The screens above reflect the existing MVP proposal, not a decision to broaden scope.

## 6. How the key screens should look (original visual arrangement)

Use DESIGN.md tokens and typography. These are original layout descriptions, not competitor reproductions.

### Peer discovery (desktop)

```text
┌─────────────┬─────────────────────────────────────────────────┐
│ Overview    │ Find peers                                      │
│ Find peers  │ [ Search subject __________________ ] [Filter]   │
│ Requests    │ [Can help me] [Mutual exchange] [I can help]      │
│ Messages    │ Filter chips · Clear filters                     │
│ Education   │                                                 │
│ Saved       │ ┌───────────────────┐  ┌───────────────────┐    │
│             │ │ Avatar + name     │  │ Avatar + name     │    │
│             │ │ Subject · level   │  │ Subject · level   │    │
│             │ │ Can help / needs  │  │ Can help / needs  │    │
│             │ │ Why this match    │  │ Why this match    │    │
│             │ │ View    Request   │  │ View    Request   │    │
│ Profile     │ └───────────────────┘  └───────────────────┘    │
└─────────────┴─────────────────────────────────────────────────┘
```

Cards present relevant skills, shared time if known, learning intent, mode and specific reason. Avoid unexplained scores and decorative progress rings. When filters yield no candidates, provide edit subjects or widen availability; do not silently show incompatible people.

### Higher education results

```text
┌────────────────────────────────────────────────────────────────┐
│ Higher education       [Catalogue] [Recommended]                │
│ [Search courses/institutions] [Filters] [Edit preferences]      │
│ Study level · district · interests · sort                       │
│ ┌────────────────────────────────────┬───────────────────────┐  │
│ │ Programme @ institution            │ Your preferences      │  │
│ │ Location · verified year           │ Qualification level   │  │
│ │ Eligible / Needs information       │ Location / budget     │  │
│ │ Why this suits you                 │ Edit                   │  │
│ │ Rule source · fee if verified      │ Saved choices         │  │
│ │ View details       Save choice     │ View list              │  │
│ └────────────────────────────────────┴───────────────────────┘  │
│ Needs information (separate section; not ranked as eligible)    │
└────────────────────────────────────────────────────────────────┘
```

Prefer full-width list on smaller devices. Make the qualification/filter settings visible without taking most of the screen. Eligibility status comes before preference reasons; the source/year and known/unknown information are readable, not hidden behind an icon. In catalogue mode, a record may be unassessed; do not label every offering eligible. Ineligible is excluded from ranked suggestions; failing rules can be explained in a separate detail/check context.

### Programme detail and messages

- Detail: a clear page title and a compact metadata section; eligibility rule, verification year and why-this-recommendation section stacked before secondary actions. Official links open the source; a save button is gated by known eligibility. The peer entry is contextual, not the primary admissions action.
- Chat: a quiet two-pane layout with accepted peer list and visible subject/request context above the message history. A text input and send button at bottom; block/report in a clearly labeled menu. No attachment, call or video icons for unavailable functions.
- Saved list/admin: compact rows with essential columns only; clear move up/down or edit actions instead of hidden gestures. Responsive cards for narrow screens.

## 7. Dialogs and reusable UI states (not separate pages)

| Element | Required interaction |
|---|---|
| Send request | Subject/intent summary, editable short message, send/cancel, success and pending state; prevent duplicate requests |
| Add/edit subject | Canonical search, free-text fallback, intent, level; save/cancel |
| Availability editor | Weekday and time-slot selection, clear/save; optional for helper mode |
| Filter drawer | Apply, clear, close; retain selected filters |
| Block/report | Clear effect, reason where relevant, confirm/cancel; remove prevented conversations |
| Delete account | Explicit confirmation, result/error and sign-out; no accidental deletion |
| Source/rule detail | Rule, academic year, official link, missing information; no claims of admission chance |
| Expire or verify admin record | Source freshness and required fields, confirmation, operator result; no bypassing quality gates |
| Global feedback | Skeleton, offline/network error, retry, success acknowledgement; preserve submitted input on failure |

Use empty states specific to the context: no matches, no incoming or sent requests, no accepted conversations, no verified programme results, incomplete academic details, no saved choices, no matching admin records. Provide fixable next actions rather than generic illustration-only screens.

## 8. Interaction journeys

1. **Learning:** Home → sign up (18+) → learning setup → find peers → view peer → send request → received/sent status → mutual acceptance → text conversation.
2. **Education:** dashboard → education → browse or enter academic preferences → eligible and unknown results → programme detail/official source → save → order preference list. To resolve unknown, open the exact missing input then rerun.
3. **Connecting modules:** programme detail → find opt-in peers associated with programme → normal peer request workflow.
4. **Maintenance:** admin catalogue → source/record draft → review → verify/publish → display source and year → expire or supersede on rule change.
5. **Safety:** profile or conversation → report/block → relevant state update; settings → account export/delete.

## 9. Design handoff order

- [Batch 01 — Stitch Rapid prompt and prompting research](../design/STITCH-BATCH-01.md): landing, sign in, create account, recovery and student overview.

The owner generates the web designs in Stitch manually. This is a sequencing recommendation, not a prompt or a request to integrate Stitch. Each batch uses approved design tokens; generate desktop and mobile variants where useful without making separate native app screens.

| Batch | Screens | Why |
|---|---|---|
| 1 | P01–P04, S01 | Establish identity, auth and main workspace |
| 2 | S02–S06 | Define learning profile, peer discovery and requests |
| 3 | S07, S08, E01–E03 | Complete collaboration and begin education exploration |
| 4 | E04, E05, P05 | Complete eligibility, preference list, legal template |
| 5 | A01–A04 | Separate catalogue and moderation workspace |
| Optional | E06 | Compare if approved and comparable data exists |

For each screen specify default, loading, empty/error, and crucial domain-specific variants. Preserve a common nav shell and responsive layout. Screens may be consolidated if Stitch or implementation benefits from fewer visual variants.

## 10. Accessibility and validation

Follow [WCAG 2.2](https://www.w3.org/TR/WCAG22/) with an AA target, use visible focus indicators, persistent labels, meaningful headings, keyboard navigation, contrast tests and sufficient target size; aim for 44px comfortable touch targets. Keep optional academic fields optional, state language clear, and ensure controls do not rely on hover, color or dragging alone. Test 360px/768px/1440px candidate viewports and check zoom/long text; support English first with localization-ready labels per R09 and verify Malayalam if enabled. Maintain no fake ratings, no fake eligibility/fees, and no graphics that imply measured accuracy.

Validation proposal (not performed): walk five consenting adult students through add-subject, find peer/request, check eligibility, resolve a missing field, and save/reorder. Separately verify admin publication and role restrictions. Inspect navigation, task completion, error handling, explanation comprehension, accessibility and mobile layout. Do not treat screenshots or templates as functional validation.

## 11. Evidence ledger

All sources accessed 29 December 2026. E3 product/help documentation (reported behavior); E4 actual repository files (source inspected, no code reuse); E1 official sources/standard. Links/summaries only; no competitor screenshots or source code redistributed.

| Source | Level | Actual evidence / limits |
|---|---|---|
| [Knack finder](https://help.joinknack.com/en/articles/3636895-finding-a-tutor), [search](https://help.joinknack.com/en/articles/5104786-searching-for-a-specific-tutor), [requests](https://help.joinknack.com/en/articles/3636985-responding-to-session-requests) | E3 | Documented flows; not logged-in inspection |
| [Unibuddy Connect](https://help.unibuddy.co/en/articles/6676727-how-can-i-send-new-friends-a-direct-message-in-community), [matching](https://help.unibuddy.co/en/articles/16354442-meet-your-future-uni-friends-with-social-matching-in-community), [Discover](https://unibuddy.com/discover/) | E3 | Profile previews, filter, inbox, safety, institution/course context |
| [Schoolhouse register](https://schoolhouse.world/faq/en/article/how-do-i-register-for-a-sessionseries-y2npmd), [schedule](https://schoolhouse.world/faq/en/article/how-do-i-join-a-session-on-schoolhouse-nu40hl/) | E3 | Sidebar, subject search, register, schedule |
| [SkillSwap templates](https://github.com/sahilppatel1807/skill_swap/tree/main/templates) | E4 | Template layout/actions, license not established; patterns only |
| [Shiksha directory](https://www.shiksha.com/colleges/thiruvananthapuram), [guidance](https://www.shiksha.com/college-admission-counselling) | E3 | Public listing text and controls; no data copied |
| [Collegedunia BCA Kerala](https://collegedunia.com/course/bachelor-of-computer-applications-bca-colleges-in-kerala), [affiliates](https://collegedunia.com/university/25646-kerala-university-ku-thiruvananthapuram/affiliated-bca-colleges-in-thiruvananthapuram) | E3 | Filters/sort/list/courses actions, public text |
| [Careers360 predictor](https://university.careers360.com/college-predictor) | E3 | Inputs, specialization and comparison; not model validation |
| [Career Prayanam](https://careerprayanam.education.kerala.gov.in/), [advanced search](https://careerprayanam.education.kerala.gov.in/Home/filter), [FAQ](https://careerprayanam.education.kerala.gov.in/faq) | E1 | Indexed public controls; direct open unavailable; reuse not established |
| [MGU prospectus 2025 p.50](https://cap.mgu.ac.in/ugcap/docs/UG_Prospectus_2025.pdf#page=50) | E1 | Historical preference-list interaction, not current admission guidance |
| [Avanti colleges](https://github.com/avantifellows/college-predictor/blob/main/pages/colleges.js), [compare](https://github.com/avantifellows/college-predictor/blob/main/pages/compare.js), [choice builder](https://github.com/avantifellows/college-predictor/blob/main/components/ChoiceBuilder.js) | E4 | Search/dropdowns, side-by-side comparison, preference wizard; GPL-3.0, no code copied |
| [W3C WCAG 2.2](https://www.w3.org/TR/WCAG22/) | E1 | Accessibility criteria |

**Conclusion:** UI information architecture and controls are now specified for owner review and original Stitch designs. No competitor visual style is being reproduced. The exact layouts and optional comparison feature are proposals, to be refined with the owner and validated against actual data/permissions.
