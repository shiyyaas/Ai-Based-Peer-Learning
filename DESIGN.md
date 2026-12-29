---
name: "Zest — CampusBridge Design System"
description: "Modern, approachable light-mode academic design system for peer learning and higher-education discovery, featuring crisp structural borders, vivid royal-blue actions, and Bricolage Grotesque + Plus Jakarta Sans typography."
---

## Overview

Zest is an approachable, structured academic design system built for **CampusBridge** (and **EduMatch** recovery flows). It pairs airy cool-tinted surfaces (`#F2F7FF` and `#FDFEFF`) with high-contrast navy ink (`#162137`), vivid royal-blue primary actions (`#2966FF`), and warm coral (`#FF8C67`) and teal (`#00AAB6`) secondary accents. Generous rounded corners, crisp hairlines, and expressive Bricolage Grotesque headings make complex academic planning and peer tutoring feel welcoming and clear.

## Colors

The palette uses a single-commit royal blue primary (`#2966FF`) for key actions, active navigation, and links, supported by soft blue surface containers (`#E6EEFF`, `#DDE9FF`) and deep navy inverse footers (`#142958`). Semantic colors (`success`, `warning`, `danger`) are reserved strictly for status and inline validation feedback.

```yaml
colors:
  primary: "#2966FF"
  on-primary: "#FFFFFF"
  primary-soft: "#DDE9FF"
  on-primary-soft: "#162137"
  secondary: "#FF8C67"
  on-secondary: "#162137"
  tertiary: "#00AAB6"
  on-tertiary: "#162137"
  background: "#F2F7FF"
  on-background: "#162137"
  surface: "#FDFEFF"
  on-surface: "#162137"
  surface-container: "#E6EEFF"
  on-surface-container: "#162137"
  ink: "#162137"
  ink-secondary: "#565F70"
  outline: "#D5DDEC"
  inverse: "#142958"
  on-inverse: "#FFFFFF"
  success: "#217B44"
  on-success: "#FFFFFF"
  warning: "#AB6C00"
  on-warning: "#0D0D0D"
  danger: "#BE423F"
  on-danger: "#FFFFFF"
```

## Typography

Headings and display moments use **Bricolage Grotesque** for warm academic character, while all UI controls, forms, and body copy use **Plus Jakarta Sans** for crisp legibility at every size.

```yaml
typography:
  display-lg:
    fontFamily: "Bricolage Grotesque"
    fontSize: 48px
    fontWeight: 700
    lineHeight: 54px
    letterSpacing: -0.75px
  display-lg-mobile:
    fontFamily: "Bricolage Grotesque"
    fontSize: 32px
    fontWeight: 700
    lineHeight: 38px
    letterSpacing: -0.5px
  headline-lg:
    fontFamily: "Bricolage Grotesque"
    fontSize: 36px
    fontWeight: 700
    lineHeight: 42px
    letterSpacing: -0.5px
  headline-lg-mobile:
    fontFamily: "Bricolage Grotesque"
    fontSize: 28px
    fontWeight: 700
    lineHeight: 34px
    letterSpacing: -0.25px
  headline-md:
    fontFamily: "Bricolage Grotesque"
    fontSize: 26px
    fontWeight: 700
    lineHeight: 32px
    letterSpacing: -0.25px
  headline-sm:
    fontFamily: "Bricolage Grotesque"
    fontSize: 20px
    fontWeight: 700
    lineHeight: 26px
    letterSpacing: -0.15px
  title-lg:
    fontFamily: "Plus Jakarta Sans"
    fontSize: 18px
    fontWeight: 600
    lineHeight: 24px
    letterSpacing: 0px
  title-md:
    fontFamily: "Plus Jakarta Sans"
    fontSize: 16px
    fontWeight: 600
    lineHeight: 22px
    letterSpacing: 0px
  body-lg:
    fontFamily: "Plus Jakarta Sans"
    fontSize: 17px
    fontWeight: 400
    lineHeight: 26px
    letterSpacing: 0px
  body-md:
    fontFamily: "Plus Jakarta Sans"
    fontSize: 15px
    fontWeight: 400
    lineHeight: 22px
    letterSpacing: 0px
  body-sm:
    fontFamily: "Plus Jakarta Sans"
    fontSize: 13px
    fontWeight: 400
    lineHeight: 19px
    letterSpacing: 0px
  label-lg:
    fontFamily: "Plus Jakarta Sans"
    fontSize: 15px
    fontWeight: 600
    lineHeight: 20px
    letterSpacing: 0px
  label-md:
    fontFamily: "Plus Jakarta Sans"
    fontSize: 13px
    fontWeight: 600
    lineHeight: 18px
    letterSpacing: 0.1px
  label-sm:
    fontFamily: "Plus Jakarta Sans"
    fontSize: 12px
    fontWeight: 600
    lineHeight: 16px
    letterSpacing: 0.2px
```

