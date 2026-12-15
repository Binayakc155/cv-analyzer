# Final Design System V3

## Direction

The final interface is an evidence-led recruitment workspace: restrained
Linear-inspired product composition, precise navigation, thin borders,
semantic status colors, compact controls and clear human-review language.
The landing page is dark-first; authenticated workspaces support light and
dark themes with role-scoped tokens.

## Shared foundations

- **Typography:** system sans stack, tight display tracking, readable body
  measures and visible weight hierarchy.
- **Surfaces:** near-black and slate dark surfaces; pale slate and white light
  surfaces; borders carry structure instead of decorative gradients.
- **Accent:** indigo/blue for primary actions and active navigation; amber is
  reserved for review-required states; green is paired with explicit labels for
  operational readiness only.
- **Shape:** restrained 6-14px radii; status badges may be compact pills; no
  nested decorative card stacks.
- **Spacing:** shared Tailwind spacing scale with generous page rhythm and
  compact control groups.
- **Focus:** global visible focus rings use the semantic ring token with a
  theme-aware offset.
- **Motion:** explicit short transitions using the existing `--ease-out` and
  motion tokens; hover transforms are gated for fine pointers; reduced motion
  removes positional movement while preserving state visibility.

## Role surfaces

Candidate, employer and administrator workspaces use separate `candidate-v3`,
`employer-v3` and `admin-v3` scopes. This prevents employer recruitment styling
or administrator operational styling from changing candidate evidence meaning.
Each role preserves its own navigation groups, privacy copy and review states.

## AI presentation rules

Scores and rankings are review signals, never hiring probabilities. Integrity
observations are not proof of fraud. Missing evidence remains unavailable;
skill-gap output remains prototype-only and `qualified=false`; model pages show
sanitized metadata without filesystem paths or model loading.

## Acceptance boundary

V3 is visually and functionally accepted for local fictional demonstration.
Formal WCAG, screen-reader, cross-browser/device, performance under load,
penetration, production deployment and independent model evaluation remain
outside the evidence collected here.

