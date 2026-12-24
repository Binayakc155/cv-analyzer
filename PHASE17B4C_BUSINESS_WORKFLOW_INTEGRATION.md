# Phase 17B-4C — Rehearsal Business Workflow Integration

## Result

**BLOCKED / NO-GO for live business-workflow acceptance.** The healthy rehearsal processes were not restarted, and no production or real-user data was touched. Live synthetic candidate/employer fixtures were not recreated because the temporary rehearsal Auth Admin credential was intentionally removed after Phase 17B-4 non-email acceptance.

## Executed evidence

- Backend `http://127.0.0.1:8004/health`: HTTP 200.
- Backend `http://127.0.0.1:8004/health/database`: HTTP 200 with healthy status.
- Frontend `http://127.0.0.1:13004/`: HTTP 200.
- Unauthenticated access to candidate dashboard, jobs, resumes, applications, and reports returned HTTP 401 on the running rehearsal backend.
- Read-only rehearsal schema verification: 24 tables, 230 columns, 245 constraints, 92 indexes, 37 foreign keys, 24 RLS-enabled tables, 23 policies, Alembic `20261211_11`.
- Full Python regression suite passed with no failures.
- Frontend TypeScript check, ESLint, and production build passed.
- Existing Playwright harness: 29 collected; 12 passed, 8 failed, 3 skipped, 6 did not run. The failures are in older phase13–15 fixture/UI expectations; this is not a passing live business-workflow result.

## Business workflow matrix

| Workflow | Result | Evidence or blocker |
|---|---|---|
| Candidate profile create/update | BLOCKED | Requires a live synthetic Supabase identity and local mapping fixture |
| Resume upload | BLOCKED | Requires candidate fixture; no live file was uploaded |
| Resume extraction and skill extraction | BLOCKED | Requires uploaded synthetic resume; no live model request was made |
| Employer profile and job creation | BLOCKED | Requires employer fixture; no live job was created |
| Matching and match score | BLOCKED | Depends on extracted resume and published job |
| Candidate ranking | BLOCKED | Depends on submitted synthetic application |
| Application submission/status | BLOCKED | Depends on candidate/employer fixtures and extracted resume |
| Skill gap/recommendations | BLOCKED | Depends on extracted resume and published job |
| Fake resume/integrity analysis | BLOCKED | Depends on extracted resume; not executed without fixture |
| Screening and report generation | BLOCKED | Depends on authorized synthetic source records |
| Unauthenticated protected-route denial | PASS | Five protected API surfaces returned HTTP 401 |
| Cross-user access denial | NOT EXECUTED | Requires two live synthetic identities |
| Synthetic cleanup | PASS for this run | No new fixtures were created; prior non-email run cleanup remains recorded as passed |

## Required continuation gate

Create the ignored `.env.cloud.rehearsal.auth-admin.local` from its example and paste a rehearsal-only Auth Admin key locally. Then the existing host runner can create isolated `example.invalid` users and clean them after the tests. Email testing additionally requires Dashboard verification and one explicitly approved team mailbox. No key or mailbox address should be sent through chat.

