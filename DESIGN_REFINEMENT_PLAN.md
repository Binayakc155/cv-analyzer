# Design Refinement Plan

This plan follows the Phase 13I-B audit. It is intentionally implementation-ready but does not change the application in the audit phase.

## Product direction

**Evidence-led recruitment workspace**

- Calm ink/navy foundation with the existing blue primary accent.
- Neutral surfaces for work, amber only for review-required or caution states, and no color-only meaning.
- Three-layer layout: short task rail, clear context header, evidence canvas.
- Human-readable summaries first; raw model fields and provenance behind progressive disclosure.
- Experimental scores remain clearly labeled, retain null/unavailable values, and never become hiring probabilities.
- Candidate, employer, and administrator views each get a distinct task emphasis without changing authorization.

## Prioritized backlog

| Priority | Audit IDs | Change | Primary screens | Skill guidance | Effort | Risk | Acceptance criteria |
|---|---|---|---|---|---|---|---|
| P0 | H-01 | Correct ranking-state display | Employer ranking | Impeccable audit | S | Low | Evidence-review, not-reranked, and withdrawn rows show `Not ranked`; ranked rows retain actual positions. |
| P0 | H-02 | Whitelist and redact model provenance | Candidate extraction, admin detail views | Impeccable critique | S | Low | No filesystem path, checkpoint, directory, token, or secret value reaches candidate-facing UI. |
| P0 | H-03, H-06 | Complete form labels and action names | Employer jobs, candidate resumes, report tables | Impeccable accessibility | S | Low | Every input/select has a persistent label and every icon-only action has a unique accessible name. |
| P0 | H-04 | Add dialog and mobile-nav focus behavior | Shared dialog and authenticated shell | Impeccable; Emil | M | Medium | Keyboard focus is trapped/returned appropriately, Escape closes dialogs, and menu state exposes `aria-expanded` and `aria-controls`. |
| P1 | H-05, M-04 | Replace raw user-facing JSON with structured disclosure | Candidate recommendations, employer review, extraction | Taste; Impeccable | M | Medium | Primary content is readable prose/tables; raw JSON is optional technical detail and remains escaped. |
| P1 | M-01, M-02 | Align evidence and score presentation with backend contracts | Extraction, matching | Impeccable data clarity | M | Medium | Evidence source/offset states are explicit; scores use documented scale/precision, available weight, and stale/pending states. |
| P1 | M-07, M-09 | Reduce dashboard repetition and clarify model status | Admin monitoring, all protected shells | Taste; Impeccable hierarchy | M | Medium | Summary counts and grouped sections precede detail; review notices remain contextual and visible. |
| P2 | M-03, M-08 | Harden tooltip IDs and motion accessibility | Shared UI, global styles, visualizations | Review Animations; Animation Performance | S-M | Low | IDs are unique, reduced-motion behavior is tested, and transitions use explicit properties. |
| P2 | M-05, L-01 | Improve empty and small-value states | Roadmap, resumes | Impeccable empty states | S | Low | Roadmap empty state links to skill gaps when authorized; files under 1 KB never show `0 KB`. |
| P2 | M-06, L-02 | Refine type scale and long-page scanning | Public page, shared typography | Taste | M | Medium | Type tokens and line lengths are deliberate, responsive screenshots remain clean, and brand identity improves without new runtime risk. |

## Suggested implementation sequence

### P0 — integrity, privacy, and accessibility

Implement ranking-state semantics, provenance whitelisting, persistent form labels, accessible icon actions, and focus management first. These changes have the highest user and compliance value and the smallest visual scope.

### P1 — evidence comprehension

Refactor raw recommendation/extraction displays into structured summaries, then align evidence cards and score explanations with actual backend contracts. Validate that null remains null and that no frontend formula is introduced.

### P2 — polish and performance

Apply reduced-motion rules, unique tooltip IDs, empty-state actions, grouped model monitoring, typography refinement, and navigation simplification after P0/P1 screenshots are stable.

## Guardrails for implementation

- Do not change model artifacts, scoring formulas, API response contracts, authentication, BFF allowlists, database schema, or authorization rules as part of visual refinement.
- Do not replace unavailable values with zero or invent ranks, confidence, prerequisites, mastery, hiring probabilities, fraud findings, or evidence.
- Keep candidate resume content ownership-scoped and employer access application-scoped.
- Keep administrator monitoring operational and sanitized; do not show private resume content.
- Keep raw technical evidence escaped and behind intentional disclosure.
- Preserve the existing isolated Playwright ports, `cv_analyzer_test` database, fictional fixtures, and one-worker configuration.

## Validation after approval

1. Run typecheck, ESLint, production build, backend health checks, and `git diff --check`.
2. Run the full Playwright suite against the isolated test database and capture 390px, 768px, 1024px, and 1440px states.
3. Keyboard-test menus, dialogs, forms, tables, tabs, tooltips, and destructive confirmations.
4. Test reduced motion, dark theme, zoom/reflow, empty/error/loading states, and null/unavailable AI values.
5. Run a formal axe/WCAG review and manually inspect screen-reader names and focus order.
6. Reconfirm candidate/employer/administrator privacy boundaries and the no-automatic-rejection language.
