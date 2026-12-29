# R09 — Explainability and usability

**Status:** Complete as a design study. **Date:** 29 December 2026.

**Interface follow-up:** [R18](R18-website-ui-and-screen-inventory.md) builds on this study with competitor screen/action evidence and a complete proposed responsive website page inventory. Follow [DESIGN.md](../../DESIGN.md) for visual tokens.

## Executive summary

Explanations are not decoration. Two studies matter here:

- Complementing an educational recommender with an open learner model had a
  positive effect on engagement and perceived effectiveness in a randomised
  controlled trial — but in some cases it *decreased* engagement, understandability
  and sense of fairness. Transparency is not automatically good; the form matters.
- The peer-helper system from Kyoto University visualises the knowledge and
  proficiency behind a recommendation specifically to reduce bias in the learner's
  choice.

For our product the practical conclusion is: show a short, factual reason per
card, in the student's own terms, with the source of the rule and an explicit
"what we did not check". Do not show a confidence percentage, a score out of 100,
or a generated paragraph that hides which fact drove the ranking.

## Research objectives

1. Decide what an explanation must contain for each module.
2. Design the states that are usually forgotten: unknown, no result, stale data.
3. Set accessibility and language requirements.
4. Define a small usability test that fits the project.

## Evidence

| Finding | Source | Level | Implication |
|---|---|---|---|
| Open learner models can improve engagement and perceived effectiveness, but sometimes reduce engagement, understandability and perceived fairness | Abdi et al., LAK 2020 | E2 | Test the explanation, do not assume it helps |
| Learners value knowing *why* material was suggested and what it relates to | Barria-Pineda, UMAP 2020 | E2 | Reasons must reference the student's own stated goal |
| Recommenders should support learner agency: present options and let the learner decide | Deschênes 2020 | E2 | Recommendations are suggestions with reasons, not verdicts |
| Visualising helper knowledge helps learners choose | Jiang et al. 2024 | E2 | Show the helper's subject and level, not a mystery score |
| Products explain matches in one line and in the conversation itself | Unibuddy | E3 | Repeat the reason where the student acts on it |

## Existing software and implementations

