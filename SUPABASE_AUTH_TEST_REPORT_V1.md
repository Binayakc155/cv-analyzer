# Supabase Auth Test Report V1

## Results

- Focused Phase 16B unit tests: **8 passed**.
- Complete backend regression suite: **67 passed, 0 failed**, with six pre-existing scikit-learn serialization warnings.
- Isolated migration downgrade `20261208_10 -> 20261208_09`: **passed**.
- Isolated migration upgrade `20261208_09 -> 20261208_10`: **passed**.
- Existing cloud database integration baseline remains recorded as passed in
  the Phase 16A-3 reports; no cloud-auth mutation was performed here.

## Covered

The focused tests cover HTTPS configuration, asymmetric JWT verification,
issuer/audience/signature/expiry rejection, anonymous and unsupported algorithm
rejection, legacy HS256 fail-closed behavior, missing and duplicate identity
mappings, explicit verified linking, email-only linking prevention and database
role precedence over user metadata.

## Not claimed

Live Supabase Auth sign-in, email confirmation, password reset, refresh-token
rotation, sign-out revocation and OAuth were not claimed because no approved
isolated Auth accounts or cutover configuration were provided.

## Phase 16B-2 local verification

- Frontend TypeScript typecheck: passed.
- Frontend ESLint with zero warnings: passed.
- Existing isolated browser authentication suite: 4 passed.
- `git diff --check`: passed.
- The provider-aware BFF is covered by static type/lint verification; live
  Supabase REST calls, JWKS retrieval and cookie rotation still require the
  approved isolated cloud test path.
