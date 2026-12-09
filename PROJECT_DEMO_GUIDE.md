# Project demonstration guide

Use fictional accounts and the isolated test database. Do not use real resumes or credentials in a demonstration.

1. Start PostgreSQL and the backend with the local scoped application role.
2. Start the frontend from `frontend/` with `npm.cmd run dev`.
3. Register a candidate and employer account through the public landing page.
4. As the employer, publish a fictional job and extract requirements.
5. As the candidate, upload `samples/phase13h-fictional-resume.txt`, run extraction and skills, inspect matching, recommendations, skill gaps, review, and reports.
6. Confirm application sharing explicitly, then return to the employer ranking and authorized review views.
7. Use the administrator account only for aggregate health, sanitized model metadata, users, audit, and operational reports.

When presenting results, state that scores and rankings are experimental, skill gaps are prototype-only with `qualified: false`, inconsistency observations require human review, and roadmap completion does not verify mastery. The screenshots in `samples/screenshots/phase13h/` show fictional evidence only.
