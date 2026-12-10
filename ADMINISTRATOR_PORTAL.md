# Administrator Portal

Phase 13E provides a narrowly scoped administrator workspace for operational oversight.

## Routes and capabilities

- `/admin` — aggregate counts from the administrator dashboard.
- `/admin/users` — bounded email search, role/status filters, pagination, and account disable/reactivation.
- `/admin/health` — live service, PostgreSQL, Alembic revision, application version, and model-runtime readiness.
- `/admin/models` — read-only sanitized registry and historical runtime metadata.
- `/admin/audit` — bounded operational audit summaries with exact action/resource filters.
- `/admin/reports` — `admin_health` JSON/PDF/CSV generation, download, listing, and deletion.

All routes use the same-origin Next.js BFF with an explicit method/path allowlist. FastAPI role checks are authoritative; mutations retain the existing HttpOnly-cookie and CSRF protections.

## Privacy and safety boundary

Administrator responses do not include passwords, password hashes, access/refresh tokens, resume contents, extraction evidence, recommendations, skill gaps, roadmaps, or unrelated private reports. User management cannot assign arbitrary roles, impersonate accounts, delete accounts, or disable the current administrator; the last active administrator is protected. Status changes create minimal audit events.

Model monitoring reports availability and recorded offline smoke-test metadata only. It does not load every model, modify artifacts, retrain, or claim production accuracy, fairness, qualification, or hiring validity. The skill-gap prototype remains `qualified: false` and requires verification. Inconsistency observations remain review signals, not fraud proof.

## Verification

Actual fictional PostgreSQL/API workflow and full regression results are recorded in `reports/administrator_portal_verification_v1.json`. Phase 13I-F adds grouped navigation, breadcrumbs, contextual actions, persistent account/audit labels, and responsive operational/model evidence without exposing private content. The targeted Playwright check passed with Chromium 140.0.7339.186; evidence is in `reports/administrator_portal_redesign_v2.json` and `samples/screenshots/phase13i_f/manifest.json`. Production deployment still requires HTTPS, reverse-proxy controls, rate limiting, audit retention/access policy, monitoring infrastructure, and stronger operational controls.
