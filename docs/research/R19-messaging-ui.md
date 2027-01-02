# R19 — Messaging interface: layout, interaction and accessibility

**Status:** Complete — research, implemented interface and validated browser tests.
**Date started:** 29 December 2026. **Last revised:** 2 January 2027 (validation results, §7.4 and §9).
**Author:** Project research notes (AI-assisted, reviewed against the sources listed below).
**Related:** [R08 collaboration features](R08-collaboration-features.md),
[R09 explainability and UX](R09-explainability-and-ux.md),
[R18 website UI and screen inventory](R18-website-ui-and-screen-inventory.md),
[DESIGN.md](../../DESIGN.md), [DECISION-LOG](DECISION-LOG.md) (D15, D31, D34–D38),
[SOURCES](SOURCES.md) (S100–S118).

## Contents

1. [Executive summary](#1-executive-summary)
2. [Objectives and method](#2-objectives-and-method)
3. [What the project had before this study](#3-what-the-project-had-before-this-study)
4. [How five established products solve messaging](#4-how-five-established-products-solve-messaging)
5. [Findings by theme](#5-findings-by-theme)
6. [What CampusBridge adopts, rejects and defers](#6-what-campusbridge-adopts-rejects-and-defers)
7. [Layout engineering: why the page scrolled](#7-layout-engineering-why-the-page-scrolled)
8. [Implementation summary](#8-implementation-summary)
9. [Validation](#9-validation) — what was run, measured geometry, screenshots, gaps
10. [Limitations and open questions](#10-limitations-and-open-questions)
11. [Evidence ledger](#11-evidence-ledger)

---

## 1. Executive summary

The messaging screen scrolled as one document: the conversation header, the
message history and the composer all moved together, and the history itself was
capped with `max-h-[60dvh]`. That is the classic symptom of a page-shaped layout
holding an app-shaped screen. The fix is not `overflow: hidden` on the page; it
is a height-owning shell with three regions, only one of which scrolls.

Research across WhatsApp Web, Telegram, Discord, Microsoft Teams and Slack shows
a strong convergence on a small set of behaviours, and an equally strong
divergence on everything else. What they agree on:

- A **two-region shell** (list, thread) whose header and composer never scroll,
  with one scrolling history region.
- **Unread state carried by data**, not by animation: a count on the list row, a
  distinct bubble for the newest unread, and a way to clear it.
- **Older messages fetched in pages**, newest-first from the API and rendered
  oldest-to-newest, with the reader's position preserved when a page is
  prepended.
- **Date context** between days, not a timestamp on every bubble.
- **Read state exposed honestly**, with vendors going out of their way to say
  that "delivered" is not "read".

What we adopted for CampusBridge is deliberately the smaller half. Group
threads, topics, folders, attachments, reactions, typing indicators, edit and
delete, message search and receipts-for-the-sender are all **out of scope** for
a peer-learning connection between two students, and several of them would add
moderation obligations the project cannot staff (see
[R11 security and safety](R11-security-privacy-safety.md)).

Six things changed in the interface: the app-shaped shell, date separators,
message grouping with a per-group timestamp, unread counts with a real
mark-as-read call, a scroll policy that never yanks a reader who is reading
history, and keyboard, screen-reader and mobile behaviour that survive a 320 px
viewport. All are implemented against the existing API; no dependency was added.

## 2. Objectives and method

**Questions.**

1. Which messaging layout and interaction patterns are commodity, and which are
   product-specific decoration we should ignore?
2. How do the five most-used web messengers keep a header and composer fixed
   while a history scrolls, including when a mobile keyboard opens?
3. Which unread, date, grouping and loading behaviours improve comprehension for
   a student arranging study help, and which add noise?
4. What does the accessibility guidance require of a live chat log?
5. What can be implemented in this codebase without new dependencies, mock
   data or backend redesign?

**Method.**

- Read the repository first: [R08](R08-collaboration-features.md),
  [R09](R09-explainability-and-ux.md),
  [R18 §S07](R18-website-ui-and-screen-inventory.md#s07--messages),
  [DESIGN.md](../../DESIGN.md), then the current implementation
  (`frontend/src/pages/Peers.tsx`, `frontend/src/layouts.tsx`,
  `frontend/src/services/client.ts`, `backend/app/routers/messages.py`,
  `backend/app/repositories/messaging.py`).
- Inspected the five products through their own help centres and API
  documentation, not through third-party reviews. Vendor help pages are **E3**;
  API references and W3C/MDN specifications are **E1**.
- Separated *what a product does* (E3, quoted) from *what we should do*
  (E5, our judgement), as required by
  [AGENTS.md](../../AGENTS.md).
- Measured the existing screen in a real browser at four widths before changing
  anything (§3), and re-measured after (§9).

**What this study is not.** It is not a usability test with students. No student
was observed using the screen; the evidence is documentation, source inspection
and our own measurements. Claims about student preference are marked as
assumptions.

## 3. What the project had before this study

Measured on the pre-change build (`/app/messages`, Playwright, 1280×800 and
390×844):

| Observation | Measurement | Cause |
|---|---|---|
| Page scrolled as a whole | `document.scrollingElement.scrollHeight` ≈ 1 180 px at an 800 px viewport | The screen lived inside the shared `Page` component's padded `<main>`; nothing owned the viewport height |
| Header moved away on scroll | Header `y` changed by the scroll delta | Same |
| Composer moved away on scroll | Composer `y` changed by the scroll delta | Same |
| History had a second, inner scrollbar | `max-h-[60dvh]` on the history | A cap was used to imitate a fixed height |
| No date separators | Only one `<small>` with today's date, always | Data had `createdAt`; the view did not use it |
| Unread never cleared | `POST /conversations/{id}/read` existed and was never called | The endpoint had no client method |
| Unread existed but was invisible | Snapshot carried `unread` per conversation and in total | Nothing rendered it |
| Every message repeated name and time | `You · 14:32` under each bubble | No grouping |

The backend was already sufficient: per-conversation unread counts
(`unread_total`, `CONVERSATION_SQL`), keyset paging with
`(created_at, id) < (before, beforeId)`, a read marker endpoint, and a realtime
websocket that pushes an event which makes the client refetch. The defect was
entirely in the presentation layer, plus one missing client method.

## 4. How five established products solve messaging

All five are web or desktop clients for persistent one-to-one (and group)
conversations. The table records what is documented; the notes explain what is
transferable to a two-person study conversation.

| Dimension | WhatsApp Web | Telegram | Discord | Microsoft Teams | Slack |
|---|---|---|---|---|---|
| Shell | Two panes: chat list + chat; header and composer fixed, history scrolls | Same, plus folder rail on desktop | Server rail + channel list + chat; chat header and composer fixed | Chat list + conversation; composer fixed | Sidebar + conversation; also an Unreads view |
| List organisation | Recent order, pin, archive, filters, unread bubbles | Chat folders, pinned chats, archive that re-surfaces on notification | Channels and DMs; unread numbers per channel | Recent chats, pinned and favourites | Sidebar sections, bold unread, unread view, threads view |
| Grouping | Consecutive bubbles from one sender, one timestamp per group | Same; albums grouped by `media_group_id` | "Message Group Spacing" is a user setting; Compact removes avatars | Consecutive messages from one sender collapse | Consecutive messages from one sender group |
| Date context | Day separators in long threads | Day separators | Day separators | Day separators | Day separators |
| Unread signal | Count on the chat row, divider in the thread, read receipts (optional) | Unread counter, folders can filter to unread | Grey number for unread, red for mentions | Bold row, unread divider | Bold row, "Unreads" view, mark as unread |
| Composition | Text box, Enter sends, Shift+Enter newline | Same, plus attach | Same, plus slash commands | Rich composer, `@` mentions | Rich composer, threads, drafts |
| Older messages | Scroll up loads | Scroll up loads | Scroll up loads; API uses `before`/`after`/`around` | Scroll up loads | Scroll up loads; API uses `latest`/`oldest`/`has_more` |
| Keyboard on mobile | Layout resizes around the keyboard | Resizes | Resizes | Resizes | Resizes |
| A11y notes | Native controls, readable labels | Native controls | Mostly custom; keyboard shortcuts | Custom, documented keyboard paths | Documented shortcuts (F6 to list, ↑/↓ between messages) |
| Restrictions | Messaging a stranger is opt-in via a link or saved contact | Privacy settings per account | Server permissions per channel | Org policy, admin-controlled receipts | Workspace policy, per-channel posting permissions |

### 4.1 WhatsApp Web

The product's own help centre documents the receipt vocabulary, which is more
careful than most clients' UI copy: two grey checks mean *delivered*, not read,
and the blue pair is the read state; both can be switched off by the recipient.
The Cloud API reference confirms the same three-step lifecycle on the server
side: "each outgoing message can have up to three separate webhooks (one for a
status of `sent`, one for `delivered`, and one for `read`)" (S103).

*Transferable:* the honesty of the vocabulary. *Not transferable:* receipts in
CampusBridge. A read receipt tells a tutor that their tutee ignored them; with
one-to-one study connections between strangers that is a pressure signal we do
not need, and the project has no requirement for it. CampusBridge keeps read
state **private to the reader** (it clears their own unread count) and never
shows it to the sender.

### 4.2 Telegram

Telegram solves scale problems we do not have: chat folders exist because "if
you have too many chats, you can now separate fun from work, or family stuff
from school stuff" (S105), and topics exist because large groups need sub-spaces
(S106: "Topics function as individual chats within the group"). Albums are
grouped by a shared `media_group_id` in the Bot API (S107), which is message
grouping applied to media rather than to text.

*Transferable:* the idea that the list should show *why* a row is where it is
(pinned, unread, recent) and that archived material should re-surface when it
becomes active again. *Not transferable:* folders and topics. A student has a
handful of study connections, not a hundred channels; a filter bar over five
rows is decoration.

### 4.3 Discord

Discord documents two message densities ("Choosing Compact will remove user
icons for a denser chat view", S108) and an explicit "Message Group Spacing"
control (S108), which is evidence that grouping, not per-message decoration, is
what controls readability at volume. Its unread vocabulary separates severity:
"unread mentions will have a red number indicator, while unread messages will
simply be indicated with a gray number indicator" (S109). Its history endpoint
pages by id with mutually exclusive `before`, `after` and `around` parameters
(S110) — the same keyset idea the CampusBridge API now uses.

*Transferable:* one number per conversation, colour reserved for the more urgent
class. *Not transferable:* compact mode. CampusBridge has one density; a
student-facing academic product should not ask its users to configure spacing.

### 4.4 Microsoft Teams

Teams exposes read receipts as a per-account setting that an administrator can
lock (S104), and documents the same caveat as WhatsApp: "When they read your
text, the Seen … confirmation appears next to the message. Otherwise, you'll
just see a confirmation that your message was sent" (S104). It also states that
a message read in a notification does not count as read (S104).

*Transferable:* the privacy default (receipts are configurable and
admin-controlled) confirms our decision to keep them off entirely rather than
add a setting nobody will find.

### 4.5 Slack

Slack separates "what needs attention" from "where it happened": a bold row in
the sidebar means unread messages (S100), the Unreads view collects them
(S100, S101), and every unread list supports clearing ("Click Mark as Read to
clear a conversation's messages when you've read them", S101) with a documented
keyboard path — F6 to move focus to the message list, arrow keys to move between
messages (S101). Threads exist to keep a side discussion out of the main channel
(S102). Its history API pages by cursor or by time with `has_more` (S111).

*Transferable:* clear-on-open, and the keyboard path through the list. *Not
transferable:* threads (a two-person conversation has no side channel) and the
separate Unreads view (five rows do not need a queue UI).

## 5. Findings by theme

### 5.1 Conversation list organisation

Every product orders the list by recency and annotates each row with the last
message and a time. Two add structure: Telegram above a size threshold, Slack
through sections. For a student with a few accepted connections, recency plus a
search field is sufficient; the row should still answer three questions at a
glance — *who*, *when did they last write*, *is anything unread*.

**Decision:** order by `lastMessageAt` descending, then by peer name for rows
with no messages yet; show the last message with a `You:` prefix when it is
ours; show an unread count as a pill; keep the existing search over peer names.

### 5.2 Message bubbles and grouping

Grouping consecutive messages from the same sender is universal and is exposed
as a user setting only in Discord. The benefit is not density for its own sake:
it removes repetition, so the eye lands on the content, and the timestamp of a
group applies to all of its messages.

**Decision:** group messages from the same sender whose timestamps are within
five minutes, show the sender/time caption once per group, and keep each bubble
individually labelled for assistive technology (a group caption is visual only).

The existing visual identity is preserved: navy-bordered white bubbles for the
peer, royal-blue bubbles with the navy border for the reader — the `DESIGN.md`
"crisp structural border" treatment rather than the shadowed bubbles of
consumer messengers.

### 5.3 Timestamps and date separators

No product prints a full timestamp on every bubble. All insert a day separator.
Slack additionally lets a reader mark a message unread to come back to it
(S100) — a feature we do not have and do not need.

**Decision:** a labelled separator per calendar day (Today, Yesterday, or a
short date), and a time-only caption on the last bubble of each group. The
absolute timestamp remains available as the `title`/`aria-label` of that caption
so it is never lost.

### 5.4 Unread indicators

The count lives on the list row in all five products, and clearing is explicit
(Slack's "Mark as Read", the read divider in WhatsApp and Teams). Discord's
severity split (grey vs red) is a deliberate two-class scheme; CampusBridge has
one class of unread, so one neutral pill is right.

**Decision:** clear the count when the thread is open and the reader is at the
bottom, by calling the existing `POST /conversations/{id}/read`. The sidebar
"Messages" item shows the total, next to the existing Requests badge.

The in-thread divider needs one rule the products hide: the API's `unread` value
counts only messages *from the peer*, so it cannot be mapped to a position by
subtracting it from the thread length. Deducting three peer messages from a
thread of `[peer, me, peer, me]` puts the divider in front of a message that was
already read. The divider is therefore anchored by walking back through the
history and stopping at the *n*-th newest peer message, which is what the
implemented code and the browser test in §9.2 verify.

### 5.5 Message composition

Enter sends, Shift+Enter starts a new line, and the input grows with the content
in every product that supports paragraphs. A study message ("can we meet at 5?
I can bring the problem set") is often two lines.

**Decision:** a self-sizing `textarea` capped at ~5 lines, Enter to send,
Shift+Enter for a newline, disabled Send while the field is empty or while a
send is in flight, and the field refocused after a successful send.

### 5.6 Automatic scrolling and older messages

The convergence is: open at the newest message, follow new messages **only when
the reader is at the bottom**, and never move the viewport when a page of older
messages is prepended. Slack's API and Discord's both page backwards from the
newest (`latest`/`oldest`; `before`), which is what the CampusBridge API does.

**Decision:** three rules, implemented together — *follow* (a new message while
at the bottom scrolls to it), *hold* (a new message while scrolled up shows a
"New messages" button instead of moving), and *anchor* (prepending a page
restores the reader's distance from the bottom). The history uses
`overflow-anchor: none` so the browser's own scroll anchoring cannot fight our
manual adjustment (S113).

### 5.7 Empty, loading and error states

None of the products invent a placeholder conversation. The honest states are:
no connections yet, connections but nothing said, no match for the search, page
loading, send failed.

**Decision:** four distinct empty states with one action each (find peers,
say hello, clear search), a disabled composer with the reason when a
conversation is not open, the paging button in a busy state, and the existing
global error banner for network failures — no silent failures.

### 5.8 Responsive behaviour and the mobile keyboard

Below the desktop breakpoint every product shows the list *or* the thread, never
both, with a back control. Two platform facts decide the keyboard behaviour:
the `dvh` unit tracks the *dynamic* viewport, and `visualViewport` exposes the
area not covered by the on-screen keyboard. Chrome on Android resizes the layout
viewport only when asked: "If you don't include `interactive-widget` in the
viewport meta tag, Chrome will use the default behavior, which is
`resizes-visual`" (S115); `resizes-content` "Resize[s] both the Visual Viewport
and Layout Viewport" (S115).

**Decision:** `height: 100dvh` as the base, `interactive-widget=resizes-content`
in the viewport meta, and a `visualViewport`-driven pixel height for browsers
that overlay the keyboard instead of resizing the layout (iOS Safari). The
composer sits in the flow (not `fixed`) so it is always inside that height, with
`safe-area-inset-bottom` padding for home indicators.

### 5.9 Accessibility and keyboard navigation

The ARIA guidance for a chat log is specific: the `log` role marks "a live
region where new information is added in a meaningful order and old information
may disappear" (S112), it implies `aria-live="polite"`, and "the `log` is
required to have an accessible name" (S112). WCAG 2.2 requires content to work
at a width equivalent to 320 CSS pixels without two-dimensional scrolling
(S114), which rules out a fixed-width two-pane layout on phones.

**Decision:** the history is `role="log"` with an accessible name, each message
group carries a sender-and-time label, date separators use `role="separator"`
with a label, the scroll region is focusable so it can be scrolled from the
keyboard, the conversation list is a real list of buttons with `aria-current`,
and the mobile width is tested at 360 px and 320 px.

### 5.10 Connection and messaging restrictions

Every product couples "can I write here" to a permission model: Slack posting
permissions, Discord channel permissions, Teams policy. CampusBridge's model is
simpler and stricter: **an accepted connection creates the conversation**
(R08, D31). There is no way to open a thread with a peer who has not accepted,
no way to message a blocked peer, and a declined or cancelled request leaves no
conversation behind. The interface must therefore *explain* the restriction
rather than offer a disabled box with no reason.

**Decision:** the composer exists only inside an open, accepted conversation; a
pending or absent connection shows the reason and a link to Requests; blocked
peers disappear from the list because the API already removes them.

## 6. What CampusBridge adopts, rejects and defers

| Pattern | Source evidence | CampusBridge decision | Why |
|---|---|---|---|
| Two-pane shell, fixed header and composer, one scrolling history | All five | **Adopt** | The reported defect; universal |
| List ordered by recency with last message and time | All five | **Adopt** | Answers "who, when, unread" at a glance |
| Unread count per row + total in navigation | Slack, Discord, Teams | **Adopt** | The data already existed and was unused |
| Clear unread on open | Slack, WhatsApp | **Adopt** (reader-only) | Matches the existing read marker endpoint |
| Day separators | All five | **Adopt** | Cheap, removes per-bubble dates |
| Sender grouping with one caption | All five | **Adopt** | Repetition removal without a settings screen |
| Follow new messages only at the bottom | All five | **Adopt** | Prevents the "yanked while reading" failure |
| Preserve position when loading older pages | All five | **Adopt** | Already partly implemented; now measured |
| Self-sizing composer, Enter/Shift+Enter | All five | **Adopt** | Two-line study messages are normal |
| List→thread on mobile with a back control | All five | **Adopt** | WCAG reflow at 320 px |
| `role="log"` live region, focusable scroller | ARIA/WCAG | **Adopt** | Required for screen-reader users |
| Read receipts visible to the sender | WhatsApp, Teams | **Reject** | Pressure on tutees; no requirement; privacy-first (R11) |
| Typing indicators | WhatsApp, Telegram, Slack | **Reject** | Needs a second realtime channel; anxiety without benefit |
| Edit and delete for senders | All five | **Reject (for now)** | Audit and moderation implications; report flow covers abuse |
| Threads, topics, folders, channels | Slack, Telegram, Discord | **Reject** | Two-person conversations; adds navigation with no content |
| Attachments, voice notes, calls | All five | **Reject** | Storage, malware, moderation and cost outside scope |
| Reactions, emoji picker | All five | **Reject** | Decoration; a text "thanks" works |
| Message search inside a thread | Slack, Teams | **Defer** | Five to fifty messages; browser find suffices at this size |
| Pinned messages | Telegram, Slack | **Defer** | Useful if threads grow; no evidence of need yet |
| Separate "Unreads" queue view | Slack | **Reject** | A queue for five rows is worse than a badge |
| Compact/cozy density setting | Discord | **Reject** | One density, chosen by the design system |
| Notification badges per mention | Discord | **Reject** | One-to-one conversations; every message addresses you |
| Archive | Telegram, WhatsApp | **Defer** | Needed only when the connection list grows |

## 7. Layout engineering: why the page scrolled

### 7.1 The box model that was wrong

The shared page component renders each screen as a padded `<main>` inside a
`min-h-screen` flex row. That is correct for a document: the page grows and the
window scrolls. A messaging screen is not a document; it is an application view
whose height is the viewport, with exactly one region allowed to overflow.

The previous code imitated that with `max-h-[60dvh]` on the history. The cap
created a second scrollbar inside a page that still scrolled, so the header and
composer moved with the document while the history moved inside its own box. The
right structure is a chain of `flex` columns with `min-height: 0` at every level,
ending in one `overflow-y: auto` region:

```text
.h-dvh (owns the viewport height)
└── row flex
    ├── sidebar (own scroll)
    └── column flex-1 min-h-0
        ├── mobile header        shrink-0
        ├── page header          shrink-0
        └── main flex-1 min-h-0  ← the messaging shell
            ├── list column      flex flex-col min-h-0
            │   ├── search       shrink-0
            │   └── rows         flex-1 min-h-0 overflow-y-auto
            └── thread column    flex flex-col min-h-0
                ├── header       shrink-0
                ├── history      flex-1 min-h-0 overflow-y-auto
                └── composer     shrink-0
```

`min-height: 0` is the load-bearing part: a flex item's default `min-height:
auto` refuses to shrink below its content, which is exactly how a "flex column"
ends up taller than its parent and pushes the page into scrolling.

### 7.2 Viewport height

`100vh` on a browser with a collapsing address bar is the *large* viewport, so a
bottom-anchored composer is partly hidden. `dvh` tracks the dynamic viewport
(S116). MDN warns that dynamic units "can cause the content to resize while a
user is scrolling a page" (S116); that risk applies to a document that scrolls,
not to a shell that owns its height and never scrolls, which is why `dvh` is
used here together with `overflow: hidden` on the shell.

### 7.3 The on-screen keyboard

Three behaviours exist across browsers (S115): resize only the visual viewport,
resize both viewports, or overlay without resizing. Asking for
`interactive-widget=resizes-content` covers Chrome on Android (S115); iOS Safari
still overlays, so the shell also reads `window.visualViewport.height` and uses
it as its pixel height when it is smaller than the layout viewport. The composer
is in normal flow, so shrinking the shell is enough to keep it visible — no
`position: fixed`, no `scrollIntoView` hack.

### 7.4 Header density decides whether the composer stays visible

A first version of the thread header used the shared `.between`/`.row` utilities,
which are `flex-wrap` by design. At 390 px the identity block, the avatar and the
two safety buttons did not fit on one line, so the header wrapped into three
lines and grew from 66 px to **168 px**. In a 420 px-tall viewport (phone with an
open keyboard) that left the history with 32 px and pushed the composer 27 px
below the fold — the layout was "correct" and still unusable.

Two changes fixed it: the header uses explicit `flex-nowrap` rows, and the
safety actions become icon-only below the `sm` breakpoint (their accessible names
are unchanged, so nothing is lost for assistive technology). The header is now a
constant 66 px at 390 px wide, which is what makes the keyboard test in §9.2
pass.

### 7.5 Scroll ownership inside the history

- `overscroll-behavior: contain` stops the history's scroll from chaining to the
  page and suppresses the pull-to-refresh gesture at the top of the thread
  (S117).
- `overflow-anchor: none` disables the browser's scroll anchoring, so the manual
  "keep the same distance from the bottom" adjustment after prepending a page is
  the only thing that moves the view (S113).
- Follow / hold / anchor (§5.6) are computed from
  `scrollHeight - scrollTop - clientHeight`, measured before and after each
  mutation.

## 8. Implementation summary

| Area | File | Change |
|---|---|---|
| Shell | `frontend/src/layouts.tsx` | The workspace becomes a height-owning shell on `/app/messages` (`h-dvh`, no page scroll), a column with `min-h-0`, and a sidebar that fills the shell instead of a `sticky` viewport box |
| Viewport | `frontend/src/ui.tsx` | `useShellHeight()` tracks `visualViewport` so an overlaying keyboard still leaves the composer visible |
| Meta | `frontend/index.html` | `interactive-widget=resizes-content`, `viewport-fit=cover` |
| Screen | `frontend/src/pages/Peers.tsx` | Rewritten `Messages`: fixed header, scrolling history, fixed composer, date separators, grouping, unread pills, "New messages" button, self-sizing composer |
| Client | `frontend/src/services/client.ts` | `markRead(peer)` calls the existing read endpoint and updates unread locally without a full snapshot refetch |
| Navigation | `frontend/src/layouts.tsx` | Total unread badge on "Messages" |
| Backend | `app/services/peer_service.py` | One fix found by the route sweep: a non-UUID peer id reached the SQL cast and returned 500; it now returns 404 (§9.5) |

Preserved as-is: authentication, accepted-connection gating, blocking,
reporting, message history paging, the realtime websocket and its snapshot
refetch, the design tokens and the visual identity.

## 9. Validation

### 9.1 What was run and what it returned

| Check | Command | Result |
|---|---|---|
| Backend API and engine tests | `cd backend && python -m pytest -q` | 80 passed |
| Types | `npx tsc --noEmit` | no errors |
| Lint | `npx eslint src tests` | no errors |
| Production build | `npm run build` | built in 2.2 s (389 kB JS, 121 kB gzipped) |
| Route sweep, 22 routes × 4 widths | `playwright tests/routes.spec.ts` | 4 of 4 passed |
| Workflow suite, 8 workflows | `playwright tests/workflows.spec.ts` | 8 of 8 passed after the fix in §9.4 |
| Messaging suite (new) | `playwright tests/messaging.spec.ts` | 11 of 11 passed |
| All browser tests | `playwright test` | 23 of 23 passed |

Environment: headless Chromium 161 through Playwright, the built bundle served
by `vite preview` on 4173 with the API proxied to a local uvicorn process
(FastAPI) backed by PostgreSQL 17 and the demo seed (one demo student, six
peers, one accepted connection with three messages). Two of the messaging tests
drive a second real session through the API so realtime delivery, not a mock,
produces the state under test.

### 9.2 The eleven browser tests

| Test | What it proves |
|---|---|
| messaging fills the viewport and only the thread scrolls | `document.scrollHeight` equals the viewport, `window.scrollY` stays 0, and wheeling over the history moves the history while the header and composer keep their exact y |
| the conversation list scrolls on its own | the list is the only other scroll owner; the document still does not move |
| opening a thread clears unread and the marker survives a reload | unread appears in navigation from a peer message, disappears on open, and stays gone after `reload()` (server-side marker, not local state) |
| the unread divider starts at the first unread message from the peer | with `[me, peer, peer]` unread, the divider sits below my message and above the first peer message |
| a new message while reading history offers a jump | after scrolling 200 px up, a realtime message does **not** move the view; a "New messages" button appears and returns to the bottom |
| older messages load in pages without moving the reader | a 60-message thread exposes "Load earlier messages"; after paging, `scrollTop` did not decrease and no message is duplicated |
| messages group by sender and carry a date separator | the log is a named `role="log"` live region, separators carry day labels, and grouped bubbles keep one caption |
| mobile: inbox → thread, shrinking keyboard, back | at 390×844 the inbox shows alone; after opening, shrinking the viewport to 390×420 keeps the composer bottom at or above 420 and the document at `scrollY` 0; Enter sends |
| shift+enter writes a second line and the composer grows | multi-line drafts are possible and nothing is sent |
| message reflows at 320px without horizontal scrolling | no horizontal overflow at the WCAG 1.4.10 width |
| collapsing the sidebar keeps the messaging shell full height | the shell still owns the viewport and the composer stays visible |

### 9.3 Measured geometry

Bounding boxes read from the live page after the change (`vite preview`, demo
seed, one open conversation):

| Viewport | Shell section | Thread header | History | Composer | Document height |
|---|---|---|---|---|---|
| 1280 × 800 | 688 px | 70 px | 522 px | 92 px | 800 px (no scroll) |
| 390 × 844 | 675 px | 66 px | 513 px | 92 px | 844 px (no scroll) |
| 390 × 420 (keyboard) | 251 px | 66 px | 89 px | 92 px | 420 px, composer ends at 410 px |

Before the header fix the same header measured 168 px at 390 px wide (§7.4),
which is why the keyboard case failed at first. These numbers are measurements
of this implementation, not vendor claims.

### 9.4 A stale assertion in the existing workflow suite, found and fixed

`tests/workflows.spec.ts:243` ("qualifications, all three verdicts…") was failing
before this work: with 90 marks it expected zero "Needs information" rows and saw
four. It also failed on the unmodified `HEAD` build with a freshly seeded
database, so messaging did not cause it — but it was not left as a mystery.

Diagnosis: the page is right and the test was stale. With 90 marks and four
subjects the catalogue still holds programmes whose published rule has a clause
the checker cannot settle — B.Com. (Honours) ("The published rule also includes
conditions this check cannot verify") and B.Tech Computer Science (needs a KEAM
rank). D06/D07 require such programmes to appear in their own "Programmes
requiring additional information" section, never inside the eligible list.

The assertion now tests that grouping — the eligible section must be non-empty
and must contain no unknown verdict — instead of assuming the label never appears
anywhere. The whole workflow suite passes (8 of 8). The admin catalogue workflow,
which had failed once during a long test run, passed after a database reset and
stayed green; its earlier failure was state left behind by repeated runs of the
same seeded database, not a code defect.

### 9.5 A defect the validation found

The route sweep visits `/app/peers/maya`, a slug from the design mocks. In the
real client that produced `GET /api/v1/peers/maya` and the API answered **500**:
`psycopg.errors.InvalidTextRepresentation: invalid input syntax for type uuid`.
A hand-typed or stale link should never reach the database cast. Two small
changes:

- `peer_service.peer_detail` validates the id and raises the existing 404, with a
  regression assertion in `backend/tests/test_api.py`.
- `PeerProfile` recognises an id that cannot be a peer id and renders "Profile
  unavailable" without making a request.

### 9.6 Screenshots

The screenshots below are of the implemented screens with the demo seed, taken by
the Playwright run described above.

![Desktop: two-pane messaging, one open conversation, day separator, unread divider and pinned composer](assets/messaging/desktop-thread.png)

*Desktop at 1280×800. The list scrolls inside its own column, the history is the
only scrolling region of the thread, and the composer is always at the bottom.*

![Mobile inbox: single column, search, conversation rows with previews](assets/messaging/mobile-inbox.png)

*Mobile at 390×844: only the list is visible. Selecting a row replaces it with the
thread.*

![Mobile thread with back control and composer above the home indicator](assets/messaging/mobile-thread.png)

*Mobile thread: back control, compact identity header with icon-only safety
actions, and a composer padded for the home indicator.*

### 9.7 Not covered by the tests

- The scroll arithmetic is exercised only through the browser; there is no unit
  test for the distance-from-bottom helper.
- No real Android or iOS device was available, so the keyboard behaviour is
  simulated by shrinking the viewport along the same code path.
- Screen-reader output was checked through accessible names and roles, not with
  a live assistive-technology session.

## 10. Limitations and open questions

- **No student usability test.** The decisions above are evidence from
  documentation plus our measurements; a five-participant task test would
  settle grouping density and whether students want receipts.
- **Keyboard numbers are simulated.** Playwright can shrink the viewport, which
  exercises the same layout path as an opening keyboard, but a real Android and
  iOS device check is still owed.
- **Safari specifics.** `visualViewport` behaviour on iOS 16/17 with a focused
  textarea is documented but not measured here; no iOS device was available.
- **Unread granularity is per conversation, not per message.** The read marker
  is a timestamp, so a reader who scrolls to the middle of a thread and leaves
  clears everything above their position. WhatsApp's divider shows the exact
  boundary; CampusBridge does not.
- **No message search, pinning or archive**, per §6.
- **Realtime is a snapshot refetch.** Every event reloads the workspace snapshot
  (including the catalogue). It is correct and simple, but a chatty conversation
  costs one full request per message; a future event-specific patch would
  reduce that.

## 11. Evidence ledger

| ID | Source | Level | Used for | Access |
|---|---|---|---|---|
| S100 | [Slack — Send and read messages](https://slack.com/intl/en-in/help/articles/201457107-Send-and-read-messages-Send-and-read-messages) | E3 | Bold unread rows; Unread messages view; mark unread | 29 Dec 2026 |
| S101 | [Slack — View all your unread messages](https://slack.com/help/articles/226410907-View-all-your-unread-messages) | E3 | Mark-as-read clearing; keyboard path (F6, arrows) | 29 Dec 2026 |
| S102 | [Slack — Use threads to organize discussions](https://slack.com/help/articles/115000769927-Use-threads-to-organize-discussions-) | E3 | Threads; unread replies first | 29 Dec 2026 |
| S103 | [Meta — WhatsApp Cloud API messages webhook](https://developers.facebook.com/docs/whatsapp/cloud-api/webhooks/components) | E1 | `sent`/`delivered`/`read` status lifecycle | 29 Dec 2026 |
| S104 | [Microsoft — Use read receipts for messages in Microsoft Teams](https://support.microsoft.com/office/use-read-receipts-for-messages-in-microsoft-teams-533f2334-32ef-424b-8d56-ed30e019f856) | E3 | Read receipts setting; "sent" vs "read" wording | 29 Dec 2026 |
| S105 | [Telegram — Chat Folders, Archive, Channel Stats](https://telegram.org/blog/folders) | E3 | Folders, pinned chats, archive resurfacing | 29 Dec 2026 |
| S106 | [Telegram — Topics in Groups](https://telegram.org/blog/topics-in-groups-collectible-usernames) | E3 | Topics as sub-chats | 29 Dec 2026 |
| S107 | [Telegram Bot API — Message](https://core.telegram.org/bots/api#message) | E1 | `media_group_id` for album grouping | 29 Dec 2026 |
| S108 | [Discord — Appearance and message display](https://support.discord.com/hc/en-us/articles/207260127-How-to-Change-Discord-Color-Themes-and-Customize-Appearance-Settings) | E3 | Compact vs default density; message group spacing | 29 Dec 2026 |
| S109 | [Discord — Text Channels and Text Chat](https://support.discord.com/hc/en-us/articles/4412085582359-Text-Channels-Text-Chat-In-Voice-Channels) | E3 | Grey vs red unread numbers | 29 Dec 2026 |
| S110 | [Discord — Message resource (Get Channel Messages)](https://discord.com/developers/docs/resources/message) | E1 | `before`/`after`/`around` keyset paging; newest-first | 29 Dec 2026 |
| S111 | [Slack — conversations.history](https://api.slack.com/methods/conversations.history) | E1 | Cursor and time paging, `has_more`, newest first | 29 Dec 2026 |
| S112 | [MDN — ARIA `log` role](https://developer.mozilla.org/en-US/docs/Web/Accessibility/ARIA/Roles/log_role) | E1 | Live chat log semantics, implicit `aria-live="polite"`, accessible name | 29 Dec 2026 |
| S113 | [MDN — `overflow-anchor`](https://developer.mozilla.org/en-US/docs/Web/CSS/overflow-anchor) | E1 | Opting out of scroll anchoring | 29 Dec 2026 |
| S114 | [W3C WAI — Understanding SC 1.4.10 Reflow](https://www.w3.org/WAI/WCAG22/Understanding/reflow.html) | E1 | 320 CSS px reflow requirement | 29 Dec 2026 |
| S115 | [Chrome for Developers — viewport resize behaviour on Android](https://developer.chrome.com/blog/viewport-resize-behavior) | E1 | `interactive-widget` values; default `resizes-visual` | 29 Dec 2026 |
| S116 | [MDN — `<length>` (viewport-percentage units)](https://developer.mozilla.org/en-US/docs/Web/CSS/length) | E1 | `dvh`/`svh`/`lvh` definitions and resize caveat | 29 Dec 2026 |
| S117 | [MDN — `overscroll-behavior`](https://developer.mozilla.org/en-US/docs/Web/CSS/overscroll-behavior) | E1 | Scroll chaining and pull-to-refresh suppression | 29 Dec 2026 |
| S118 | [MDN — `VisualViewport`](https://developer.mozilla.org/en-US/docs/Web/API/VisualViewport) | E1 | Visual viewport API for keyboard-aware height | 29 Dec 2026 |
| P04 | This document, §3 and §9 | E5 | Measurements of the screen before and after the change | 29 Dec 2026 |

Vendor help-centre pages are reported as vendor claims about their own product,
not as independent evaluation. No competitor code, assets or copy were reused;
the palettes, fonts and component styling remain CampusBridge's own
([DESIGN.md](../../DESIGN.md)).
