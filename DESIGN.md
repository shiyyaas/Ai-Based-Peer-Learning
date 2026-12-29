# DESIGN.md — µLearn Foundation

## 1. Brand & Aesthetic Philosophy
- **Identity:** Peer-led, community-driven learning ecosystem backed by Self-Determination Theory (Autonomy, Competence, Relatedness) [1.3.1].
- **Visual Tone:** Energetic, approachable, and modern tech-community aesthetic. Balances crisp white surfaces and structured cards with vibrant blue-to-purple gradients ("Trusty") representing growth and collaboration [1.3.1, 2.2.2].
- **Core Principles:**
  1. **Token-Driven Styling:** Never hardcode hex values in components; always reference semantic CSS variables [2.2.2].
  2. **Clear Hierarchy:** Pair expressive display typography for impact with clean geometric sans-serif for dense dashboard/roadmap readability [1.3.1, 2.2.2].
  3. **Gamified Clarity:** Use distinct badges, progress indicators, and pill tags to highlight Karma points, Interest Groups (IGs), and learning milestones [1.1.5, 1.3.1, 1.3.6].

---

## 2. Color System

Define all colors as root CSS variables (`globals.css` / theme tokens) [2.2.2]:

| Token | Value | Usage |
| :--- | :--- | :--- |
| `--mulearn` | `#0961F5` | Primary brand blue, active states, primary CTAs, links [2.2.2] |
| `--mulearn-trusty-blue` | `#2E85FE` | Gradient start stop, secondary highlights, interactive accents [2.2.2] |
| `--mulearn-duke-purple` | `#AF2EE6` | Gradient end stop, badges, Interest Group accents [2.2.2] |
| `--mulearn-trusty` | `linear-gradient(135deg, #2E85FE 0%, #AF2EE6 100%)` | Hero accents, featured cards, brand logo mark, highlight banners [1.2.9, 2.2.2] |
| `--mulearn-whitish` | `#FEFEFE` | Primary page canvas, light card surfaces, inverse text [2.2.2] |
| `--mulearn-blackish` | `#1A1A1A` | Primary headings, high-contrast body text, dark-mode canvas [2.2.2] |
| `--mulearn-gray-600` | `#666771` | Navigation items, secondary descriptions, muted metadata [2.2.2] |
| `--mulearn-greyish` | `#C4C4C4` | Subtle borders, dividers, disabled states [2.2.2] |

### Color Rules
- **Light Mode Default:** Use `--mulearn-whitish` (`#FEFEFE`) as the main background with subtle gray borders (`--mulearn-greyish`) [2.2.2].
- **Gradient Restraint:** Reserve `--mulearn-trusty` for high-emphasis CTAs, key metrics, and active progress bars so the UI stays clean and readable [2.2.2].

---

## 3. Typography

Load fonts via Google Fonts (`next/font/google` or standard `@import`) [2.2.2]:

| Role | Font Family | CSS Class / Token | Usage & Characteristics |
| :--- | :--- | :--- | :--- |
| **Display & Headings** | `Bricolage Grotesque` | `font-display` | Page titles (`H1`), section headers (`H2–H3`), hero statements. Tight tracking, bold weights (`600–800`) [2.2.2]. |
| **Body & UI** | `Plus Jakarta Sans` | `font-sans` | Paragraphs, navigation links, buttons, form inputs, card descriptions (`400`, `500`, `600`) [2.2.2]. |
| **Special Display** | `Black Ops One` | `font-blackopsone` | Use sparingly for high-impact decorative callouts, manifesto headers, or event stamps [2.2.2]. |

### Type Scale Guidelines
- **Hero Title (`H1`):** `2.5rem` – `3.75rem` (`40px–60px`), `font-display`, Bold (`700`), tight line-height (`1.1`).
- **Section Heading (`H2`):** `1.875rem` – `2.25rem` (`30px–36px`), `font-display`, SemiBold/Bold (`600–700`).
- **Card Title (`H3`):** `1.25rem` (`20px`), `font-display` or `font-sans`, SemiBold (`600`).
- **Body Text:** `1rem` (`16px`), `font-sans`, Regular (`400`), line-height `1.6`, color `--mulearn-blackish` or `--mulearn-gray-600` [2.2.2].

---

## 4. Layout, Spacing & Elevation

- **Container Width:** Max-width `1280px` (`max-w-7xl`), centered with responsive horizontal padding (`1rem` mobile, `2rem` desktop).
- **Grid Structure:**
  - Feature & Offering Grids: 3-column desktop (`grid-cols-1 md:grid-cols-2 lg:grid-cols-3`) for items like Community, Mentors, Interest Groups, Roadmaps, Challenges, and Opportunities [1.3.1].
  - Dashboard / App Views: Left sidebar navigation + fluid main workspace [1.2.10].
- **Border Radius:**
  - Cards & Containers: `12px` – `16px` (`rounded-xl` / `rounded-2xl`) for a friendly, modern feel.
  - Buttons & Inputs: `8px` – `10px` (`rounded-lg`) or full pill (`rounded-full`) for primary hero CTAs and status tags.
- **Elevation:** Prefer crisp `1px` borders (`--mulearn-greyish` at 40–60% opacity) with soft, diffused ambient shadows (`0 4px 20px rgba(9, 97, 245, 0.06)`) on hover rather than heavy drop shadows.

---

## 5. Core Components

Built on `shadcn/ui` primitives extended with µLearn variants [2.2.2]:

- **Primary Button:** Solid `--mulearn` (`#0961F5`) background, `--mulearn-whitish` text, medium font weight, subtle hover darken/lift [2.2.2].
- **Accent / Hero CTA Button:** `--mulearn-trusty` gradient fill, white text, pill or `rounded-lg` shape [2.2.2].
- **Secondary / Ghost Button:** Transparent background, `1px` `--mulearn-greyish` border, `--mulearn-blackish` text, hover tint in soft blue (`rgba(9, 97, 245, 0.08)`).
- **Feature / IG Card:** `--mulearn-whitish` surface, subtle border, icon badge in soft blue or purple tint, `Bricolage Grotesque` title, concise 2-line description, and an inline action link [1.3.1, 2.2.2].
- **Karma & Rank Badges:** Compact pills using `--mulearn-duke-purple` or `--mulearn-trusty-blue` with `10%` opacity background tint and solid brand text [1.3.6, 2.2.2].
- **Navigation Bar:** Sticky top bar on `--mulearn-whitish` (with backdrop blur), µLearn wordmark on left, `--mulearn-gray-600` links (`About`, `Why µLearn?`, `Mentorship`, `Learning`, `Docs`), and primary `Get Started` button on right [1.3.1, 2.2.2].

---

## 6. Do's & Don'ts
- **Do** use CSS variables (`bg-mulearn`, `text-mulearn-gray-600`, `font-display`) consistently across all views [2.2.2].
- **Do** include clear empty states, progress bars, and peer-action CTAs (e.g., *"Join Community"*, *"Explore IGs"*, *"View Roadmaps"*) [1.3.1].
- **Don't** overuse `Black Ops One` for body copy or standard UI headings [2.2.2].
- **Don't** mix unapproved neon colors outside the `#0961F5` / `#2E85FE` / `#AF2EE6` brand spectrum [2.2.2].
