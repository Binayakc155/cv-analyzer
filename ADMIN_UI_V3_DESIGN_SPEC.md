# Administrator UI V3 Design Specification

## Scope

Phase 15E refines the administrator workspace into a compact operations console inspired by the restraint and information density of Linear, while preserving CV Analyzer's own visual language and operational safeguards. The change is administrator-only. It does not add backend functionality, modify API contracts, change database schemas, load models, or alter candidate and employer portal behavior.

## Supported route map

The workspace uses the existing routes only:

| Group | Route | Purpose |
| --- | --- | --- |
| Workspace | `/admin` | Persisted operational overview |
| Workspace | `/admin/users` | Search, filter, paginate, disable and reactivate accounts |
| Infrastructure | `/admin/health` | Current service, database, migration and model runtime checks |
| Infrastructure | `/admin/models` | Sanitized model registry and runtime metadata |
| Governance | `/admin/audit` | Bounded operational audit events |
| Governance | `/admin/reports` | Administrator operational report generation and downloads |
| Account | `/admin/settings` | Supported password and session controls |

No role editing, impersonation, account deletion, public administrator registration, model training, model deletion or platform-wide configuration route was added.

## Shell and navigation

- The sidebar groups routes into Workspace, Infrastructure, Governance and Account.
- Active links use a restrained indigo surface with explicit text and icon states.
- The mobile drawer preserves the existing focus trap, Escape handling and focus restoration.
- Breadcrumbs and contextual actions use the current administrator API boundaries.
- Administrator presentation classes are scoped under `.admin-v3-*`, preventing candidate and employer design rules from leaking into this workspace.

## Overview information architecture

The overview now presents actual persisted aggregates in a clear hierarchy:

- Total users, candidate accounts, employer accounts, administrator accounts, active accounts and disabled accounts.
- Platform footprint for resumes, jobs and applications.
- Current database and model-registry readiness signals.
- Bounded audit event count and latest event timestamp.
- Explicit operational boundaries and private-content exclusion.
- Existing charts with accessible table alternatives.

Values remain sourced from `getAdminDashboard`; no statistics, telemetry or historical activity are invented.

## Model transparency and governance

The existing sanitized `/api/v1/admin/models` payload remains the only source for model monitoring. The interface distinguishes runtime loading/inference verification, evaluation evidence, quality qualification, independent evaluation status and production qualification. It withholds local checkpoint paths and sensitive configuration. Experimental alternatives remain informational and server-authoritative feature flags remain unchanged.

## Visual system

- Dark-first near-black workspace with a light neutral counterpart.
- Thin borders, low shadows and flat information hierarchy.
- Compact type scale with uppercase operational labels and restrained indigo accents.
- Semantic status colors for ready, warning, unavailable and review-required states.
- No gradients, glass effects, decorative dashboard art or unnecessary animation.
- CSS transitions use the existing motion tokens and transform/opacity-friendly properties.

## Responsive and accessibility targets

The acceptance test covers 1440px, 1280px, 768px, 390px and 360px widths. Tables remain scroll-safe, controls retain labels, focus indicators remain visible, the drawer restores focus, semantic headings are preserved, themes remain usable and `prefers-reduced-motion` disables nonessential motion.

## Security boundaries

- Administrators can see operational aggregates and sanitized model metadata only.
- Passwords, hashes, refresh tokens, resume text, private candidate recommendations, skill gaps, roadmaps and private report content remain unavailable.
- Self-disable and last-active-administrator safeguards remain backend-enforced.
- Ranking, matching and inconsistency outputs are not surfaced as hiring probabilities, fraud verdicts or automatic rejection decisions.

## Design guidance applied

The implementation used the project-scoped Taste, Impeccable, Emil design-engineering, animation and animation-performance guidance. Optional hooks and external engines were not run, and no new dependency was installed.
