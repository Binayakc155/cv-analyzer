# Landing Page V3 Design Specification

## Purpose

Phase 15A replaces the public CV Analyzer landing page with a premium,
dark-first product narrative inspired by the restraint and product focus of
modern developer SaaS interfaces. It is an independent design direction: no
Linear branding, copy, source assets or implementation were copied.

## Visual direction

- Near-black hero and feature surfaces: `#08090B` and `#111216`.
- Indigo is reserved for evidence, focus and primary system signals.
- Thin low-contrast borders establish structure instead of shadows or cards.
- Editorial type scale uses tight tracking, short measure and generous vertical
  rhythm.
- The product interface is the hero visual: screening, requirement evidence,
  provenance and review states are shown as fictional illustrative data.
- Custom SVG diagrams explain context, evidence and human oversight without
  generic decorative icon grids.
- Light theme remains supported for the public page and preserves the existing
  theme toggle.

## Page structure

1. Compact sticky navigation with functional section links, sign-in and
   registration actions.
2. Hero: “Beyond the resume. Discover real potential.” with an illustrative
   screening workspace.
3. Product philosophy: context, evidence and human control.
4. Screening showcase: resume/JD comparison with available, review and
   unavailable evidence states.
5. Integrity showcase: timeline and claim comparison with neutral review
   language; no fraud verdict.
6. Candidate ranking showcase: provisional review order, model signals and no
   automatic rejection.
7. Candidate career path: extraction, opportunity discovery and candidate-
   reported learning needs.
8. Local AI architecture diagram showing the actual prototype families.
9. Candidate and employer journeys with registration links.
10. Responsible-AI commitments, FAQ, final CTA and minimal footer.

## Interaction and motion

- Product preview entrance uses a single opacity/transform transition.
- Buttons use short press, hover and focus feedback; links use restrained
  underline/arrow movement.
- Mobile navigation preserves Escape-to-close and focus restoration.
- `prefers-reduced-motion` reduces animation and transition durations to the
  established near-zero values.
- No scroll hijacking, fake progress, artificial processing delay, parallax or
  motion-dependent content is used.

## Responsive behavior

The page was verified at 1440, 1280, 768, 390 and 360 pixels. The product
preview, showcase boards and technology diagram collapse into readable single
columns at mobile widths; the mobile navigation replaces the desktop links and
all required sections remain reachable by keyboard and anchor navigation.

## Trust and content constraints

All product-preview records are fictional and clearly illustrative. Scores,
ranking signals and integrity observations are not presented as hiring
probabilities, proof of fraud or automatic decisions. Missing information stays
unavailable, review-required states remain visible, and production qualification
or real-world accuracy is not claimed.

## Scope boundary

Phase 15A modifies the public landing page, its directly related navigation and
landing-page styles, plus browser evidence and documentation. Backend APIs,
authentication, database schema, migrations, model artifacts, model registry,
protected portals and dependencies are outside this phase.
