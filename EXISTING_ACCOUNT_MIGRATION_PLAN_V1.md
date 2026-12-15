# Existing Account Migration Plan V1

## Decision

No existing application account or password hash was migrated in Phase 16B.
The local Argon2id hashes are not assumed to be import-compatible with Supabase
Auth. Supabase Auth documents its own password storage and does not provide a
project-specific guarantee that this application's Argon2id records can be
imported safely.

## Safe migration sequence

1. Produce a minimized, access-controlled inventory containing application UUID,
   normalized email, role, status and profile relationship only.
2. Require an explicit migration approval and a verified ownership flow for each
   account. An email string match is not sufficient.
3. Create the Supabase Auth user through an approved invitation or password-reset
   flow. Do not set `email_confirmed_at` on behalf of a user.
4. After the user completes the verified flow, create one mapping by explicit
   application UUID and Supabase subject using `create_explicit_supabase_link`.
5. Revoke old local sessions only at an approved cutover checkpoint.
6. Keep the local account and profile data until post-cutover verification and
   rollback approval are complete.

## Dry-run inventory

The repository contains the mapping design and migration code only. No real
account inventory was exported, no passwords or tokens were read, and no
Supabase Auth users were created.

## Rollback

Before cutover, keep `AUTH_PROVIDER_MODE=local`, preserve the existing local
password/session tables, and remove only verified mapping rows if a link must be
reversed. The migration downgrade removes the empty mapping table and leaves
existing users, profiles and relationships intact. A production rollback must
also revoke Supabase sessions through the approved Supabase Auth workflow.
