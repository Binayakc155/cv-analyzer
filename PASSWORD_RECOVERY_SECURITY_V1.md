# Password Recovery Security V1

- Recovery requests return the same message for known and unknown addresses.
- Recovery tokens are random, hashed at rest, single-use, and expire after the configured TTL.
- Raw recovery tokens are never logged, persisted, returned by the API, or included in reports.
- Redirects are fixed to the configured application origin; no user-controlled destination is accepted.
- New passwords use the existing minimum 12-character upper/lower/numeric policy.
- A successful reset revokes every stored local refresh session for the user.
- Existing short-lived access JWTs are not silently lengthened; they expire normally, while refresh is blocked immediately.
- The BFF requires CSRF and Origin validation for recovery mutations and uses existing HttpOnly cookie boundaries.
- SMTP credentials, Supabase secret keys, and provider tokens are server-only and are not part of this phase.

Supabase’s provider-managed flow also treats reset requests as non-enumerating and requires an allowlisted redirect URL; the application will use that behavior only after the cloud configuration is explicitly approved.

