# UI/UX Design Audit V2

Phase 13I-B is an audit-only review of the CV Analyzer frontend. No application source, backend API, authentication, database, model artifact, dependency, or Playwright configuration was changed.

## Executive summary

The application has a coherent blue/navy recruitment SaaS foundation, strong review-first language, and unusually good handling of unavailable AI evidence, stale results, prototype-only outputs, and role boundaries. The highest-priority follow-up work is data integrity and accessibility rather than visual rebranding:

1. Do not display a numeric ranking position for evidence-review or other unranked rows.
2. Remove model filesystem paths from candidate-facing provenance.
3. Add real labels and accessible names to employer forms and destructive icon actions.
4. Add focus management for the mobile navigation and dialog.
5. Replace raw recommendation JSON with a structured, progressive-disclosure presentation.

These findings are recommendations for a later implementation phase. They were not fixed here because the request explicitly limits this phase to audit and planning.

## Scope and method

- Reviewed `DESIGN_SKILLS_GUIDE.md` and all seven project-scoped skill payloads under `.codex/skills/`.
- Applied the inspected Taste guidance for coherent SaaS composition, typography, responsive review, and real-browser evidence.
- Applied Impeccable guidance for critique, accessibility, hierarchy, responsive states, and edge cases.
- Applied Emil guidance for purposeful motion, explicit transition properties, hover gating, reduced motion, and performance-conscious animation.
- Inspected the existing Next.js routes and shared components, including candidate, employer, administrator, analytics, AI visualizations, dialogs, tooltips, tables, navigation, and authentication forms.
- Ran the unchanged Phase 13H Playwright harness after rebuilding the ignored frontend production bundle. The result was 6 passed, 0 failed, 0 skipped using Chromium 140.0.7339.186, Playwright 1.55.1, ports 13000/18000, and the isolated `cv_analyzer_test` database.
- Captured and visually reviewed representative public, candidate, employer, and administrator pages at desktop and mobile sizes. The captured screenshots use fictional `phase13h-*` data only and are recorded in `samples/screenshots/phase13i_b/manifest.json`.

The first browser command did not start because the ignored `frontend/.next` production build was absent. Rebuilding the existing frontend resolved that harness prerequisite; no application defect was inferred from the initial startup failure.

The project-local skill catalog is static for this Codex session. The seven payloads and frontmatter are present and readable, but dynamic discovery after installation requires a new session or reload. Optional skill launchers, hooks, telemetry, engine downloads, and extra dependencies were not invoked.

## Coverage

| Area | Evidence reviewed | Result |
|---|---|---|
| Public landing/navigation | `landing-desktop.png`, `landing-mobile-dark.png`, public page and theme controls | Strong hierarchy and responsive stacking; mobile density and long-page scanning can improve. |
| Login and registration | Auth form source, route structure, existing Phase 13H browser flow | Labels, password controls, error roles, and secure session behavior are strong; focus/error polish should remain in the refinement backlog. |
| Candidate portal | Resumes, extraction, matching, roadmap, reports screenshots; candidate source and shared visualizations | Strong review language and null handling; provenance disclosure, evidence mapping, raw JSON and mobile density need attention. |
| Employer portal | Jobs and ranking screenshots; job/application/ranking/review source | Good neutral ranking language; job form labels and ranking-state integrity need attention. |
| Administrator portal | Model monitoring screenshot and model transparency source | Privacy-aware metadata and qualification caveats are strong; the long monitoring list needs better grouping. |
| AI result visualizations | Entity highlighter, skill evidence, score breakdown, recommendations, timeline, skill gaps, roadmap, ranking, model transparency | Good reusable coverage and review states; some evidence/provenance contracts are not sufficiently user-readable. |
| Responsive behavior | 390px, 1280px, and 1440px Playwright captures | No obvious clipping in reviewed captures; mobile navigation focus and density remain open issues. |
| Themes | Light desktop and dark mobile public captures, theme source | Tokens are coherent; formal contrast and keyboard audits remain pending. |
| Motion | Global CSS, buttons, skeleton, gauge, navigation and animation skill guidance | No `transition: all` was found, but reduced-motion and explicit-property coverage are incomplete. |

## What is working well

- The public page has a clear product promise, a consistent blue/navy palette, and explicit responsible-AI language.
- Candidate and employer views repeatedly distinguish experimental scores from hiring probabilities and keep review-required states visible.
- `null` and unavailable values are generally preserved instead of being converted to fabricated zeros.
- Entity text is rendered through React text nodes and marks rather than unsanitized HTML.
- Candidate ownership and employer active-application authorization are represented in the UI and remain enforced by the backend/BFF boundary.
- Analytics provide accessible data-table alternatives alongside Recharts visuals.
- Authentication form fields have visible labels, validation feedback, and appropriately announced errors.
- Roadmap progress is described as candidate-reported and does not claim verified mastery.
- Administrator monitoring separates runtime verification, synthetic evidence, and unverified real-world performance.

