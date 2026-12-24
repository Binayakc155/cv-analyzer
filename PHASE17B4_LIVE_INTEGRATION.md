# Phase 17B-4 — Credential Resolution and Live Application Integration

## Preparation completed

- Added ignored rehearsal configuration template: `.env.cloud.rehearsal.example`.
- Added host-side validation script: `setup_phase17b4_rehearsal.ps1`.
- Added isolated launcher: `run_phase17b4_rehearsal.ps1`.
- The launcher now captures separate backend/frontend stdout and stderr logs under `.tmp/phase17b4-live`, polls readiness, and fails if either child is unavailable.
- Added `provision_phase17b4_runtime.ps1`, which generates a runtime password locally and configures only the isolated rehearsal role.
- Corrected the SQLAlchemy driver selection for the neutral `postgresql://` URI emitted by the host provisioning script. The application now explicitly selects the installed `psycopg` v3 driver instead of attempting a lazy `psycopg2` connection.
- Corrected the generated `CLOUD_DATABASE_USER` metadata to retain the Supavisor project-qualified username used by the session pooler.
- Target is restricted to project `klwxduuedqjeuiilorgm`, ref `klwxduuedqjeuiilorgm`, revision `20261211_11`.
- Google OAuth remains disabled.
- Production and local PostgreSQL 19 configuration are not modified.

## Required local values

The local file must contain the rehearsal publishable key, session-pooler `CLOUD_DATABASE_URL`, and verified `CLOUD_DATABASE_CA_PATH`. An Auth Admin key is optional for fixture tests and must remain server-only. Values are never printed.

## Execution

After filling the ignored file, run:

```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File .\run_phase17b4_rehearsal.ps1
```

The current agent environment cannot read protected credential files, so live Auth, runtime CRUD, browser, email and cleanup results are not claimed here. They must be captured from the authorized host run.

## Latest host evidence

The authorized host rerun completed without restarting healthy services:

- Backend PID `31056`; readiness `true`.
- Frontend PID `15700`; readiness `true`.
- `http://127.0.0.1:8004/health`: HTTP 200.
- `http://127.0.0.1:8004/health/database`: HTTP 200 with `status=ok`.
- `http://127.0.0.1:13004`: HTTP 200.
- Rehearsal project remains `klwxduuedqjeuiilorgm`; production was not targeted.

The earlier readiness failure is resolved. The corrected live runner verified the rehearsal Auth Admin probe, runtime role CRUD/TLS/RLS checks, synthetic fixture creation, identity provisioning, JWT validation, role authorization, BFF session handling, refresh rotation, CSRF, logout and cleanup. It removed one stale synthetic application row left by the earlier runner defect.

The focused regression command completed with `23 passed`. The corrected host runner completed successfully and removed its temporary Auth Admin file.

## Decision

**Accepted for non-email integration only.** Full Phase 17B-4 remains **NO-GO** until controlled-mail confirmation and password-recovery testing are executed. No production cutover is authorized.

Verified independently:

- Focused backend/database authentication tests: `10 passed`.
- Frontend TypeScript check: passed.
- Backend liveness: HTTP 200.
- Frontend liveness: HTTP 200.
- Backend database readiness: passed (`status=ok`).
- Auth Admin probe: passed.
- Candidate and employer JWT/identity mapping: passed.
- Administrator authorization: passed.
- Disabled identity rejection: passed.
- Unmapped identity auto-provisioned as candidate: passed with server-controlled role.
- Refresh rotation, logout, CSRF and candidate/admin BFF boundary: passed.
- Runtime role `cv_analyzer_app`, DML privileges, RLS, foreign-key and unique-constraint checks: passed.
- Synthetic Auth/application fixture cleanup and temporary credential removal: passed.

## Readiness failure diagnosis and remediation

The backend process and frontend both became ready, but the first database probe failed. The health endpoint intentionally returned only `status=unavailable`, so the original host log did not expose the exception. Inspection of the dependency set and connection construction identified the cause: the generated rehearsal URI used the neutral `postgresql://` scheme, while the repository installs `psycopg` v3 and does not install `psycopg2`. SQLAlchemy selects its default PostgreSQL driver lazily, so Uvicorn started successfully and the failure appeared only on the first connection.

Implemented fix:

- `app/database/connection.py` converts a neutral `postgresql://` URL to `postgresql+psycopg://` before engine construction. TLS validation remains enforced by the existing `sslmode=verify-full` and CA-path checks.
- The connection builder now removes `sslmode` and `sslrootcert` from the SQLAlchemy URL query and passes them only through psycopg connect arguments, preventing duplicate driver keyword handling.
- Cloud runtime password resolution now prefers the explicit cloud password or embedded cloud URI password before consulting the generic local `POSTGRES_APP_PASSWORD`. This prevents the root `.env` local password from overriding the isolated rehearsal credential.
- `provision_phase17b4_runtime.ps1` now writes the same project-qualified pooler username to `CLOUD_DATABASE_USER` that it places in the URI.
- Rehearsal-only database-health logging now records only a sanitized exception type and message, so the next host run can identify any remaining transport or authentication failure without exposing credentials.

Local regression evidence after the fix: `tests/test_phase16a3_database_safety.py`, `tests/test_health.py`, and `tests/test_phase16b_auth.py` passed (`23 passed`).

## Next host-side action

The non-email integration runner is complete. The remaining manual step is to approve a controlled rehearsal inbox before any email confirmation or password recovery test. Do not resend mail or change SMTP settings without that approval.

```powershell
"status=accepted_for_non_email_integration"
```

The runner created only `example.invalid` synthetic users, removed those fixtures, revoked sessions, removed one stale synthetic row, and deleted the temporary Auth Admin file. It does not send confirmation or recovery email; those require a separately approved controlled inbox and respect provider rate limits.

## Phase 17B-4B/4C follow-up

The follow-up verification is recorded in [PHASE17B4B_EMAIL_INTEGRATION.md](PHASE17B4B_EMAIL_INTEGRATION.md) and [PHASE17B4C_BUSINESS_WORKFLOW_INTEGRATION.md](PHASE17B4C_BUSINESS_WORKFLOW_INTEGRATION.md).

- The rehearsal project is `ACTIVE_HEALTHY`, remains at Alembic `20261211_11`, and the read-only schema check returned 24 tables, 230 columns, 245 constraints, 92 indexes, 37 foreign keys, RLS on 24 tables, and 23 policies.
- No email was sent. Hosted SMTP settings and organization-recipient membership are not exposed by the connected database tools, and no temporary rehearsal Auth Admin file or approved mailbox address was available to the runner.
- The full backend regression suite passed. Frontend typecheck, lint, and production build passed. The isolated Playwright harness ran 29 tests: 12 passed, 8 failed, 3 skipped, and 6 did not run. The failures are existing phase13–15 fixture/UI expectations and are not evidence of successful business-workflow acceptance.
- Full Phase 17B-4 remains **NO-GO**. Non-email integration remains accepted; email and business workflow acceptance remain blocked until the controlled inbox/cloud configuration evidence and a temporary rehearsal Auth Admin credential are supplied locally.
