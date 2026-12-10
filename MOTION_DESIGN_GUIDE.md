# Motion Design Guide

Phase 13I-G introduces a small, shared motion layer for the existing CV Analyzer interface. The goal is to make feedback feel immediate and coherent without animating every surface or delaying access to evidence.

## Principles

- Prefer opacity and transform; avoid layout-shifting animation.
- Keep controls fast: buttons and tabs use approximately 150 ms; drawers and dialogs use approximately 200–240 ms; toasts use 400 ms for arrival.
- Use motion only for state change or orientation. Data, scores, warnings, stale states and review notices are never delayed or fabricated.
- Preserve keyboard focus, Escape handling, ownership boundaries and the existing responsive layouts.
- Gate hover affordances with fine-pointer media queries.
- Respect `prefers-reduced-motion: reduce` globally and in component-specific motion rules.

## Shared tokens

The tokens live in `frontend/src/app/globals.css`:

| Token | Value | Use |
| --- | --- | --- |
| `--ease-out` | `cubic-bezier(0.23, 1, 0.32, 1)` | Buttons, tabs, progress and entry feedback |
| `--ease-in-out` | `cubic-bezier(0.77, 0, 0.175, 1)` | Reserved for balanced state changes |
| `--ease-drawer` | `cubic-bezier(0.32, 0.72, 0, 1)` | Mobile navigation drawer |
| `--motion-fast` | `150ms` | Buttons and upload affordances |
| `--motion-standard` | `200ms` | Dialogs, navigation overlay and progress |
| `--motion-toast` | `400ms` | Toast arrival |

## Refined surfaces

- Shared buttons now animate only transform, color, border and shadow, with a subtle press scale.
- Mobile navigation uses a transform-only drawer transition and an opacity transition for its overlay. Existing focus return and Escape behavior remain unchanged.
- Dialog panels and backdrops have restrained entry feedback. Dialogs still mount and unmount immediately so close actions remain deterministic and focus-safe.
- Tabs, toasts, registration role cards and resume upload drag states use explicit properties rather than broad transitions.
- Analytics chart animation is limited to a 200 ms Recharts entry transition and is disabled when reduced motion is requested.
- Score and progress bars use the shared width transition token. No values, scores or processing states are simulated.

## Reduced motion

The global reduced-motion rules remove animation and transition effects and disable smooth scrolling. The analytics components also read the media query so Recharts does not animate its SVG data series. The Phase 13I-G browser checks verify landing entry animation, button motion, upload-dropzone motion, and the mobile drawer both normally and with reduced motion enabled.

## Verification and limitations

The final isolated Chromium run passed 12/12 tests on port 13000 with the backend on port 18000 and the `cv_analyzer_test` database. Four fictional-data screenshots are recorded in `samples/screenshots/phase13i_g/manifest.json`. No animation library or dependency was added, and no artificial delay or fake progress state was introduced.

Formal axe/Lighthouse, screen-reader, Firefox/WebKit, real-device, high-contrast, zoom, load, and production deployment verification remain outside this phase. The existing six scikit-learn serialization warnings and previously documented npm audit findings are unchanged.