## Layout & Spacing

Pages target desktop browsers at `1440px` with a centered `1280px` max-width content container on public pages and a fluid workspace with a collapsible `260px` sidebar on the authenticated student dashboard. Multi-column grids stack cleanly on tablet and mobile (`grid-cols-1 md:grid-cols-2 lg:grid-cols-3`) with zero horizontal overflow.

```yaml
spacing:
  gutter-xs: 4px
  gutter-sm: 8px
  gutter-md: 16px
  gutter-lg: 24px
  gutter-xl: 32px
  section: 48px
  page-margin: 24px
```

## Elevation & Depth

Hierarchy relies on tonal surface stepping (`background` `#F2F7FF` → `surface` `#FDFEFF` → `surface-container` `#E6EEFF`) combined with crisp structural borders (`border-outline` `#D5DDEC` for standard cards and `border-ink` `#162137` for signature pill navigation bars and focused auth cards). Shadows are kept ultra-subtle or omitted in favor of clean borders and generous whitespace.

## Shapes

Cards use `16px` (`rounded-lg`) or `24px` (`rounded-xl`) corners, form inputs use `10px` (`rounded`) or `12px` (`rounded-md`), and primary pill buttons and public navigation bars use `rounded-full`.

```yaml
rounded:
  sm: 6px
  DEFAULT: 10px
  md: 12px
  lg: 16px
  xl: 24px
  full: 9999px
```

## Motion & Micro-interaction

Interactions are crisp and immediate. Color and opacity transitions settle in `120ms`, while panels and drawers enter smoothly in `220ms` without layout-shifting animations.

```yaml
motion:
  state-change:
    duration: 120ms
    delay: 0ms
    timingFunction: ease-out
  surface-enter:
    duration: 220ms
    delay: 0ms
    timingFunction: cubic-bezier(0.2, 0, 0, 1)
  surface-exit:
    duration: 150ms
    delay: 0ms
    timingFunction: cubic-bezier(0.3, 0, 1, 1)
```

## Voice & Content Strategy

Copy is direct, encouraging, and transparent. Headings use sentence case, buttons name the concrete outcome ("Get started", "Send Reset Link", "Create account", "Find learning peers"), and all views avoid fabricated testimonials, star ratings, match percentages, admission probabilities, or gamified streaks.

## Components

The frontend implements these patterns in [shared React components](frontend/src/ui.tsx)
and [Tailwind theme tokens](frontend/src/theme.css). The HTML sheet references
below describe the source design system. The project uses the Stitch screen
exports for component details.

Component implementations live as individual HTML sticker sheet files in
`components/`. Each file contains the canonical, styled HTML components with
`<!-- COMPONENT: name -->` comment markers. Read each file before use.

- **Button** → `@components/button.html` — `button-primary`, `button-icon`, `button-with-icon`
- **Card** → `@components/card.html` — `card-elevated`, `card-action`, `card-interactive`, `card-interactive-2`
- **Input Field** → `@components/input-field.html` — `input-field-text`, `input-field-icon`
- **Typography** → `@components/typography.html` — `typography-display`, `typography-body`, `typography-label`
