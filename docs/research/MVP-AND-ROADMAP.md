# Research-backed MVP scope and implementation roadmap

**Date:** 29 December 2026. **Status:** Proposal for owner approval.
Everything here is derived from the studies in this folder; the reasoning is in
the [decision log](DECISION-LOG.md).

**Technology follow-up:** [R17](R17-tech-stack-stitch-supabase.md) proposes a Stitch-first React frontend, FastAPI and Supabase PostgreSQL/Auth. If approved, validate mock UI before backend integration and adapt the foundation phase accordingly. The functional scope and recommendation algorithms are unchanged.

## 1. The MVP in one paragraph

A Kerala-focused web application where a student keeps one profile (subjects they
can help with, subjects they need help with, availability), can find peers with an
explanation on every match and send a bounded request, and can see which higher
education programmes they are **eligible** for — with the rule quoted, the source
and academic year shown, unknown answers made explicit, and the result saved as an
ordered preference list. There is no admission prediction, no video, no group
sessions and no AI tutor.

## 2. Scope

### In scope

| # | Feature | Why it is in |
|---|---|---|
| 1 | Registration (18+), login, session management | Needed for anything personal; R11 |
| 2 | Profile: subjects with intent and level, availability, language, mode, visibility | The matching substrate; R03 |
| 3 | Peer discovery: one-way helper mode and mutual exchange mode, top 5 with reasons | The core value; R04 |
| 4 | Request / accept / decline / expire, then text messaging | The loop that makes a match real; R08 |
| 5 | Block, report, rate limits, contact-detail warning | Safety in the first release; R08, R11 |
| 6 | Programme catalogue: institution, programme, offering, eligibility rule, source | The second module; R05 |
| 7 | Eligibility check with eligible / ineligible / unknown and reasons | The differentiated core; R06 |
| 8 | Preference ranking with 3–5 visible reasons and data confidence | Explainable recommendation; R06, R09 |
| 9 | Preference list the student can save and reorder | Matches Kerala CAP workflow; R02 |
| 10 | "Find peers for this programme" entry point | Tests the combination hypothesis; R13 |
| 11 | Admin: add source, add offering, verify, expire; golden set in CI | Keeps the catalogue true; R12 |
| 12 | Account deletion and data export | DPDP-aligned; R11 |

### Explicitly out of scope

Admission-chance prediction, cut-off analysis, group sessions, video calls, file
sharing, AI tutoring, mentor marketplace, payments, gamification/leaderboards,
social feed, mobile apps, national catalogue, advanced ML ranking, parental-consent
flow (because registration is 18+).

## 3. User stories with acceptance criteria

### US-1 Create a usable profile

As a student I can add a subject I can help with and a subject I need help with, so
that I can be matched.

- [ ] Subject is chosen from a canonical list with a free-text fallback that stores the raw text.
- [ ] Each subject has intent (`can_teach` / `want_to_learn` / `study_together`) and level.
- [ ] At least one availability slot is required to appear in exchange mode; helper mode works without it.
- [ ] Visibility can be `discoverable`, `connections_only` or `hidden`.
- [ ] Marks are never collected on this screen.

### US-2 Find a peer

As a student I can see up to five peers with a reason for each, so that I can decide
whom to ask.

- [ ] The list is empty rather than wrong when nothing matches, with two suggested actions.
- [ ] Each card shows subject, level, shared slots, mode label, and at least one reason.
- [ ] One-way matches are labelled as such.
- [ ] Blocked users never appear.
- [ ] Response time under 300 ms at 5,000 students on the server.

### US-3 Request and connect

As a student I can send a short request and accept or decline one, so that we can
start talking.

- [ ] Requests expire after 7 days without a rejection message.
- [ ] Accepting one request between two people resolves other pending requests between them.
- [ ] Messaging is impossible before acceptance.
- [ ] Declining twice in a week from the same sender is prevented.

### US-4 Check eligibility

As a student I can enter my stream, subjects and marks and see which programmes I
am eligible for, so that I do not waste effort on ones I cannot enter.

- [ ] Every verdict shows the rule text and its source with academic year.
- [ ] Missing information produces "needs information" with the exact field names.
- [ ] No programme card shows a chance of admission.
- [ ] A golden-set test in CI covers every supported rule type.
- [ ] Expired rules are never served.

### US-5 Build a preference list

As a student I can save eligible programmes in my order, so that I can discuss and
revisit the list.

- [ ] Reordering is persisted.
- [ ] Each item keeps the rule version it was judged under.
- [ ] Deleting an account removes the list.

