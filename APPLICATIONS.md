# Candidate applications (Phase 12G)

Candidates create applications with `POST /api/v1/applications` and explicitly select an extracted resume. Candidates may list, inspect, and withdraw only their own applications. Duplicate active applications for the same candidate/job are rejected; a withdrawn application may be resubmitted.

Employers can see applications only for jobs they own through `GET /api/v1/jobs/{job_id}/applications`. Withdrawal revokes future resume access and ranking eligibility; historical rows are retained for auditability.

No automatic candidate rejection occurs. Application and AI outputs remain review-required.
