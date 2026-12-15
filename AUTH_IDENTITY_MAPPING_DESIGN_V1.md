# Auth Identity Mapping Design V1

## Table

`supabase_identity_links` contains:

- `provider`: currently `supabase`.
- `provider_subject`: immutable Supabase Auth user subject.
- `application_user_id`: existing `users.id` UUID.
- `provider_email`: audit snapshot only, never a lookup key.
- `email_verified_at`: timestamp from the approved linking process.
- timestamps and unique constraints.

## Invariants

- One Supabase subject maps to at most one application user.
- One application user maps to at most one Supabase identity for this provider.
- The target application user is selected by UUID, not by email.
- A link requires explicit confirmation, an approval reference and verified
  ownership. Unverified email and missing approval are rejected.
- Application `role` and `status` remain authoritative. Supabase token metadata
  cannot escalate a candidate to employer or administrator.
- Missing, duplicate or inactive mappings deny access without account creation.

## Threats addressed

This prevents email-only account takeover, duplicate accounts, role escalation,
cross-account access and use of disabled application accounts. It also preserves
all existing candidate/employer relationships because `users.id` is unchanged.
