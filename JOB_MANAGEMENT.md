# Job management (Phase 12F)

Employers can create, edit, publish, close, list, and delete their own jobs through `/api/v1/jobs`. Job records include title, description, location, employment type, status, timestamps, and a content version. Candidates can view published jobs only. Draft and closed jobs are private to their employer.

`POST /api/v1/jobs/{job_id}/skills/extract` applies the existing conservative requirement rule classifier and persists canonical requirements in `job_skills`. Categories are `mandatory`, `preferred`, `optional`, `not_required`, and `unspecified`; ambiguous results remain review-required.

No employer endpoint can access candidate resumes or matching results without an explicit sharing/application workflow. Employer matching access is denied by default.
