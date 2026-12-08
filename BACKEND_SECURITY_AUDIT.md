# Backend security audit — Phase 12L

## Verified

- Public registration accepts only candidate or employer roles; administrator creation is a controlled local command.
- Passwords use Argon2id through `pwdlib`; access tokens validate signature, issuer, audience, type, expiry, `iat`, `nbf`, and `jti`.
- Refresh tokens are rotated, hashed in PostgreSQL, replay-detected, and revoked on logout/password change/disabled account.
- Candidate resume, extraction, recommendation, skill-gap, and roadmap routes enforce ownership. Employer analysis requires an active application with explicit resume sharing.
- Withdrawn applications revoke employer match/report download authorization and stale ranking output.
- Resume/report storage uses generated UUID filenames, path containment, private local roots, size limits, checksums, and cleanup on validation errors.
- DOCX archives enforce path and decompression limits; encrypted/scanned PDFs are rejected or reported as OCR-required.
- Report CSV values beginning with formula characters are neutralized; reports do not expose storage filesystem paths.
- `.env`, `.data`, model artifacts, and private uploads are ignored by Git; no model or environment files are tracked.
- Production startup rejects default/short JWT secrets, missing database URL, admin database users, and wildcard credentialed CORS.

## Limitations

Login throttling is process-local and not suitable for a distributed deployment. Antivirus scanning, parser sandboxing, HTTPS/reverse-proxy enforcement, centralized rate limiting, audit-log review APIs, report retention, backups, and background stale-report jobs remain production requirements. No antivirus protection is claimed.
