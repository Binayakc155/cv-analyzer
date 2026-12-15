# Auth UI V3 Design Specification

## Phase 15B scope

This phase refines only the public authentication surfaces:

- `/login`
- `/register`
- `/register/candidate`
- `/register/employer`

The visual direction extends the Phase 15A product world into an operational flow: dark-first near-black surfaces, quiet indigo accents, thin borders, editorial typography, compact metadata and evidence-first copy. Light theme remains supported through the existing theme provider.

## Experience direction

The authentication flow should feel like entering a focused research workspace, not a generic marketing form. The left side establishes the product promise and its limits; the right side keeps the task, fields and recovery path clear.

The shared `AuthShell` provides:

- CV Analyzer identity and a same-origin home link.
- Existing theme switching.
- Responsive split layout with a single-column tablet/mobile fallback.
- Human-review, evidence and privacy principles.
- Clear account-flow metadata without exposing implementation details.

The role chooser uses an accessible radio group. Candidate and employer capabilities are described as product workflows, not hiring promises. Administrator provisioning remains explicitly unavailable from public registration.

## Form and security contract

The redesign preserves the existing `useAuth` provider, same-origin BFF calls, CSRF handling, HttpOnly session cookies and role redirects. It does not store bearer tokens in browser storage and does not alter request payloads, backend schemas or password rules.

Existing fields remain available:

- Login: `email`, `password`.
- Candidate registration: `email`, optional `display_name`, `password`, `confirmation`.
- Employer registration: `email`, optional `organization_name`, `password`, `confirmation`.

All controls have explicit labels or accessible names, password inputs use password-manager-compatible autocomplete values, and validation/server errors use alert semantics. Password visibility is a local presentation control only.

## Responsive and motion rules

- Verified widths: 1440, 1280, 768, 390 and 360 pixels.
- The split layout collapses below 900px; role choices stack below 680px.
- No horizontal overflow is permitted.
- Motion is limited to explicit color, border, opacity and small transform transitions.
- Hover-only lift is gated by fine-pointer media queries.
- `prefers-reduced-motion` reduces auth transitions to near-zero duration.
- Focus indicators remain visible for links, radios, password toggles and submit controls.

## Out of scope

Backend authentication, JWT/session behavior, CSRF, roles, rate limiting, database schemas, API contracts, dashboards, AI models and dependencies were not changed.

