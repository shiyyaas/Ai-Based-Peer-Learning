# R18 — Website UI research and screen specification

**Date:** 29 December 2026  
**Status:** Research and proposed UI inventory; no UI implementation, live user test or Stitch screens generated.  
**Authority:** [CORE.md](../../CORE.md), [DESIGN.md](../../DESIGN.md), [MVP](MVP-AND-ROADMAP.md), [R08](R08-collaboration-features.md), [R09](R09-explainability-and-ux.md), [R17](R17-tech-stack-stitch-supabase.md).

## 1. Executive summary

The product is a responsive **website**, with a public introduction and a student workspace centered on two major tasks: finding learning peers and choosing higher-education programmes. Existing platforms reveal useful patterns: subject-led discovery, peer profiles, request/inbox workflows, structured college filters, programme detail, and an ordered shortlist.

Recommend a shared account and dashboard, two clearly separated discovery sections, a consent-based request/message area, and a separate administration workspace for maintaining catalogue data and moderation. The supplied [DESIGN.md](../../DESIGN.md) retains the original blue-purple palette, fonts, spacing and component style with project-specific semantic tokens. Stitch is only where the owner creates visual designs; there is no Stitch integration in the application.

This study adds **22 proposed core screen types plus one optional comparison screen**, not 23 compulsory routes: dialogs and state variants reuse the same templates. Eligibility and catalogue data constraints, existing MVP scope and the 18+ proposal remain in force pending approval.

## 2. Research method and evidence boundaries

Read existing R01/R08/R09/R12/R17 and project scope before expanding the research. Examined public product pages, official step-by-step help documents, and actual UI templates/components in two GitHub projects. Documentation/software features are reported as evidence, not proof of usability. Authenticated competitor areas were not logged into; screenshots referenced by help articles were not independently visually inspected. Some public page text was retrieved from indexed search because direct page access failed. Do not claim pixel-level observations or copy competitor designs, text, icons, images or brand assets.

Questions: What pages exist? How do users move between them? Which data is visible? What controls initiate actions? Which patterns fit our scope? Which should be avoided? How can we translate them into an original responsive website?

## 3. Existing product UI evidence

### 3.1 Peer learning and student connection