### US-6 Explore peers for a programme

As a student looking at a programme I can see peers connected to it, so that I can
ask someone who is already there.

- [ ] The entry point exists on the programme page (needed for H2 in R13).
- [ ] Only students who chose to be discoverable appear.
- [ ] Requests originating here are logged with their source.

## 4. Roadmap

| Phase | Weeks | Deliverables | Exit criteria |
|---|---|---|---|
| 0. Foundations | 1–2 | Repository layout, DB, migrations, auth, sessions, CI running both golden sets | Login works; tests green in CI |
| 1. Profile and matching | 3–4 | Profile, subjects, availability, peer scorer, peer list UI | Scoring matches the experiment within tolerance; cards explainable |
| 2. Connection loop | 5–6 | Requests, states, messaging, block/report, expiry job | All state transitions tested; abuse controls present |
| 3. Catalogue | 7–9 | Source registry, programme/offering/rule schema, admin screens, 30 records | 30 records verified; golden set extended |
| 4. Eligibility and ranking | 10–11 | Engine, results page, explanations, preference list | 96-cell golden set green; zero ineligible in output |
| 5. Catalogue completion | 12–13 | 100–150 records, second-person review, expiry | Coverage report; no unreviewed record published |
| 6. Hardening and pilot prep | 14–15 | Accessibility, Malayalam strings, backups, privacy notice, usability test | 5-user task test completed; issues triaged |

The catalogue work is deliberately interleaved, because it is the most likely item
to overrun and should not sit at the end.

## 5. Definition of done for the MVP

- All user stories pass their acceptance criteria.
- Both golden sets (peer scorer cases and eligibility rules) run in CI.
- No secrets in the repository; a pre-commit check passes.
- Privacy notice, age gate, data export and deletion are implemented.
- A 5-user usability test has been run and the top three issues fixed or documented.
- The report clearly separates: simulated results (R04), golden-set results (R06),
  and any pilot results.

## 6. Metrics for the pilot

| Metric | Definition | Collection |
|---|---|---|
| Activation | Profile reaches minimum fields | Server event |
| Time to first request | Median minutes from activation | Server event |
| Request acceptance | Accepted / sent | Server event |
| Mutual acceptance@5 | Both sides accept within 7 days | Server event |
| Coverage | Share of active students appearing in someone's top-5 | Nightly job |
| New-user visibility | Share of new profiles appearing in someone's top-5 | Nightly job |
| Programme task success | Completes eligibility check and saves a list | Usability test |
| Trust rating | Post-task 1–5 self-report | Usability test |
| Catalogue freshness | Share of served rules inside `valid_until` | Admin report |

## 7. Remaining uncertainties

| # | Uncertainty | Impact if wrong | How to resolve | Cost |
|---|---|---|---|---|
| U1 | Students will disclose what they need help with | No demand | 5 interviews + fake-door page | Low |
| U2 | Enough helpers exist in one cohort | Empty lists, churn | Pilot supply count; onboarding nudge | Medium |
| U3 | One shared profile saves real effort | Combination claim fails | Measure time-to-first-request and repeated entry | Low |
| U4 | A small verified catalogue is preferred to a large unverified one | Positioning fails | Task test with both styles | Medium |
| U5 | Explanations increase request acceptance | Engineering cost unjustified | A/B in the pilot | Medium |
| U6 | Subject taxonomy can be kept small | Matching noise | Log unmatched raw subject text; review weekly | Low |
| U7 | 18+ gate leaves enough users | Too small a cohort | Count age-band refusals during recruitment | Low |
| U8 | Rules can be transcribed accurately at scale | Wrong eligibility | Second-person review; error rate from sample | Medium |

## 8. What would make us stop or change direction

- Fewer than 20% of activated students send a request in the first two weeks.
- Fewer than 30% of requests are accepted.
- Fewer than 40% of active students appear in anyone's recommendation list.
- Usability testing shows students cannot interpret eligibility verdicts.
- The combination hypothesis (H1/H2) fails in the pilot.

In each case, the honest response is to narrow the product (for example, drop peer
matching and keep the programme module, or the reverse), not to add features.

## 9. Immediate next steps

1. Owner approves the scope and the 18+ decision, or requests the parental-consent
   alternative.
2. Add `AGENTS.md` build/test commands and a root README once code exists.
3. Start Phase 0 and 1; keep the experiments importable as the test suite.
4. Recruit one department for the pilot before building the social features, so the
   liquidity question is answered early.
