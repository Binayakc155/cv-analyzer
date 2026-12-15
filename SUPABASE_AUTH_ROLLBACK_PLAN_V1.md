# Supabase Auth Rollback Plan V1

1. Keep `AUTH_PROVIDER_MODE=local` and restart the FastAPI process. This is the
   default and does not require a schema change.
2. Stop any Supabase-authenticated frontend flow before changing mode.
3. Revoke Supabase sessions through the approved Supabase Auth client/admin
   workflow if any were created.
4. If the additive mapping migration was applied to a non-production target,
   downgrade `20261211_10` only after confirming the mapping table is empty or
   exporting an approved mapping backup. The downgrade does not delete users,
   profiles or application relationships.
5. Do not delete local users, Argon2id hashes or refresh sessions as part of a
   rollback.

No production rollback was executed in this phase.

## Phase 16B-2 BFF rollback

Set the frontend and backend `AUTH_PROVIDER_MODE` values back to `local` and
restart both processes. Existing local auth cookies are then handled by the
unchanged local routes. Do not delete local users or sessions. If a Supabase
session was created during an approved test, revoke it through the provider
before removing its test mapping and Auth identity.
