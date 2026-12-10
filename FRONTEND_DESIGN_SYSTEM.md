# Frontend design system

CV Analyzer uses a restrained evidence-led recruitment workspace language: navy and slate surfaces, a focused blue action color, thin borders, modest elevation, readable density, and explicit review states. Phase 13I-C keeps the existing Next.js, Tailwind, shared-component, and theme architecture while adding the V2 token and accessibility refinements described in [`DESIGN_SYSTEM_V2.md`](DESIGN_SYSTEM_V2.md).

## Tokens

`frontend/src/app/globals.css` defines semantic light and dark tokens for background, foreground, card, primary action, muted text, accent, border, input, focus ring, success, warning, danger, subtle surfaces, shadow, and five chart colors. Tailwind maps these to utilities so pages do not need theme-specific hardcoded colors.

Typography uses a platform UI stack for offline/local reliability, with a consistent heading/body hierarchy, readable line lengths, and compact labels. Spacing uses Tailwind's existing scale; shared cards, controls, tables, notices, and navigation use consistent border, radius, focus, and elevation behavior.

## Shared components

The shared layer includes buttons, labels, inputs, selects, cards, badges, tables, dialogs, tabs, tooltips, pagination, toast/status notices, skeletons, empty states, metric cards, responsive navigation, and theme controls. Buttons now support forwarded refs for focus restoration; dialogs and mobile navigation manage Escape, focus, and return focus; form fields use persistent labels where the audit identified missing associations.

AI evidence components preserve escaped text, validated offsets, unavailable values, stale states, review-required notices, prototype-only language, model provenance limitations, and neutral ranking states. Recommendation results use structured fields rather than raw JSON as the primary user interface.

## Motion and accessibility

Transitions use explicit properties and short durations. The global reduced-motion rule disables nonessential animation, pulse, smooth scrolling, and transition duration for users who request reduced motion. Focus-visible indicators remain visible across themes. The product does not claim complete WCAG 2.2 AA compliance; see [`ACCESSIBILITY_REMEDIATION_REPORT.md`](ACCESSIBILITY_REMEDIATION_REPORT.md) for actual verification and remaining tests.

## Result language

Loading, unavailable, stale, prototype-only, and human-review-required states are first-class UI concerns. Scores are not hiring probabilities, inconsistency observations are not fraud findings, skill-gap outputs remain unqualified, roadmap progress is candidate-reported, and visual role navigation is not access control.