## Findings

| ID | Severity | Surface and evidence | Current problem | Recommended improvement and user benefit | Effort / break risk | Relevant guidance |
|---|---|---|---|---|---|---|
| H-01 | High | Employer ranking, `RankingResultsTable`, `employer-ranking.png` | An evidence-review row visibly shows position `0` even though its score is unavailable. This conflicts with the product rule that unranked candidates must not receive invented positions. | Render `Not ranked` whenever the row state is `evidence_review`, `not_reranked`, or `withdrawn`, regardless of a raw rank field. This protects decision integrity. | S / Low | Impeccable audit; Taste evidence-first UI |
| H-02 | High | Candidate extraction, `ExtractionView`, `ModelProvenance`, `candidate-extraction.png` | Candidate-facing provenance exposes values such as `models/ner_bert_v1/best_model` and `models/ner_pipeline_v1/pipeline.py`. Filtering keys alone does not protect path values. | Whitelist public provenance fields such as model name, version, runtime, and timing; redact path-like values before rendering. This reduces architecture disclosure and keeps provenance understandable. | S / Low | Impeccable privacy/accessibility critique |
| H-03 | High | Employer job form, `employer-portal.tsx`, `employer-jobs.png` | Job title, location, employment type, status, and description rely on placeholders or an unlabeled select rather than persistent visible labels. | Add explicit labels and programmatic associations, retaining placeholders only as examples. This improves keyboard, screen-reader, and error recovery use. | S / Low | Impeccable accessibility audit |
| H-04 | High | Mobile navigation and dialog, `app-shell.tsx`, `dialog.tsx` | The mobile menu lacks `aria-expanded`/`aria-controls` and focus return; the shared dialog does not visibly implement Escape handling or a focus trap. | Add state semantics, focus capture/return, Escape close, and inert background behavior. This makes keyboard and assistive-technology navigation predictable. | M / Medium | Impeccable; Emil interaction guidance |
| H-05 | High | Candidate recommendations, `candidate-portal.tsx` | Some recommendation output is presented as raw JSON in a `<pre>`, which is difficult to interpret and exposes implementation structure to normal users. | Use the structured recommendation evidence component with a collapsed technical-details view. This improves comprehension without removing traceability. | M / Medium | Taste hierarchy; Impeccable critique |
| H-06 | High | Candidate resume and employer job tables | Destructive icon-only buttons for delete actions do not have an accessible name in the inspected markup. | Add specific `aria-label` and tooltip text such as “Delete resume” and “Delete job”. This makes destructive actions discoverable and safer. | S / Low | Impeccable accessibility audit |
| M-01 | Medium | Candidate extraction evidence, `candidate-extraction.png` | The highlighted entity text is present, but evidence cards repeatedly say `Source unavailable` and `Unavailable • offsets`, creating a mismatch between the visible text and the evidence summary. | Align the extraction response and visualizer contract, or distinguish “source excerpt unavailable” from “offset unavailable” and show verified spans when present. This improves trust in the extraction. | M / Medium | Impeccable evidence critique |
| M-02 | Medium | Candidate matching, `candidate-matching.png`, `ScoreGauge`, `ScoreBreakdown` | A persisted score is shown with excessive precision and the display does not make its backend scale, available weight, pending state, and unavailable components prominent enough. | Format according to the documented backend scale, expose scale/available-weight copy beside the value, and separate pending from completed results. Do not recompute scores in the frontend. | M / Medium | Taste hierarchy; Impeccable data display |
| M-03 | Medium | Shared tooltip, `tooltip.tsx` | Every tooltip instance uses the same `id="tooltip"`, creating duplicate IDs and ambiguous `aria-describedby` relationships. | Generate a unique ID per tooltip instance or use a stable association mechanism. This improves assistive-technology output. | S / Low | Impeccable accessibility audit |
| M-04 | Medium | Candidate extraction and employer review | Structured extraction and review details are dense, technical, and JSON-heavy on small screens. | Present a human-readable summary first, then disclose raw fields/evidence in grouped accordions. This lowers cognitive load while retaining auditability. | M / Medium | Taste hierarchy; Impeccable information architecture |
| M-05 | Medium | Candidate roadmap empty state, `candidate-roadmap.png` | The empty state explains that confirmed needs are required but does not offer a direct path to the skill-gap workflow. | Add an authorized “Review skill gaps” action when the user has an eligible resume. This reduces dead ends. | S / Low | Impeccable empty-state guidance |
| M-06 | Medium | Typography and public landing page | The system relies heavily on default/system typography and uses a very large public heading; the result is clean but not strongly differentiated as a product brand. | Define a deliberate type scale, measure line length, and choose a restrained display/body pairing only after checking bundle and licensing constraints. This improves identity and reading rhythm. | M / Medium | Taste typography guidance |
| M-07 | Medium | Administrator model monitoring, `administrator-models.png` | A long linear list of many components repeats status badges and can make runtime verification look like production quality qualification. | Group models by capability, summarize counts, and keep separate labels for runtime status, synthetic metrics, and real-world validation. This improves scanning and interpretation. | M / Low | Impeccable dashboards; Taste density |
| M-08 | Medium | Shared motion styles, `globals.css`, `skeleton.tsx`, `ai-visualizations.tsx` | Smooth scrolling, skeleton pulse, and gauge `transition-all` have no complete reduced-motion policy; broad transitions make future changes harder to reason about. | Add a global reduced-motion override, use explicit properties such as width, and gate nonessential hover motion. This improves vestibular accessibility and animation performance. | S-M / Low | Emil, Animate, Review Animations, Animation Performance |
| M-09 | Medium | Mobile shell and route navigation | The shell contains many candidate links and a persistent review notice, which can make the mobile information architecture feel long and repetitive. | Group secondary tasks, keep the primary task rail short, and move repeated guidance into contextual notices. This improves orientation without removing warnings. | M / Medium | Taste composition; Impeccable hierarchy |
| L-01 | Low | Mobile file list, `candidate-resumes-mobile.png` | Small fixtures display as `0 KB` because the UI rounds bytes to whole kilobytes. | Show bytes for files below 1 KB or use a minimum display such as `<1 KB`. This avoids suggesting missing data. | S / Low | Impeccable data clarity |
| L-02 | Low | Public landing page and metadata | The page is intentionally content-rich, but long sections and repeated cards can make first-visit scanning slower on tablet widths. | Add stronger section summaries and a compact contents/anchor treatment after priority fixes. This improves first-session orientation. | M / Low | Taste responsive hierarchy |

