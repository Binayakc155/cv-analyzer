# Phase 17A.3 — Job Compatibility Integration

The Find Jobs page now presents a single compatibility workflow rather than requiring separate candidate pages. It calls the existing matching endpoint, then the existing weighted score endpoint, and displays only values returned by those services. Matched skills come from matching evidence IDs; unmatched requirements are labeled as needing review, not as proof of absent competence.

Skill-gap analysis remains explicitly prototype-only, human-review-required, and qualified=false. Applications remain explicit, resume-owned, and protected by the existing backend authorization and duplicate constraints.

No cloud settings, database schema, employer UI, administrator UI, model files, or scoring weights were changed.
