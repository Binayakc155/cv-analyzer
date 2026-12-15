# Email Authentication Rollback Plan V1

1. Disable `EMAIL_AUTH_ENABLED` and restart the backend/frontend.
2. Leave `AUTH_PROVIDER_MODE=local`; no cloud Auth or SMTP setting is changed by Phase 16C-2.
3. Confirm `/api/v1/auth/register` follows the existing local flow and protected routes still require active authentication.
4. Revoke any provider credential that was manually created for a later live acceptance test.
5. Remove only fictional test users, profiles, token rows, sessions, and captured mock messages created by that test.
6. If the local schema change must be reverted, take a verified local backup and run `alembic downgrade 20261211_10`; never downgrade a cloud database from this phase.
7. Verify `email_auth_tokens` is absent only after the downgrade and that the Alembic head is `20261211_10`.

No rollback step changes AI models, APIs outside authentication, RLS policy intent, existing accounts, or the Supabase project.

