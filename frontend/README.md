# CampusBridge frontend

This React and TypeScript website uses Vite, Tailwind CSS, React Router and
Lucide. The [project scope](../CORE.md), [screen inventory](../docs/research/R18-website-ui-and-screen-inventory.md)
and [Zest design system](../DESIGN.md) guide the implementation.

- [Run locally](#run-locally)
- [Demo accounts and storage](#demo-accounts-and-storage)
- [Screen checklist](#screen-checklist)
- [Design handoff](#design-handoff)
- [Validation](#validation)

## Run locally

Use Node.js 22.12 or later and npm. The local checks used Node.js 24.19 and
Google Chrome. Run these commands from the repository root.

```sh
cd frontend
npm ci
npm run dev
```

Open the printed Vite address. Use `npm run check` for TypeScript,
`npm run lint` for ESLint, `npm run build` for the production bundle and
`npm run preview` to serve the build locally. The SPA needs an index fallback
for direct links. The Playwright configuration starts Vite at
`http://127.0.0.1:5173` and uses the installed Chrome browser.

## Demo accounts and storage

Use only fictional data. Authentication is a development simulation. Anyone
with access to the browser can inspect or change the local session.

| Role | Email | Demo password |
| --- | --- | --- |
| Student | student@example.test | DemoPass1 |
| Admin | admin@example.test | DemoPass1 |

Register with a unique `@example.test` address. The recovery screen simulates
opening a reset link in the same tab. Passwords entered during registration
and reset stay in memory. After reloading, recover a newly registered account
to sign in again. The two seeded accounts start each load with the demo password.

The `campusbridge.demo.1` session storage entry holds fictional profiles,
sessions, requests, conversations, saved IDs, catalogue records and reports.
Close the tab or clear this entry and reload to restart. Academic inputs stay
in memory and reset on reload. Alex starts with synthetic qualifications.
Saved choices are checked against the current rules when displayed.

The [service contract](src/services/client.ts) exposes commands and a
subscribable snapshot. [Models](src/model.ts), [fixtures](src/mock/fixtures.ts)
and [recommendation rules](src/services/recommendations.ts) are separate from
the [pages](src/pages). The current implementation uses a local mock adapter.
Future FastAPI and Supabase integration should replace the adapter and enforce
permissions, consent, data retention and publication rules on the server.

Subject overlap, availability, language and format inform peer ordering.
Eligibility checks use qualification, marks, subjects and any required exam.
Preference matches order eligible examples. Missing fields are shown separately.
The demo uses fictional institutions and rules in the geographical setting
of the Stitch screens. It makes no claims about actual admissions or fees.

## Screen checklist

The [router](src/main.tsx) protects student and administrator routes separately.
IDs below are example fixture keys. The checklist uses the Stitch export order.

| Implemented | Screen | Route |
| --- | --- | --- |
| ✓ | Landing | `/` |
| ✓ | Sign in | `/login` |
| ✓ | Create account | `/register` |
| ✓ | Account recovery | `/recover` |
| ✓ | Student dashboard | `/app` |
| ✓ | Learning profile onboarding | `/app/onboarding` |
| ✓ | My profile | `/app/profile` |
| ✓ | Find peers | `/app/peers` |
| ✓ | Peer profile | `/app/peers/maya` |
| ✓ | Connection requests | `/app/requests` |
| ✓ | Messages | `/app/messages` |
| ✓ | Settings | `/app/settings` |
| ✓ | Higher education discovery | `/app/education` |
| ✓ | Academic qualifications and preferences | `/app/education/preferences` |
| ✓ | Institution details | `/app/education/institutions/bridge` |
| ✓ | Programme details | `/app/education/programmes/cs` |
| ✓ | Saved preferences | `/app/education/saved` |
| ✓ | Privacy and terms | `/privacy` |
| ✓ | Admin dashboard | `/admin` |
| ✓ | Admin catalogue management | `/admin/catalogue` |
| ✓ | Admin record editor | `/admin/catalogue/ai` |
| ✓ | Admin reports and moderation | `/admin/reports` |

## Design handoff

Stitch project `11797633365645830280` supplied 22 desktop exports at 1280px.
The list and individual screen calls returned empty screenshot objects for
all 22. Visual review used local renders of the HTML with its theme, fonts
and images. Material Symbols were represented by placeholders in those
reference renders. The app uses Lucide icons.

The seven images in [public](public) come from the owner’s Stitch exports.
They were converted to WebP and resized for the website. The campus photograph
is illustrative. The bundled Bricolage Grotesque and Plus Jakarta Sans fonts
come from Fontsource under the SIL Open Font License.

- The recovery screen retains the EduMatch brand. Its footer links to available
  destinations. Demo notices explain the simulated authentication flow.
- The desktop sidebar collapses and becomes a menu on smaller screens.
  Tables stack with field labels and the mobile inbox opens one thread at a time.
- Live counts, connection states and empty lists depend on the active account.
  Sample fees, statistics and claims of official verification were removed.
  Budget fit stays unknown while fees are unavailable.
- The editor links programmes to institution records. Publication requires
  review. The status describes the simulated catalogue workflow.
- The demo uses text conversations and omits group sessions, external
  admissions services and comparison. Legal copy describes the local simulation.

## Validation

Run `npm test` to check [all routes](tests/routes.spec.ts) at 360, 768, 1280
and 1440 pixels, including image loading, horizontal overflow and console
errors. Desktop captures appear in `test-results/views`. The
[workflow tests](tests/workflows.spec.ts) exercise student and administrator
actions. These are functional website checks. The separate
[experiments](../experiments/README.md) cover recommendation evaluation.