| Reference | Observed page/region | Observed controls or flow | Transferable UI pattern | Don't copy |
|---|---|---|---|---|
| [Knack — find tutor](https://help.joinknack.com/en/articles/3636895-finding-a-tutor), [search](https://help.joinknack.com/en/articles/5104786-searching-for-a-specific-tutor), [requests](https://help.joinknack.com/en/articles/3636985-responding-to-session-requests) | Tutor finder, search results, tutor profile, sessions | Course/name search, help-request form, request session, accept; unavailable-course state | Task-focused subject search, profile detail, explicit request status and action | Payments, paid tutoring, actual session booking or video |
| [Unibuddy — Connect](https://help.unibuddy.co/en/articles/6676727-how-can-i-send-new-friends-a-direct-message-in-community), [Social Matching](https://help.unibuddy.co/en/articles/16354442-meet-your-future-uni-friends-with-social-matching-in-community) | Profile setup, Connect tab, profile previews, member list, inbox, desktop members sidebar | Area-of-study filter, show results, message, profile completion, block/report | Profile cards show relevant commonality, filter controls, conversation access, safety actions | Unrestricted DM before consent; popularity/weekly match mechanics; social community extras |
| [Schoolhouse.world — register](https://schoolhouse.world/faq/en/article/how-do-i-register-for-a-sessionseries-y2npmd), [schedule](https://schoolhouse.world/faq/en/article/how-do-i-join-a-session-on-schoolhouse-nu40hl/) | Sidebar, session discovery, schedule/home | Search, subject filter, register, upcoming sessions | Clear main navigation, subject filters and primary action next to the relevant result | Session registration/Zoom/classes, group sessions and schedules in MVP |
| [SkillSwap — UI template files](https://github.com/sahilppatel1807/skill_swap/tree/main/templates) | Skill directory, profile, inbox requests, messages, auth and settings | Search, category chips, edit profile, add/edit/delete skill, incoming/sent tabs, accept/decline, disabled request states; message composer only with connections | Existing source confirms a skill-card grid, two-tab requests and a two-pane chat; use the workflow pattern in our original layouts | Their code, CSS, phrasing, brand; license not established |

**Source-code evidence:** [skills.html](https://github.com/sahilppatel1807/skill_swap/blob/main/templates/skills.html) defines a heading, category filter row, search and skills grid, with each card changing its action depending on connection state. [profile.html](https://github.com/sahilppatel1807/skill_swap/blob/main/templates/profile.html) uses profile and skill editing forms. [requests.html](https://github.com/sahilppatel1807/skill_swap/blob/main/templates/requests.html) separates received and sent requests; [chat.html](https://github.com/sahilppatel1807/skill_swap/blob/main/templates/chat.html) shows connections on one side, conversation and input on the other, disabling messaging with no accepted connection. This matches R08's approved-direction workflow.

### 3.2 College and programme discovery

| Reference | Observed page/region | Observed controls or flow | Transferable UI pattern | Don't copy |
|---|---|---|---|---|
| [Shiksha — college directory](https://www.shiksha.com/colleges/thiruvananthapuram), [counselling](https://www.shiksha.com/college-admission-counselling) | College listings, programme summary, contextual guidance | Course count, exams, tuition information, compare and brochure actions; preference-based shortlist guidance | Scan-friendly cards and structured details; transparent missing fees, compare and source links | Sponsored placement blocks, paid or external counselling, unverified reviews, salary figures |
| [Collegedunia — BCA Kerala](https://collegedunia.com/course/bachelor-of-computer-applications-bca-colleges-in-kerala), [affiliated-college list](https://collegedunia.com/university/25646-kerala-university-ku-thiruvananthapuram/affiliated-bca-colleges-in-thiruvananthapuram) | Directory results table, filter lists, institution results | City, degree, specialization, fee, affiliation filters; fee sorts; reset filters, view all courses, compare, brochure, apply | Filters with visible reset, result counts, institution→course relationship, consistent metadata | Advertising, rankings, placement scores, lead generation, internal application processing |
| [Careers360 university predictor](https://university.careers360.com/college-predictor) | Input-to-result recommendation flow, college comparison | Exam/rank inputs, specialization filter, comparison | Form → result, editable inputs and distinctions between required vs preferred values | Admission probability, rank prediction or unsupported cutoffs |
| [Career Prayanam — Kerala government](https://careerprayanam.education.kerala.gov.in/), [advanced search](https://careerprayanam.education.kerala.gov.in/Home/filter), [FAQ](https://careerprayanam.education.kerala.gov.in/faq) | Course search, career-cluster browsing, advanced search, institution tab | Course selector, search field, cluster filter, institution details | Separate browse and search, Kerala-specific terminology, eligibility/duration/fees/source links | Copying government portal content or restricted datasets; unrelated aptitude tests, jobs and counselling |
| [MGU CAP 2025 prospectus](https://cap.mgu.ac.in/ugcap/docs/UG_Prospectus_2025.pdf#page=50) | Option registration screenshot described by indexed PDF | Rearrange/remove programme-college options and save preferences | An ordered list of **programme + institution** choices with explicit persistence; not simply a college bookmark | Reproducing official portal UI, submitting applications or assuming historical rule currency |
| [Avanti College Predictor](https://github.com/avantifellows/college-predictor) | College browser, comparison, preferences/choice builder from actual Next.js files | Search by college/city/branch, dropdown filters and sort, remove active filter, result count, pick college and branch, add/remove options; wizard for location, branch and priorities | Clear search controls, progressive preference form, compare equal offerings | GPL-licensed code reuse, cut-off predictor, full admissions simulation, salary estimates without data |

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

### A. Public and account screens

| ID / route | Screen and visual structure | Fields / visible content | Primary action | Other actions / states |
|---|---|---|---|---|
| P01 / | Landing | Public header, two-column introduction (peer learning / higher study), simple how-it-works steps, footer | Get started | Sign in; learn how it works; privacy/terms; no invented testimonials/stats |
| P02 /login | Sign in | Centered light auth card; email, password | Sign in | Create account, forgot password; invalid credentials/loading/verification required |
| P03 /register | Create account | Name/display name, email, password, 18+ confirmation, policy acknowledgement | Create account | Sign in; validation; email confirmation; under-18 gate |
| P04 /recover | Recovery | Email request/reset password form variants | Send reset link / Set password | Back to sign in; neutral sent message, invalid/expired link, retry |
| P05 /legal | Privacy & terms | Readable text document with headings; explain profile visibility, data usage, reporting | Return / Back | Separate privacy/terms tabs or routes on one template; no made-up legal assurances |

### B. Shared student workspace

| ID / route | Screen and visual structure | Fields / visible content | Primary action | Other actions / states |
|---|---|---|---|---|
| S01 /app | Overview | Light sidebar, two prominent task cards, recent pending requests, saved-choice preview; only actual counts | Find peers / Explore higher education | Resume setup, open requests/saved choices; new user state |
| S02 /app/setup | Learning profile onboarding | Short stepper: institution/course (optional where applicable), subject intent/level, mode/language/availability, visibility | Continue / Finish | Back, add/remove subject, skip optional inputs; save draft or exit |
| S03 /app/profile | Student's own profile | Display name, institution/course/year, teach/learn subjects, availability and visibility sections | Edit profile / Save changes | Add subject, edit/remove, manage availability; unsaved changes; no marks here |
| S04 /app/peers | Find peers | Search & filters (subject, intent, level, mode, language, availability), result count, card grid/list, explanations | Send request | Profile, clear filters, edit learning preferences; request pending/accepted/declined/no-match |
| S05 /app/peers/:id | Peer profile | Avatar/initials, discoverable name/course, offered/wanted topics and level, overlap, shared availability, plain-language reason | Send request | Back, block/report; Message only if accepted; unavailable/private profile |
| S06 /app/requests | Requests | Received/Sent tabs, request cards with subject, date, preview and state | Accept (received) | Decline, cancel (sent pending), view profile, message after accepted; expired/empty/loading |
| S07 /app/messages | Messages | Desktop two-pane accepted connection list and conversation; mobile list→thread | Send message | Back to inbox, block/report; disabled composer without accepted connection, retry send, unread state derived from data if implemented |
| S08 /app/settings | Settings | Account, visibility and safety, blocked accounts, privacy/data controls | Save preferences | Change password, unblock, export data, delete account confirmation, sign out |

### C. Higher-education workspace

| ID / route | Screen and visual structure | Fields / visible content | Primary action | Other actions / states |
|---|---|---|---|---|
| E01 /app/education | Higher education | Catalogue/Recommended tabs; search, district, study level, subject/course, institution type and fee (if verified), filter count, sort | Get recommendations / View details | Edit preferences, clear filters, save eligible offering; optional compare toggle; separate Eligible and Needs information views |
| E02 /app/education/preferences | Academic qualifications & goals | Step 1 previous qualification/subjects/marks as applicable; step 2 intended course/level, interests, location, budget, institution type; step 3 review | Save & find recommendations | Back, skip optional preferences, clear previous draft, edit; missing required field explanation |
| E03 /app/education/institutions/:id | Institution details | Name, district, type, university affiliation/verified identity, official source link, available verified offerings | View programme | Filter offerings, open official institution website; no fabricated imagery or facts |
| E04 /app/education/programmes/:id | Programme offering detail | Programme + institution, duration/fee if verified, academic year, eligibility verdict and rule text/reasons, preferences fit, official source, missing data, peer entry | Save choice (only eligible) / Complete missing information | Open source, back, find opt-in peers for programme; expired rule warning, unknown fee, ineligible explanation |
| E05 /app/education/saved | Ordered preference list | Saved programme+institution pairs, verified year, verdict, rank order, missing/stale flags | Save order | Move up/down (keyboard-friendly), remove, view details; unsaved, empty, outdated rule state; explicitly not an application submission |
| E06 /app/education/compare | **Optional** comparison | Up to 2–3 programme offerings side by side; compare the same fields and fees on the same basis; show unknown | Compare selected | Add/remove option, save eligible choices; mobile stacked comparison or scroll with row labels; defer if insufficient accurate data |

### D. Admin workspace

| ID / route | Screen and visual structure | Fields / visible content | Primary action | Other actions / states |
|---|---|---|---|---|
| A01 /admin | Admin overview | Verified/draft/expired offering counts, outstanding review queue, open reports; links to records | Review pending records | Open catalogue/reports; empty status, permission denied |
| A02 /admin/catalogue | Catalogue manager | Tabs for institutions, offerings/programmes and source registry; search, year/status/district filters, table of review state | Add record | Edit/view, filter, verify if authorized, expire/supersede via confirmation; no destructive row buttons without confirmation |
| A03 /admin/catalogue/:id | Record editor | Context-specific fields: institution/programme relationship, qualifications/rules, source URL/page, year, expiry, fees only when verified, status; preview card | Save draft / Submit for review | Verify/publish if authorized and quality gates pass, return for correction, cancel/expire; validation, unsupported rule warning |
| A04 /admin/reports | Moderation | Reports list, status filters, restricted details, reason/context, reviewer action log | Review report | Resolve/dismiss or restrict as authorized, record reason, do not expose private reports to other users |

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
