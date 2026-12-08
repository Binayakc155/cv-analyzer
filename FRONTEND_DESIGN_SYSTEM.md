# Frontend design system — Phase 13A

CV Analyzer uses a restrained enterprise SaaS visual language: neutral surfaces, indigo/blue actions, readable density, thin borders, modest shadows, and minimal motion. Light and dark themes are implemented through CSS variables and `next-themes`.

## Tokens

`src/app/globals.css` defines semantic tokens for background, foreground, card, primary, muted, accent, border, focus ring, success, warning, danger, and shadow. Tailwind maps these tokens to utilities so components do not hardcode theme-specific colors.

## Components

The foundation includes buttons, inputs, select fields, cards, badges, tables, dialogs, tabs, tooltips, pagination, toast/status notices, skeletons, empty states, metric cards, responsive navigation, and theme controls. All interactive controls have visible focus states; dialogs and navigation expose labels for assistive technology.

## Result language

Loading, unavailable, stale, prototype-only, and human-review-required states are first-class UI concerns. Scores are not labelled hiring probabilities, inconsistency observations are not fraud findings, and visual role navigation is not access control.
