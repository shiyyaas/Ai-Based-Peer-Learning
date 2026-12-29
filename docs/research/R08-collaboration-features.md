# R08 — What has to happen after a match

**Status:** Complete as a design study; not implemented. **Date:** 29 December 2026.

## Executive summary

A recommendation that ends in a list is not a peer-learning feature. The smallest
complete loop is: **see a match → send a request → accept or decline → exchange
messages → meet → report whether it helped**. Everything else (groups, video,
scheduling, file sharing) is optional and should be excluded from the MVP.

Two inspected implementations already solve most of the state problem, and their
choices are instructive:

- skill_swap models `Request(status: pending/accepted/declined)` with `from_user`,
  `to_user`, `skill_id`, a message, and separate "seen" flags for each side.
  Accepting one request auto-accepts other pending requests between the same pair
  — a sensible rule that prevents duplicate requests from the same two people.
- Knack inverts the flow: the student posts a help request in a course and
  interested tutors reach out. That is a broadcast model and needs no ranking, but
  it also gives the student no control over who responds.

Our flow is a hybrid: ranked suggestions first (so the student is not flooded),
then a request, then a bounded message thread.

## Research objectives

1. Define the smallest complete collaboration flow.
2. Specify states, transitions and failure handling.
3. Decide messaging transport and scheduling approach.
4. Specify safety controls inside the flow.

## Evidence

| Finding | Source | Level | Implication |
|---|---|---|---|
| Request/accept/decline with per-side seen flags and auto-accept of duplicate pending requests works in a student project | skill_swap `models.py`, `routes/requests.py` | E4 | Adopt the state machine; add `expired`, `cancelled` and `blocked` |
| Students ask for help by course and let tutors respond | Knack | E3 | Broadcast is a valid fallback when ranking produces nothing |
| Tutoring happens in small groups with certified tutors | Schoolhouse | E3 | Group sessions need certification and moderation capacity; out of scope |
| Matched students get a DM channel and AI ice-breakers | Unibuddy | E3 | Prefilled first message reduces the cost of initiating |
| Peer-help programmes fail on motivation, not matching | Jiang et al. 2024 | E2 | Expiry, polite declines and bounded asks are features, not niceties |

## Existing software and implementations