| Implementation | Explanation approach | Evidence | What we take or avoid |
|---|---|---|---|
| [Unibuddy](https://help.unibuddy.co/en/articles/16354442-meet-your-future-uni-friends-with-social-matching-in-community) | A banner restating why the pair was matched, repeated inside the conversation | E3 | Take: short, repeated, factual |
| [StudyBuddyMatchingWithAI](https://github.com/ASHRITHAPENKE/StudyBuddyMatchingWithAI) | `reasoning` object plus matched/conflicting attributes | E4 | Take: matched versus conflicting framing |
| [Jiang et al. 2024](https://library.apsce.net/index.php/ICCE/article/view/4888) | Visualises the helper's knowledge model | E2 | Take: show the subject and level behind the match |
| Career Prayanam and Shiksha | Long informational pages with tables | E3 | Avoid: information without a decision |

## What each card must contain

### Peer match card

| Element | Example | Why |
|---|---|---|
| What they can help with | "Teaches Data Structures · intermediate" | The core fact |
| What you can offer back | "You teach Taxation · intermediate" | Makes reciprocity visible |
| Shared time | "Both free Wednesday evening" | Turns a profile into a plan |
| One-sentence reason | "Mutual exchange: they can help with Data Structures, you can help with Taxation" | Explains the ranking |
| Mode label | "Mutual exchange" / "Can help you" / "You can help them" | Prevents misreading a one-way match |
| Action | "Send request" with pre-filled editable text | Reduces initiation cost |
| Caveat | Not shown per card; shown once per list | Avoids noise |

### Programme card

| Element | Example | Why |
|---|---|---|
| Eligibility verdict | "Eligible — your subjects match" / "Needs more information" / not shown if ineligible | The gate |
| Rule quote | "Plus Two with Computer Science/Mathematics/... as one of the optional subjects" | Auditability |
| Source and year | "MGU UG CAP prospectus 2026 · verified 12 Dec 2026" | Freshness |
| Preference reasons | 3–5 short lines from the score components | Explainable ranking |
| Unknown fields | "Fee not published in the source we checked" | Honest gaps |
| Not-a-guarantee note | "Eligibility checked against stated rules. Cut-offs not evaluated." | Prevents over-trust |
| Action | "Add to preference list" | Matches the real workflow |

## States designers forget

| State | Bad behaviour | Required behaviour |
|---|---|---|
| No eligible programme | Empty page or an ineligible list | "No programme matches all the rules you entered" + the nearest near-misses with the exact failing rule |
| Missing marks | Guess or hide | "Add your Plus Two percentage to check 3 more programmes" |
| No peer match | "No results" | "No match yet" + widen availability + the subject you could offer |
| Only one-way matches | Present as mutual | Label "can help you" and explain what would make it mutual |
| Stale rule | Show old rule silently | Hide and show "rule expired for 2026; check the official source" |
| Blocked user | Appears then disappears | Never appears; not counted in coverage |
| New user with no offers | Empty reciprocal list | One-way helper list plus a prompt to add a subject they could teach |
| Low-data helper | Ranked first by accident | Show "new helper — no ratings yet" instead of a fake score |

## Language and tone

- Second person, short sentences, no jargon: "Both free Wednesday evening", not
  "Availability vector intersection ≥ 1".
- Avoid shame: "You have not added a subject you can teach yet" rather than "Your
  profile is incomplete".
- Malayalam and English labels for the core actions; the pilot audience mixes both.
  Content strings live in one translation file even if only English ships first.
- No emoji-only states, no colour-only meaning.

## Numerical honesty

| Anti-pattern | Why it is wrong here | Replacement |
|---|---|---|
| "92% match" | Invents precision; R04's numbers are synthetic | Reason lines; no percentage |
| "78% chance of admission" | Not modelled; see R06 | "Not predicted" |
| Progress bars for profile completeness | Pressures disclosure of sensitive fields | Optional fields clearly optional |
| Star ratings on new helpers | Punishes newcomers | "No ratings yet" |
| Sorting by a hidden score | Unexplainable | Show the reason each card is where it is |

## Accessibility and platform targets

- Target WCAG 2.1 Level AA: contrast, keyboard navigation, form labels, focus
  states, no time-limited actions.
- Mobile-first: the pilot users are on phones. One column, tap targets ≥ 44 px.
- Low bandwidth: server-rendered pages or small payloads; no client-side model.
- Works without JavaScript for the read-only programme pages if the stack allows
  it; at minimum, the eligibility result must be visible without interaction.

## Proposed usability test

Five students, one session each, 25 minutes, think-aloud:

1. "Add two subjects you could help with and one you need help with." (onboarding)
2. "Find a peer who can help you with X and send a request." (peer loop)
3. "Find a programme you are eligible for and add it to your list." (programme loop)
4. "This programme says it needs more information. What would you do?" (unknown state)
5. "Why do you think this programme is above that one?" (explainability)

Record: completion, time, errors, and one trust rating per task. Do not record
academic marks or anything identifying.

## Comparison of explanation styles

| Style | Example | Risk | Decision |
|---|---|---|---|
| Score only | "0.82" | Meaningless to students | No |
| Component list | "Subjects 0.45, distance 0.2..." | Machine language | No |
| Natural sentence per component | "In your district; fee within budget" | Can become long | **Yes, max 5 lines** |
| Narrative generated by an LLM | "We think you'll love this because..." | Can hallucinate facts | No |
| Comparative | "Higher than X because it is closer and cheaper" | Useful but needs a reference | Later |

## Findings

1. The explanation should be a rendering of the score components, not a separate
   generation step; otherwise the two can disagree.
2. The unknown state is the most valuable screen in the product, because it turns a
   dead end into one specific question.
3. Products in this space already explain matches in one line; that is the bar.
4. Transparency has costs (Abdi et al.), so the explanation must be tested, not
   merely shipped.

## Limitations

- No usability testing has been performed.
- The Malayalam wording has not been reviewed by a native-speaking teacher.
- The trust rating is a single self-report item, not a validated instrument.

## Recommended decisions

1. Show at most five reason lines per card, each traceable to a component.
2. No numeric match percentage, no admission probability.
3. Design the unknown and no-result states before the happy path.
4. Put the source, academic year and verification date on every programme card.
5. Localise core actions to Malayalam and English.
6. Run the five-task usability test before adding any new feature.

## Implementation implications

- Keep all user-facing strings in a translation dictionary from the first commit.
- Return `reasons`, `missing_information`, `source` and `verdict` in the API
  payload, so the UI cannot invent its own explanations.
- Add a component test asserting that every recommendation has at least three
  reasons and a non-empty source.

## Evidence ledger

| Source | Level | Accessed | Claim supported | Reuse |
|---|---|---|---|---|
| [Abdi et al. 2020, LAK](https://dl.acm.org/doi/10.1145/3375462.3375520) | E2 | 2026-12-29 | OLM can improve or reduce engagement and perceived fairness | Cite |
| [Barria-Pineda 2020, UMAP](https://doi.org/10.1145/3340631.3398676) | E2 | 2026-12-29 | Transparency research does not transfer directly from e-commerce | Cite |
| [Deschênes 2020](https://link.springer.com/article/10.1186/s41239-020-00219-w) | E2 | 2026-12-29 | Learner agency; present options | Open access |
| [Jiang et al. 2024](https://library.apsce.net/index.php/ICCE/article/view/4888) | E2 | 2026-12-29 | Visualising helper knowledge reduces bias | Cite |
| [Unibuddy help](https://help.unibuddy.co/en/articles/16354442-meet-your-future-uni-friends-with-social-matching-in-community) | E3 | 2026-12-29 | One-line reason and in-conversation reminder | Quote, link |
| [WCAG 2.1](https://www.w3.org/TR/WCAG21/) | E1 (standard) | 2026-12-29 | Accessibility target | Reference |
