# Design System V2

Phase 13I-C establishes a professional, evidence-led visual foundation without redesigning the landing page or portal information architecture.

## Design direction

**Evidence-led recruitment workspace**: calm navy/slate surfaces, blue actions, restrained semantic warning color, clear task hierarchy, and human-readable AI evidence before technical detail. The system is intentionally quiet so experimental scores and review flags are not visually mistaken for hiring decisions.

## Token decisions

| Token group | V2 decision |
|---|---|
| Surfaces | Light background `210 30% 98%`, white cards, dark navy theme surfaces, and a subtle surface token for provenance and secondary information. |
| Text | High-contrast foreground plus muted explanatory text; muted text remains paired with labels and never carries meaning alone. |
| Actions | Blue primary action and theme-aware primary foreground; hover and focus use semantic tokens rather than page-specific colors. |
| Status | Success, warning/review, danger, info, and neutral tokens remain distinct and are accompanied by text labels. |
| Charts | Five semantic chart tokens are available for Recharts and future dashboard work; charts retain accessible table alternatives. |
| Shape | Cards use a modest radius, badges use a compact status radius, and shadows remain low elevation. |
| Focus | Global `:focus-visible` ring uses the semantic ring token with background offset. |
| Motion | Buttons and gauges use explicit short transitions; reduced motion disables nonessential animation and smooth scrolling. |

## Component rules

- Buttons keep a clear text/action hierarchy and support forwarded refs for dialogs and focus restoration.
- Labels remain visible and are associated with input, select, and textarea IDs. Placeholders supplement labels; they do not replace them.
- Inputs and selects share height, border, hover, focus, disabled, and placeholder treatment.
- Cards provide structure but should not be nested merely for decoration. Use a status notice for review guidance.
- Tables keep semantic headers and responsive overflow; icon-only actions require a specific accessible name.
- Dialogs use a labelled modal, Escape close, initial focus, focus containment, and return focus.
- Navigation exposes menu state with `aria-expanded` and `aria-controls`; Escape closes the mobile rail and returns focus.
- AI visualizations show unavailable values explicitly and retain human-review/prototype limitations.
- Provenance is a public-safe whitelist of model/version/runtime metadata. Filesystem paths, checkpoints, configs, and storage references are withheld at the BFF boundary and again in the visual component.

## Responsive behavior

The existing Tailwind breakpoints remain in place. The Phase 13H workflow was rechecked at 360, 390, 768, 1024, and 1440 pixels for overflow and control labeling. New evidence is captured at 390px mobile, 1280px desktop, and 1440px public desktop. The mobile rail is keyboard-aware and the ranking/form layouts collapse without changing authorization or data meaning.

## AI transparency guardrails

- Ranking states `evidence_review`, `not_reranked`, and `withdrawn` never receive a displayed position.
- Experimental relevance, match, and ranking scores are not hiring probabilities.
- Null and unavailable fields remain unavailable.
- Resume entity text is escaped React text with validated offsets and overlap handling.
- Recommendations are structured around job reference, returned relevance signals, matched/missing evidence, model version, stale state, and review limitations.
- Skill-gap output remains prototype-only and `qualified=false`; roadmap progress remains candidate-reported.

## Scope boundary

This version does not change backend APIs, model artifacts, ranking/scoring algorithms, database schema, authentication, authorization, dependencies, or portal information architecture. The same-origin BFF adds only a narrow browser-response sanitizer for model metadata; the FastAPI contract and stored research outputs remain unchanged.