| Implementation | Collaboration model | Evidence | What we take or avoid |
|---|---|---|---|
| [skill_swap](https://github.com/sahilppatel1807/skill_swap) | Request with pending/accepted/declined, per-side seen flags, auto-accept duplicates, message table | E4 | Take the state machine; add expiry and blocks |
| [Knack](https://www.joinknack.com/students) | Student posts a request; tutors respond | E3 | Take as a fallback when ranking yields nothing |
| [Unibuddy](https://help.unibuddy.co/en/articles/16354442-meet-your-future-uni-friends-with-social-matching-in-community) | Direct message after a match, with an ice-breaker | E3 | Take the prefilled first message |
| [Schoolhouse.world](https://schoolhouse.world/faq/en/article/what-is-peer-tutoring-on-schoolhouseworld-1chutdl) | Group sessions with certified tutors | E3 | Avoid in the MVP: moderation load |

## The flow

```text
                +-------------------+
                |  recommendation   |
                +---------+---------+
                          | student sends
                          v
   +--------------+   +---------+   +-----------+
   |  cancelled   |<--| pending |-->|  expired  |  (7 days, auto)
   +--------------+   +----+----+   +-----------+
                         /      \
                 accept /        \ decline
                       v          v
                 +----------+  +-----------+
                 | accepted |  | declined  |
                 +----+-----+  +-----------+
                      |  (creates a connection + thread)
                      v
                 +----------+
                 | messages |
                 +----------+
                      |
                      v
                 +------------------+
                 | session reported |
                 +------------------+
```

Rules:

- One open request per (pair, subject). A second request updates the first.
- Accepting one request between two people auto-accepts other pending requests
  between them (skill_swap's rule), so a student never has to accept five requests
  from the same person.
- A decline is shown once, politely, and never repeated in the same week.
- Requests expire after 7 days with a neutral message; expiry is not a rejection.
- A block cancels everything in both directions and hides both profiles.
- Messaging is available **only** inside an accepted connection.
- No phone numbers, email addresses or social handles in profiles; a simple
  contact-detail detector warns before sending.

## Scheduling

Calendar integration is out of scope. Instead:

- Both profiles list availability slots; the match card shows the shared slots
  ("you are both free Wednesday evening").
- The request message can propose one slot from the shared list.
- The accepted connection shows the shared slots again.

This gives most of the scheduling benefit with no OAuth, no timezone database and
no external dependency. A Kerala-only pilot has one timezone, which removes the
hardest part of the problem.

## Messaging transport

| Option | Latency | Complexity | Fits a BCA project | Decision |
|---|---|---|---|---|
| REST polling every 10–15 s while the thread is open | 0–15 s | Low | Yes | **MVP** |
| Server-Sent Events | Near real time | Medium | Yes, but hosting and proxy issues | Later if needed |
| WebSockets | Real time | Higher (connection state, scaling, reconnects) | Risky | Not now |

A study-partner conversation does not need chat-grade latency. Polling keeps the
backend stateless and testable, and it removes a whole class of deployment
problems.

## Safety controls inside the flow

| Control | Why | MVP |
|---|---|---|
| Block user | Immediate harm prevention | Yes |
| Report user with reason | Escalation path | Yes |
| Rate limit requests (e.g. 5/day) | Prevents spam and harassment | Yes |
| Message length and attachment limits | Attachments invite malware and abuse | Yes (text only) |
| Contact-detail warning | Keeps first contact inside the platform | Yes |
| Visibility setting (`discoverable` / `connections_only` / `hidden`) | User control | Yes |
| Audit log of blocks and reports | Accountability | Yes |
| Age gate | DPDP child rules (R11) | Yes |
| Profanity filter | Nice to have, false positives | No |

## Failure cases and acceptance tests

| Failure | Expected behaviour | Test |
|---|---|---|
| Both users request each other simultaneously | Second request becomes the same thread; one accept creates the connection | Two clients, same pair, assert one connection |
| Requester deletes account | Pending requests cancelled; accepted connections show "account removed" | Delete, assert states |
| Recipient never responds | Request expires after 7 days; no notification spam | Freeze clock, assert `expired` |
| User is blocked mid-conversation | Thread read-only, new messages rejected with 403 | Block, then post, assert 403 |
| User tries to message without an accepted connection | 403 with a clear message | Post to a pending request, assert 403 |
| Duplicate request for a different subject | Allowed, but grouped in the UI | Two requests, assert grouping |
| Same user appears in both "can help you" and "you can help" lists | One card, labelled "mutual exchange" | Unit test on the label function |
| Empty result | Show "no match yet" with two actions: add a subject, or widen availability | UI test |

## Data model

```text
connection_request
  id, from_student_id, to_student_id, subject_id
  message, status, created_at, expires_at, responded_at

connection
  id, student_a_id, student_b_id, created_at, ended_at?, ended_reason?

message
  id, connection_id, sender_id, body, created_at, read_at?
```

`connection` is a separate entity rather than a status on the request, because a
connection can outlive the request that created it.

## API surface (proposed)

| Method | Path | Purpose |
|---|---|---|
| POST | `/api/requests` | Create a request for a recommended peer |
| POST | `/api/requests/{id}/accept` | Accept; creates a connection |
| POST | `/api/requests/{id}/decline` | Decline |
| POST | `/api/requests/{id}/cancel` | Withdraw |
| GET | `/api/connections` | List connections |
| GET | `/api/connections/{id}/messages?after=` | Poll messages |
| POST | `/api/connections/{id}/messages` | Send a message |
| POST | `/api/blocks` | Block a user |
| POST | `/api/reports` | Report a user or message |
| POST | `/api/sessions/{connection_id}/feedback` | One-question rating |

## Comparison of scope options

| Scope | Value | Cost | Decision |
|---|---|---|---|
| Request/accept + shared slots + text messages | Completes the loop | Medium | **MVP** |
| Group sessions | Fits classroom use | High (moderation) | Out |
| Video calls | Convenience | High (hosting, privacy) | Out; link to an external call only if users ask |
| File sharing | Useful for notes | Medium–high (abuse, storage) | Out |
| Calendar integration | Reduces scheduling effort | Medium (OAuth) | Out |
| Reputation scores | Quality signal | Medium (gaming, fairness) | Later; start with a single rating |

## Findings

1. The state machine is the hard part, and it is small. Four statuses, one
   connection entity and one message table cover the loop.
2. Auto-accepting duplicate requests between the same pair is a real usability
   win and costs nothing.
3. Expiry is not a rejection. Framing it that way protects the requester.
4. Real-time chat is unnecessary and would add deployment risk for a one-developer
   project.
5. Safety controls belong in the first release, because the first release is when
   strangers first contact each other.

## Limitations

- No usability testing of the flow.
- The rating design (single question, 3-point scale) is untested; it may be too
  coarse to separate "helpful" from "pleasant".
- Message moderation is minimal; a real deployment with minors would need more
  (see R11).

## Recommended decisions

1. Build the request/accept/decline/expire flow with a separate connection entity.
2. Text-only messaging inside accepted connections, REST polling.
3. Shared availability display instead of calendar integration.
4. Block, report, rate limit and contact-detail warning from the first release.
5. One-question feedback after a session, feeding helper quality only.
6. No groups, video, file sharing or reputation scores in the MVP.

## Implementation implications

- Model transitions explicitly and test them; most bugs in this area are illegal
  transitions, not layout.
- Add a background job (or a lazy check on read) for expiry; do not rely on users
  visiting the page.
- Store `expires_at` as an absolute timestamp so expiry is idempotent.
- Log impressions and requests separately; the evaluation in R07 depends on it.

## Evidence ledger

| Source | Level | Accessed | Claim supported | Reuse |
|---|---|---|---|---|
| [skill_swap models](https://github.com/sahilppatel1807/skill_swap/blob/main/models.py) | E4 | 2026-12-29 | Request states, seen flags, connection rule | No licence |
| [skill_swap requests routes](https://github.com/sahilppatel1807/skill_swap/blob/main/routes/requests.py) | E4 | 2026-12-29 | Auto-accept duplicates; permission checks | No licence |
| [Knack students page](https://www.joinknack.com/students) | E3 | 2026-12-29 | Request/broadcast model | Quote, link |
| [Schoolhouse FAQ](https://schoolhouse.world/faq/en/article/what-is-peer-tutoring-on-schoolhouseworld-1chutdl) | E3 | 2026-12-29 | Group sessions, tutor certification | Quote, link |
| [Unibuddy social matching](https://help.unibuddy.co/en/articles/16354442-meet-your-future-uni-friends-with-social-matching-in-community) | E3 | 2026-12-29 | DM after match; ice-breakers | Quote, link |
| [Jiang et al. 2024](https://library.apsce.net/index.php/ICCE/article/view/4888) | E2 | 2026-12-29 | Motivation constraint on peer help | Cite |
