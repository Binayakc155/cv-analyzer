# Phase 17B.1 — Organization Portal Transformation

Status: implemented locally; browser acceptance pending.

The internal `employer` role, routes, database tables, API endpoints and authorization boundaries remain unchanged. User-facing employer terminology now presents an Organization Portal with Recruitment Workspace navigation. The dashboard was replaced with a recruitment-oriented view backed by the existing employer dashboard, job and application APIs.

Implemented navigation:

- Dashboard
- Manage Jobs
- Applicants
- AI Candidate Screening
- Resume Integrity
- Recruitment Reports
- Organization Profile
- Sign Out

The implementation reuses the existing local PostgreSQL/JWT application and does not change Supabase, cloud authentication, models or scoring weights.
