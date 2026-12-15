# Phase 16E.4 — Supabase Email Authentication Verification

## Result

**Partially verified; live email delivery remains pending approval and mailbox evidence.**

### Phase 16E.4C fix

The missing-token screen was caused by a frontend state bug. A successful Supabase signup with email confirmation enabled returns `verification_required` and no session token. The registration form previously navigated to bare `/verify-email`, whose confirmation page correctly rejected the missing token. Registration now navigates to `/verify-email?status=pending`, which displays the check-email instruction and does not attempt token verification. Token verification remains required when the user follows the actual email link.

No hosted Auth settings were changed, no cloud database writes were performed, and no email was sent by this audit.

## Existing implementation

Supabase mode is implemented in the Next.js BFF:

- registration calls Supabase `/auth/v1/signup` with the approved `/auth/confirm` redirect;
- confirmation exchanges the provider `token_hash` through `/auth/v1/verify`;
- the exchanged session is explicitly mapped through the backend identity endpoint;
- recovery calls `/auth/v1/recover`, exchanges the recovery fragment, and stores the session in HttpOnly cookies;
- password reset calls `/auth/v1/user` with the cookie-held access token, then clears session cookies;
- resend calls `/auth/v1/resend`;
- CSRF checks remain required for all browser mutations;
- provider errors are categorized without exposing credentials or tokens.

Local mode retains the separate token-hash email service with hashed, expiring, single-use tokens, resend throttling, account-enumeration-safe responses, and session revocation after reset.

## Verification matrix

| Flow | Result | Evidence |
|---|---|---|
| Local registration and confirmation | PASS | `tests/test_phase16c_email_auth.py` |
| Local single-use confirmation token | PASS | same test |
| Local login blocked before confirmation | PASS | same test |
| Local recovery request enumeration safety | PASS | same test |
| Local single-use password reset | PASS | same test |
| Session revocation after local reset | PASS | same test |
| Supabase registration/confirmation route wiring | PASS (code audit) | BFF route and provider helper inspection |
| Supabase recovery/reset route wiring | PASS (code audit) | BFF route and provider helper inspection |
| Supabase password change | PASS (code audit) | provider `/auth/v1/user` update path |
| Expired/reused Supabase link behavior | PENDING live provider test | requires one approved mailbox flow |
| Actual confirmation email delivery | BLOCKED/PENDING | no send performed; hosted settings not changed |
| Actual recovery email delivery | BLOCKED/PENDING | no send performed; hosted settings not changed |

Focused regression command:

```powershell
& .\.venv\Scripts\python.exe -m pytest -q tests/test_phase16c_email_auth.py tests/test_auth_integration.py tests/test_phase16b_auth.py
```

Result: **10 passed**. Frontend TypeScript and ESLint completed successfully. The production build compiled and generated all pages, but the combined command exceeded the 120-second command limit during final build tracing; no compilation or type error was reported.

## Security review

The implementation preserves the same-origin BFF boundary, HttpOnly session cookies, CSRF validation, explicit identity mapping, provider-side session validation, generic recovery responses, and no email-only application-account linking. Google OAuth remains configuration-gated and was not enabled. The local application database remains the target.

## Remaining manual acceptance

To complete live Supabase email acceptance, approve a single isolated fictional mailbox test and verify the current Supabase Dashboard URL configuration, email confirmation/recovery templates, and permitted default SMTP recipient. Then perform exactly one confirmation and one recovery flow, recording only sanitized outcomes. Do not paste credentials, tokens, or links into the repository or chat.

Until that evidence exists, Phase 16E.4 is not accepted for live email delivery. No Phase 16D or later phase is started by this report.
