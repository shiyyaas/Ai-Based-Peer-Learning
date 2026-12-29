# Stitch Rapid — Batch 01: Public website, account and overview

**Status:** Prompt prepared; owner will generate and review the designs manually.

## Research and workflow

Google's [Decisions API announcement](https://blog.google/innovation-and-ai/technology/developers-tools/gemini-decisions-api/) describes Rapid as an early iteration experiment that makes playable flows quickly, rather than validating production responsive code. [Google's Stitch prompting guidance](https://support.google.com/nonprofits/answer/18866058) recommends specifying the screen or flow, components, device, and visual style. Use the **Website/Web** target if available. Request exactly five desktop master layouts with responsive behavior specified. The five-screen cap is the owner's workflow constraint; actual generated frames and breakpoint behavior must be visually verified before implementation.

This follows [DESIGN.md](../../DESIGN.md) and R18's [screen inventory](../research/R18-website-ui-and-screen-inventory.md#screen-index). No final product name has been approved; “Peer Learning” is a working label only. Stitch is not integrated with the application.

## Copy-ready prompt

```text
Design exactly FIVE connected screens of a responsive WEB application called “Peer Learning” (working name). It is a university-student platform with two core features: finding compatible peers to teach or learn subjects, and discovering suitable higher-education programmes based on qualifications, interests, location and budget. Generate website designs, not native mobile app screens.

VISUAL SYSTEM
Use one original, consistent design system across all five pages. Modern, minimal, approachable academic aesthetic. White/off-white surfaces #FEFEFE; primary blue #0961F5; blue-to-purple accent gradient #2E85FE to #AF2EE6; main text #1A1A1A; muted text #666771; borders #C4C4C4. Use Bricolage Grotesque for headings and Plus Jakarta Sans for body/UI. Flat surfaces, fine borders, restrained shadows, 12–16px card radius, 8–10px controls. Reserve the gradient for one important accent. Use accessible contrast, consistent spacing and restrained icons.

RESPONSIVE WEBSITE
Create exactly one master desktop design per page at approximately 1440px width, with a 1280px max content width. Plan each layout to adapt to tablet and phone: fluid widths, cards stacking into one column, full-width form inputs, compact navigation and a collapsible dashboard sidebar. Do not generate separate mobile or tablet screens in this batch. Make the layouts usable from 360px to 1440px; do not assume fixed-width elements or horizontal scrolling. No bottom navigation bar or mobile app chrome.

SCREEN 1 — PUBLIC LANDING PAGE
A clean public navbar with a simple text wordmark, Home, How it works, Sign in and Get started. A strong headline explaining learning with the right peers and choosing the right next course. One primary Get started button and a secondary How it works action. A balanced hero with an original academic illustration or realistic student visual; two feature cards for Peer Learning and Higher Education; a short three-step explanation and a compact footer with Privacy and Terms. No fabricated user counts, ratings or testimonials.

SCREEN 2 — SIGN IN
Consistent public identity, centered responsive authentication card with email, password, password-visibility toggle, Sign in button, Forgot password? link and Create account link. Keep the page calm and focused, with clear field labels and a small inline error-state area. Do not include unapproved social-login providers.

SCREEN 3 — CREATE ACCOUNT
Reuse the authentication layout. Fields: display name, email, password and confirm password; password requirements; 18+ confirmation and acknowledgement of Privacy and Terms. Primary Create account button and Sign in link. Use accessible validation and clearly label any required fields. Keep personal/academic profile questions out of registration.

SCREEN 4 — ACCOUNT RECOVERY
Reuse the authentication card. Concise explanation, email field, Send reset link button and Back to sign in link. Include a discreet inline success/error message area in the layout. Design the default recovery screen only, not extra variants.

SCREEN 5 — STUDENT DASHBOARD / OVERVIEW
A responsive authenticated workspace with a left sidebar: Overview (active), Find peers, Requests, Messages, Higher education, Saved choices; Profile and Settings at the bottom. Header with a friendly student greeting and account menu. Main area features two equally important cards: “Find learning peers” and “Explore higher education”, with concise descriptions and clear action buttons. Add a learning-profile setup/resume card, recent requests preview and saved-programme preview. Use empty states with actionable links where no data exists. No fake match scores, admission probabilities, unsupported graphs, gamification, or irrelevant dashboard statistics.

OUTPUT
Exactly five frames, titled Landing, Sign in, Create account, Account recovery, Student dashboard. Preserve the same component style, spacing, typography and identity across them. Connect the obvious prototype navigation actions within this batch where possible. Do not generate other screens, invent features, create a backend, or change the visual system.
```

## Validation after generation

- Exactly five intended screens, no orphan or duplicate frames.
- Consistent project design system without unrelated features or branding.
- Verify the flow from landing to sign-in/registration and from recovery back to sign-in; the overview requires authentication in the actual app.
- Review desktop and narrow-screen intent; if Rapid has only desktop output, create or refine responsive variants separately in the full designer or validate in frontend implementation.
- Keep these designs as references only before building the actual React website.
