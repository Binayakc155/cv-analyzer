# Authentication and Authorization — Phase 12D

## Endpoints

| Method | Endpoint | Access |
|---|---|---|
| POST | `/api/v1/auth/register` | Public; candidate or employer only |
| POST | `/api/v1/auth/login` | Public |
| POST | `/api/v1/auth/refresh` | Public with a valid refresh token |
| POST | `/api/v1/auth/logout` | Public with a refresh token |
| POST | `/api/v1/auth/logout-all` | Authenticated user |
| GET | `/api/v1/auth/me` | Authenticated user |
| POST | `/api/v1/auth/change-password` | Authenticated user |
| GET/PATCH | `/api/v1/users/me` | Authenticated owner |
| GET | `/api/v1/admin/users` | Administrator |
| PATCH | `/api/v1/admin/users/{id}/status` | Administrator |

## Flow and token lifecycle

Passwords are hashed with Argon2id through `pwdlib`. Access JWTs are short-lived and include issuer, audience, algorithm, type, subject, role, issued-at, not-before, expiry, and a unique ID. Refresh JWTs are stored only as SHA-256 hashes in `refresh_sessions`; rotation revokes the old session before issuing a replacement. Reuse of a revoked refresh token is rejected. Logout revokes one session, logout-all revokes all sessions for the user, and password changes revoke all refresh sessions.

JWT validation accepts only HS256 and requires issuer, audience, expiry, issued-at, not-before, subject, token type, and JWT ID. The signing secret must be supplied through `JWT_SECRET_KEY`; the development placeholder is rejected for token creation.

## Roles and ownership

- Candidate: own profile and future candidate-owned analysis resources.
- Employer: own employer profile and future employer-owned job resources.
- Administrator: controlled local account management and system monitoring.

Public registration cannot create administrators. Role fields are excluded from profile updates. Resource endpoints must apply both role authorization and ownership/tenant filtering; the current Phase 12D scope implements that boundary for user profiles and administrator status controls.

## Security limitations

Login throttling is an in-memory, per-process development-safe limit of five failed attempts per email in five minutes; production deployment should use a shared rate-limit store. Email verification and password reset are pending a real delivery service. Passwords, JWTs, refresh hashes, database credentials, and resume contents are not logged or returned. AI screening outputs remain human-review signals and never automatic rejection decisions.
