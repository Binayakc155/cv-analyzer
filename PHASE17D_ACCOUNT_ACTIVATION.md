# Phase 17D — Controlled Account Activation Procedure

Status: **prepared; not executed**

The migration scope includes 1,452 local application records, but it does not
authorize automatic authentication activation. Application records and Auth
identities are separate systems.

## Activation rules

- Preserve every migrated application UUID, original role, and original status.
- Do not create 1,452 Supabase Auth users automatically.
- Do not copy local password hashes until compatibility is independently proven.
- Do not create an identity link from an email address alone.
- Preserve the 13 existing production Auth users and valid provider-subject
  mappings.
- Leave the one orphan mapping quarantined and unchanged until its provider
  subject is reconciled.
- Keep disabled users inaccessible; do not reactivate them.
- Do not automatically activate administrator access for the 214 local
  administrator records. Administrator activation requires explicit owner
  approval and a subject-based identity link.
- Do not send a bulk confirmation or recovery email.
- Do not migrate `refresh_sessions`, expired authentication tokens, or local
  session cookies.

## Safe lifecycle

1. Import application rows into the destination using stable UUIDs and a
   protected source-to-target manifest. Existing production rows are never
   overwritten.
2. Keep imported users inaccessible to Supabase-authenticated requests until a
   verified provider subject is explicitly approved and linked.
3. For a new user, use the supported Supabase Auth registration/confirmation
   flow, then create the application candidate profile transactionally through
   the existing provisioning path.
4. For an imported owner, require an approved ownership check, verified Auth
   subject, explicit approval reference, and an idempotent UUID-based mapping.
5. Activate only the approved role. Public registration can create candidates;
   it cannot assign employer or administrator roles.
6. Verify candidate, employer, and administrator authorization separately,
   including disabled-account rejection and cross-user access denial.
7. Record only an operational audit event. Never record passwords, tokens,
   private resume contents, or raw email-delivery credentials.

## Rollback boundary

Database rows can be restored from the protected database backup. Auth users,
Auth sessions, and Storage objects require separate provider operations and are
not restored by a public-schema PostgreSQL backup. Revoke sessions before any
approved Auth deletion, and preserve the application-to-provider mapping
manifest for review.

The procedure remains blocked until the exposed server-only key is rotated,
the orphan is dispositioned, missing resume files are resolved, and the owner
approves execution.
