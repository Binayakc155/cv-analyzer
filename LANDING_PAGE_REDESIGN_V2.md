# Landing page redesign V2

Phase 13I-D replaces the compact public landing page with a premium, evidence-led recruitment SaaS introduction. The redesign is intentionally product-specific: it shows a fictional resume evidence workspace, explains the actual workflow, and keeps prototype limitations visible without inventing accuracy, customer, hiring, or performance claims.

## Direction

The page uses a navy and slate editorial system with blue actions, thin borders, restrained elevation, and a clear evidence trail. The first viewport demonstrates the product mechanism: structured resume evidence, model provenance, unavailable values, and a review-required state. The rest of the page moves from capabilities to workflow, candidate and employer journeys, responsible AI, FAQ, and role-specific registration actions.

## Implemented sections

- Responsive navigation with Features, How it works, Candidates, Employers, Responsible AI, theme switcher, sign-in, and registration actions.
- Hero with “AI-powered resume analysis. Connect talent. Understand potential.”, candidate/employer CTAs, CPU-first prototype disclosure, and fictional product UI.
- Ten core capabilities grouped into resume understanding, evidence-based hiring, operational review, and career development, plus personalized learning-roadmap support.
- Five-step workflow from upload through human review.
- Candidate and employer journey panels with authorized-access language.
- Responsible-AI principles covering controlled access, human review, context, and prototype limits.
- Open FAQ covering supported formats, OCR limitations, privacy, hiring decisions, and review responsibility.
- Final candidate/employer CTA and meaningful footer navigation.

## Craft and accessibility

The implementation reuses Lucide icons, the existing Tailwind tokens, theme provider, and shared focus ring. The public mobile menu has `aria-expanded`, `aria-controls`, Escape handling, focus containment, and focus return. The landing page uses semantic sections, ordered workflow content, labelled visual product evidence, visible focus, explicit transitions, reduced-motion handling, responsive stacking, and no unsafe HTML.

The product preview is explicitly labelled fictional demonstration data. It contains no real resume data, fabricated metrics, customer logos, testimonials, social proof, hiring probabilities, or accuracy claims.

## Verification scope

The six existing Phase 13H browser workflows and one new Phase 13I-D landing workflow passed in Chromium using ports 13000/18000 and isolated `cv_analyzer_test` fixtures. Responsive checks covered 360, 390, 768, 1024, and 1440 pixels. Light, dark, keyboard, CTA, mobile-menu, reduced-motion, and overflow checks passed.

The browser performance API recorded one final local Chromium observation: FCP 156 ms, DOMContentLoaded 37 ms, load 192 ms, and 17,322 transferred bytes. This is not a Lighthouse result, field performance guarantee, or production readiness claim. Cross-browser, real-device, screen-reader, axe/Lighthouse, zoom, high-contrast, load, and deployment checks remain pending.

Evidence: [`reports/landing_page_redesign_v2.json`](reports/landing_page_redesign_v2.json) and [`samples/screenshots/phase13i_d/manifest.json`](samples/screenshots/phase13i_d/manifest.json).
