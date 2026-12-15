# Candidate UI V3 — Premium Workspace Design Specification

## Purpose

Phase 15C refines the authenticated candidate workspace into a calm, evidence-led career intelligence product. The visual direction is an independent interpretation of the supplied Linear reference: compact application chrome, strong alignment, restrained surfaces and purposeful interaction states.

The redesign is presentation-only. FastAPI contracts, the same-origin BFF, authentication, authorization, PostgreSQL, model artifacts, scoring, ranking and experimental feature flags remain unchanged.

## Route coverage

The existing candidate routes remain the complete route map:

- `/candidate` — Overview
- `/candidate/resumes` — My resumes
- `/candidate/skills` — My skills
- `/candidate/jobs` — Explore jobs
- `/candidate/matching` — CV matching
- `/candidate/recommendations` — Recommendations
- `/candidate/applications` — Applications
- `/candidate/review` — CV integrity
- `/candidate/gaps` — Skill gaps
- `/candidate/roadmap` — Learning roadmap
- `/candidate/reports` — Reports
- `/candidate/settings` — Settings and supported profile management

No unsupported profile route, command palette, data source or workflow was introduced. Logout remains the existing session action in the application header.

## Workspace shell

Candidate navigation is grouped into four task areas:

| Group | Routes |
| --- | --- |
| Workspace | Overview, My resumes, My skills |
| Opportunities | Explore jobs, CV matching, Recommendations, Applications |
| Career growth | CV integrity, Skill gaps, Learning roadmap, Reports |
| Account | Settings |

The shell now uses a compact 236px desktop rail, a responsive 256px mobile drawer, a thin header, active route treatment, account context and existing keyboard focus restoration. Employer and administrator shells are not visually re-themed by these candidate-only rules.

## Visual language

- Dark theme: near-black canvas, quiet charcoal surfaces, low-contrast borders and restrained indigo selection states.
- Light theme: cool off-white canvas, white work surfaces, slate text and the same restrained indigo accent.
- Typography: one system sans family, tight product-scale headings and compact uppercase navigation labels.
- Elevation: thin borders and low, soft shadows; no gradients, glass panels, decorative glows or repeated bento cards.
- Status: existing review, stale, unavailable, prototype-only and human-review language remains visible and data-driven.

## Page composition

Candidate page headers retain the existing breadcrumb, title, description, review status and evidence-led notice. The new presentation gives those elements a clearer hierarchy and keeps contextual next actions close to the page intent.

Existing data surfaces are preserved:

- Overview metrics and charts use only persisted dashboard values.
- Resume upload keeps PDF/DOCX/TXT validation, duplicate detection, private storage and extraction states.
- Skills, matching, recommendations, applications, integrity review, gaps, roadmaps and reports continue using their typed API payloads.
- Null and unavailable values remain unavailable; no frontend scores, confidence values, proficiency percentages, ranking positions or dates are fabricated.

## Interaction and accessibility

- Existing mobile drawer behavior, Escape handling, focus return, semantic navigation and labels remain in place.
- Candidate controls use short color/border/transform transitions only where feedback is useful.
- `prefers-reduced-motion` disables nonessential transitions and transforms.
- Focus-visible rings remain global and theme-aware.
- Tables retain semantic headers and horizontal overflow containment.
- Resume and AI evidence content continues to render as escaped React text, with human-review notices and privacy boundaries intact.

## Responsive acceptance targets

The shell and route surfaces were checked at 1440px, 1280px, 768px, 390px and 360px. The candidate browser harness also checked no horizontal overflow at those widths, dark/light themes, mobile navigation and reduced motion.

## Non-goals

This phase does not add AI behavior, change score formulas, change candidate authorization, add employer/admin redesigns, add external job listings, add a new dependency, or claim production readiness.
