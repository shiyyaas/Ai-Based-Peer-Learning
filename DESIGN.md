# DESIGN.md — Peer Learning & Higher Education Recommendation Platform

This document defines the website's visual system. It is a reference for designing screens in Stitch and implementing the actual React frontend; Stitch is a design tool only, not an application dependency. The product name and logo may be decided separately.

## 1. Visual philosophy

- **Identity:** An approachable, modern academic platform for students to find learning peers and explore higher education opportunities.
- **Visual tone:** Energetic and professional, balancing crisp white surfaces and structured cards with restrained blue-to-purple gradients.
- **Token-driven styling:** Use semantic CSS variables consistently; do not hardcode colors inside individual UI components.
- **Clear hierarchy:** Expressive headings paired with a clean geometric sans-serif for dense discovery, profile and catalogue views.
- **Functional clarity:** Use badges and pill tags to identify subjects, learning intent, connection state, eligibility and data freshness. Avoid decorative gamification or invented metrics.

---

## 2. Color system

Define the existing palette as root CSS variables in the frontend theme (`globals.css` or equivalent). Values are unchanged from the supplied visual reference; only token names and application-specific uses are adapted.

| Token | Value | Usage |
| :--- | :--- | :--- |
| `--color-primary` | `#0961F5` | Primary blue, active states, primary actions and links |
| `--color-accent-blue` | `#2E85FE` | Gradient start, secondary highlights |
| `--color-accent-purple` | `#AF2EE6` | Gradient end, subject and intent accents |
| `--gradient-accent` | `linear-gradient(135deg, #2E85FE 0%, #AF2EE6 100%)` | Select high-emphasis banners, featured elements |
| `--color-surface` | `#FEFEFE` | Primary page canvas, card surfaces, inverse text |
| `--color-text` | `#1A1A1A` | Main headings and high-contrast text |
| `--color-muted` | `#666771` | Secondary descriptions, metadata and navigation |
| `--color-border` | `#C4C4C4` | Borders, dividers and disabled states |

### Color rules

- **Light mode default:** White canvas, subtle gray borders, strong text contrast.
- **Gradient restraint:** Reserve the blue-purple gradient for high-emphasis features; most buttons and cards use flat colors.
- Avoid relying on color alone. Provide text and icons for eligible, needs information, pending, accepted, expired and error states.
- Keep the supplied palette; any additional semantic status or dark-mode tokens must be approved and contrast-tested.

---

## 3. Typography

Use standard web font loading compatible with React/Vite. Prefer self-hosted, properly licensed fonts where practical; provide sensible fallbacks.

| Role | Font family | Token/class | Usage |
| :--- | :--- | :--- | :--- |
| Display and headings | Bricolage Grotesque | `font-display` | Page titles, section headings, key introductions; weights 600–800 |
| Body and interface | Plus Jakarta Sans | `font-sans` | Paragraphs, navigation, buttons, forms, card data; weights 400–600 |
| Special display | Black Ops One | `font-blackopsone` | Rare decorative display use only; never essential UI copy |

### Type scale

- Hero H1: 2.5–3.75rem (40–60px), weight 700, line height 1.1; scale down on small screens.
- Section H2: 1.875–2.25rem (30–36px), weight 600–700.
- Card H3: 1.25rem (20px), weight 600.
- Body: 1rem (16px), weight 400, line height 1.6.
- Use comfortably readable smaller text only for secondary labels and metadata.

---

## 4. Layout, spacing and elevation

- **Container:** Max-width 1280px, centered, with 1rem mobile and 2rem desktop horizontal padding.
- **Grid:** One column on phones, two on medium screens, three on wide screens where card content remains readable.
- **Authenticated dashboard:** Left sidebar with a fluid main workspace on desktop; responsive compact navigation on small screens.
- **Public website:** Sticky top navigation and a clean content hierarchy. Use a separate authenticated app shell.
- **Card radius:** 12–16px. **Buttons and inputs:** 8–10px, with full-pill variants for selected hero actions or status tags.
- **Elevation:** Crisp 1px borders with subtle ambient blue shadow (`0 4px 20px rgba(9, 97, 245, 0.06)`) on relevant hover surfaces, not heavy drop shadows.
- Keep spacing, alignment and component proportions consistent. Do not fill sparse screens with irrelevant sections.

---

## 5. Core UI components

Build reusable components using accessible shadcn/ui-style primitives and project semantic tokens. Do not depend on an external product's component implementation or branding.

| Component | Visual and interaction guidance |
| :--- | :--- |
| Primary button | Solid primary blue, white text, medium weight, subtle hover; clear focus, loading and disabled states |
| Accent/hero action | Blue-purple gradient, white text, rounded or pill shape; reserve for key actions |
| Secondary button | Transparent or white surface, gray 1px border, dark text, subtle blue hover tint (`rgba(9, 97, 245, 0.08)`) |
| Content card | White surface, subtle border, title, concise supporting details and a relevant action |
| Subject/intent chip | Compact pill with a restrained blue or purple tint and readable text |
| Status badge | Concise state label, optional icon and semantic styling; no color-only meaning |
| Navigation | Sticky light surface, subtle backdrop blur where readable, project identity, clear links and active states |
| Forms | Persistent labels, visible validation, helpful optional-field labels, consistent input spacing |
| Feedback | Skeleton/loading, empty, no-result, success, error and retry states; avoid vague placeholder copy |

Specific pages, page anatomy and functions are proposed in [R18 — website UI research and screen inventory](docs/research/R18-website-ui-and-screen-inventory.md). Keep this design system stable; do not add unrelated functionality.

---

## 6. Design rules

- Do use consistent semantic tokens, typography, responsive grids and reusable components.
- Do prioritize functional actions, accessible labels, keyboard focus, useful states and clear explanations.
- Do keep the visual style clean and restrained; build original layouts for this project's workflows.
- Do distinguish an eligible programme from a preference recommendation; show source and year where relevant.
- Don't show fake match percentages, admission chances, invented fees, fake student ratings or misleading dashboard metrics.
- Don't introduce gamification, social feeds, leaderboards or unsupported features.
- Don't overuse decorative fonts, gradients or neon colors.
- Don't copy another platform's logo, branding, marketing copy, exact layout or unrelated feature names.

## 7. Handoff and quality checks

Use Stitch to generate the visual designs manually, then use approved screens as design references. Keep the same theme and component language across screens. Placeholder data is acceptable for designs but must not be presented as verified data. Review at desktop and mobile widths; check text contrast, tap targets, keyboard focus, overflow and loading/error/empty states before implementation.
