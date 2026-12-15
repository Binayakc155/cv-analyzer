# Employer UI V3 Design Specification

## Scope

Phase 15D refines the employer presentation layer into a compact, premium recruitment workspace inspired by the restraint and information density of Linear, while keeping CV Analyzer's own brand, copy and evidence-first product language. The change is employer-only. It does not change backend routes, API contracts, database tables, model artifacts, scoring logic, authorization, or candidate and administrator workflows.

## Supported route map

The workspace exposes the existing employer routes only:

| Group | Route | Purpose |
| --- | --- | --- |
| Overview | `/employer` | Persisted recruitment overview and next actions |
| Recruitment | `/employer/jobs` | Employer-owned job management |
| Recruitment | `/employer/applications` | Applications for employer-owned jobs |
| Recruitment | `/employer/ranking` | Experimental, review-required candidate ranking |
| Recruitment | `/employer/review` | Authorized active-application resume review |
| Insights & reports | `/employer/analytics` | Persisted recruitment analytics |
| Insights & reports | `/employer/reports` | Employer report history and downloads |
| Account | `/employer/settings` | Employer profile, password and session controls |

No unsupported CV-screening, candidate-profile, recommendation, skill-gap or roadmap route was added to the employer navigation. Candidate-private recommendations, skill gaps, roadmaps and unrelated reports remain unavailable to employers.

## Workspace structure

- A compact desktop sidebar groups navigation into Overview, Recruitment, Insights & reports, and Account.
- The mobile drawer preserves the same information architecture and closes through the existing focus-safe navigation behavior.
- Active links use a restrained indigo surface and an explicit text/icon state rather than decorative effects.
- Page headings, context notices and primary actions share a consistent content edge.
- Overview metrics are presented as a quiet row of persisted signals, followed by review-required and analytics areas rather than a nested card grid.
- Tables and forms use thin borders, compact density, clear empty states and predictable action placement.

## Visual tokens

The employer scope uses CSS tokens in `frontend/src/app/globals.css`:

- Light surface: warm neutral page background, white content surfaces, low-contrast slate borders and indigo interaction accents.
- Dark surface: near-black page background, charcoal panels, low-contrast borders and the same indigo accent family.
- Text hierarchy: high-contrast primary text, muted explanatory text and semantic warning/review text.
- Depth: restrained borders and low shadows only where a surface needs separation.
- Motion: short opacity/transform transitions, explicit hover/focus/active states and no `transition: all`.

The employer rules are scoped under `.employer-v3-*` so candidate and administrator presentation styles are not changed by this phase.

## Data, authorization and language

The workspace renders existing authorized API data. Employer-owned jobs and active submitted application sharing remain the access boundary for candidate resume review and matching. Ranking and match values remain experimental review signals, not hiring probabilities or automatic rejection decisions. Inconsistency findings are neutral observations requiring human review and are not fraud verdicts. Missing or unavailable values remain unavailable rather than being converted to zero or invented copy.

## Responsive and accessibility targets

The acceptance test covers 1440px desktop, 1280px content behavior, 768px tablet behavior, 390px mobile behavior and the existing 360px responsive contract. The implementation keeps controls labeled, preserves visible keyboard focus, keeps the mobile drawer accessible, avoids horizontal overflow, supports light/dark themes and honors `prefers-reduced-motion`.

## Design guidance applied

The implementation used the project-scoped Taste, Impeccable, Emil design-engineering, animation and animation-performance guidance. The resulting rules prioritize equal edges, one coherent type system, scanable product UI, semantic states, purposeful motion and rendered screenshot review. Optional external engines and hooks were not run.

## Deliberate non-goals

- No new employer API or database feature.
- No automatic candidate rejection or integrity-based ranking penalty.
- No fabricated employer metrics, candidate confidence, salaries, dates or hiring probabilities.
- No new dependency or animation library.
- No production-readiness claim; browser evidence remains local Chromium integration evidence.
