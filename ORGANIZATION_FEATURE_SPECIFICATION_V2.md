# Organization Portal Feature Specification v2

## Primary navigation

Manage Jobs, Applicants, AI Candidate Screening, Resume Integrity and Organization Profile. Sign-out remains available. Dashboard and Recruitment Reports are not primary navigation items; `/employer` redirects to Manage Jobs and reports remain accessible through their existing route for compatibility.

## Data and safety rules

All dashboard, vacancy, applicant, ranking, integrity and report content is sourced from existing persisted APIs. Candidate access is limited by active application sharing and organization ownership. Missing names, scores, history or integrity results are shown as unavailable. Experimental outputs require human review and never produce automated rejection.

## Scope boundary

The current phase integrates existing capabilities. It does not add interview scheduling, HR management, new storage, new model training, external AI APIs or a new database schema.
