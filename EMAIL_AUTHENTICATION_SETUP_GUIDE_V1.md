# Email Authentication Setup Guide V1

## Safe local development

Keep these settings in the ignored local `.env` only:

```dotenv
EMAIL_AUTH_ENABLED=true
AUTH_EMAIL_DELIVERY=mock
AUTH_EMAIL_BASE_URL=http://127.0.0.1:3000
AUTH_EMAIL_TOKEN_TTL_MINUTES=30
AUTH_EMAIL_MIN_RESEND_SECONDS=60
```

The mock adapter deliberately sends nothing. Automated tests inject a capture adapter without exposing tokens in output.

## Before any live email test

Obtain explicit approval for one free provider, one verified sender/domain, one isolated test mailbox, the exact callback URLs, and the provider credential storage method. Configure `AUTH_EMAIL_DELIVERY=smtp` and the server-only `AUTH_SMTP_*` variables locally. Never place those values in frontend `NEXT_PUBLIC_*` variables or tracked files.

For hosted Supabase Auth, configure the Site URL and redirect allowlist first. The confirmation and recovery templates must use the provider-supported token variables and must not accept arbitrary `next` URLs.

## Rollback

Set `EMAIL_AUTH_ENABLED=false`, stop the server, revoke provider credentials if they were issued, and run the documented rollback checks. Do not disable RLS or delete non-test users.

