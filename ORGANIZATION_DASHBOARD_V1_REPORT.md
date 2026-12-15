# Phase 17B.1 — Recruitment Dashboard

The Recruitment Dashboard now displays actual organization-owned data:

- published active jobs;
- total application records;
- persisted experimental screening results;
- pending evidence-review counts;
- active vacancy cards with location, employment type, publication date and applicant count;
- recent authorized application records;
- AI screening and neutral resume-integrity summaries;
- working job, applicant, screening, integrity and report shortcuts.

Missing fields remain unavailable. Candidate names, company profiles, detailed status history and unsupported integrity counts are not inferred from IDs or other records. No expensive model inference runs during dashboard loading.

Empty, loading and error states are included. The no-vacancy state provides the requested working Create Job action.
