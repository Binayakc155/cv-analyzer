# Cloud Database Security Plan V1

## Security objective

Keep Supabase as a private persistence layer behind the FastAPI authorization
boundary. Candidate resume data, extraction output, reports, recommendations,
skill gaps, roadmaps and employer-shared records must not become public through
the Supabase Data API or browser code.

## Roles

- Migration identity: controlled, short-lived or tightly restricted identity used
  only for reviewed schema operations. It is not an application runtime secret.
- Runtime identity: scoped FastAPI database role with only the schema/table/sequence
  privileges required by the service. It must not be a PostgreSQL administrator,
  `service_role`, or `BYPASSRLS` identity.
- Browser roles: `anon` and `authenticated` receive no direct access to these
  private application tables during the initial backend-only architecture.

Role passwords are provisioned and rotated outside the repository. The generated
SQL does not create password-bearing roles or contain credentials.

## Data API and RLS

`evaluation/cloud_migration/security_v1.sql` is deliberately deny-by-default:

- revokes public, `anon`, and `authenticated` schema/table/sequence/function
  access where those roles exist;
- revokes matching default privileges;
- enables RLS on application tables; and
- creates no permissive policies and no runtime grants.

This baseline is not intended to be applied blindly to a running application.
Before runtime access is granted, the project must choose one of two reviewed
architectures: keep the tables unexposed and enforce all authorization through a
private direct connection, or map the authenticated application identity into a
transaction-local context and write/test explicit RLS policies. User-editable
metadata must never be the authorization source. Do not grant `BYPASSRLS` to the
runtime role merely to bypass an unfinished policy design.

If Supabase Data API is not used, disabling it for the project is an additional
defense-in-depth option to review in the cloud dashboard. Any future exposed
table, view, function or Storage object requires its own grants and policy review.

## Application authorization invariants

The cloud design must preserve the existing FastAPI rules:

- candidates own their resumes and private analysis;
- employers see resume material only through an active application share;
- withdrawal revokes employer access and ranking eligibility;
- administrators receive operational metadata, not private candidate content;
- reports recheck authorization on every read/download;
- model outputs remain review signals, never hiring probabilities, fraud verdicts
  or automatic rejection decisions.

## Transport and secrets

- Use TLS and prefer `verify-full` with the Supabase CA certificate.
- Keep cloud database URLs, passwords, JWT secrets, CA paths and deployment
  configuration in the deployment secret manager or ignored environment files.
- Do not place `service_role` keys or database credentials in Next.js public
  variables, browser bundles, screenshots, logs or reports.
- Keep the local `.env` pointed at local PostgreSQL until a later approved cutover.
- Keep `DATABASE_TARGET=cloud` and cloud migration execution explicitly opt-in.

## Storage boundary

Resume binaries and report files remain outside PostgreSQL. If Supabase Storage is
considered later, use a private bucket and independently reviewed object policies;
table authorization does not automatically secure Storage objects.

## Verification required before activation

1. Review grants and default privileges as the actual cloud roles.
2. Verify no Data API role can read or write application tables.
3. Verify runtime CRUD, rollback and authorization with a fictional isolated data
   set.
4. Verify RLS policies, if introduced, with explicit allow/deny tests for candidate,
   employer, administrator and unauthenticated contexts.
5. Verify TLS, certificate validation, connection recycling and pool limits.