## Motion and interaction review

The inspected code uses mostly modest CSS transitions and does not contain `transition: all` in the reviewed source. The gauge does use `transition-all`, and the application uses pulse/spin utilities. The recommended interaction direction is calm and operational:

- Use opacity and transform for entrance/exit only where they clarify state.
- Keep common UI transitions below roughly 300 ms.
- Gate hover-only effects for devices that support hover.
- Respect `prefers-reduced-motion` globally, including smooth scrolling and skeleton/gauge animation.
- Do not add animation to ranking, score, or evidence states in a way that implies confidence or movement in a hiring decision.
- Measure before adding `will-change` or complex animation.

## Audit limitations and blockers

- This is a Chromium-only review; Firefox, WebKit, real-device, zoom, high-contrast, and assistive-technology runs were not executed.
- No axe or equivalent automated WCAG scan was run in this audit, so accessibility findings are code- and screenshot-based and require a later formal verification pass.
- The screenshots cover representative states, not every route. Authenticated routes were also checked through the existing 6-test browser workflow and source inspection.
- The dynamic Codex skill catalog cannot be refreshed inside this session. A new session/reload is required to confirm discovery from the runtime catalog.
- Impeccable and Taste launchers were not invoked because they can download engines/assets or activate optional integrations; no additional dependency or permission was approved.
- The existing Phase 13H test harness regenerated tracked Phase 13H screenshot outputs during capture. The new evidence was copied to `samples/screenshots/phase13i_b/`; the environment prevented writing `.git/index.lock` to restore the original tracked binary screenshots automatically. This is an evidence-artifact cleanliness issue only; no application functionality was changed.

## Recommended design direction

Adopt an “evidence-led recruitment workspace” direction: calm navy/blue surfaces, restrained warning amber, strong task hierarchy, compact role-specific navigation, human-readable evidence first, and technical provenance behind deliberate disclosure. AI output should read like a reviewable research instrument, not a decision engine. Keep all current ownership, authorization, review-required, unavailable-value, prototype-only, and no-automatic-rejection safeguards.

The sequenced implementation plan is in [`DESIGN_REFINEMENT_PLAN.md`](DESIGN_REFINEMENT_PLAN.md). The machine-readable evidence is in [`reports/design_audit_v2.json`](reports/design_audit_v2.json).
