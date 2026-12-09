# Report generation — Phase 12K

`POST /api/v1/reports/generate` accepts `report_type`, `format` (`json`, `pdf`, or `csv`), and the source identifier required by that report. Reports are persisted in PostgreSQL with source IDs, source versions, authorization scope, content type, byte size, SHA-256, status, and stale state.

Report files are stored outside PostgreSQL below `REPORT_STORAGE_ROOT` (default `.data/reports`) with UUID filenames. The storage URI is never returned as a filesystem path. Every detail and download request rechecks ownership and role. Candidate reports are private; employer analytics are limited to owned jobs and authorized active applications; administrator reports contain operational health only.

PDF files include page numbers and a human-review notice. CSV values beginning with `=`, `+`, `-`, or `@` are prefixed to reduce spreadsheet formula injection risk. Reports exclude raw resume text by default. Production deployments should add background stale invalidation, retention policies, access logging, antivirus scanning, and parser isolation.

Sample fictional outputs are generated under `samples/reports/`.

Phase 13G adds branded professional PDFs with metadata, executive summary language, provenance, structured wrapped tables, repeating headers, and page numbers. The role portals use a shared report manager for supported report/source/format selection, stale-state display, authorized downloads, and deletion confirmation. The supported report matrix and limitations are documented in [PROFESSIONAL_REPORT_GUIDE.md](PROFESSIONAL_REPORT_GUIDE.md).
