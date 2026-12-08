# Resume Processing (Phase 12E)

Resume binaries are stored outside PostgreSQL under `RESUME_STORAGE_ROOT` (default `.data/resumes`) in owner-scoped UUID filenames. PostgreSQL stores only the controlled storage reference, original filename, MIME type, byte count, SHA-256 checksum, processing status, extracted text and model provenance.

## API

All endpoints require a candidate access token and enforce candidate ownership:

- `POST /api/v1/resumes/upload` — multipart field `file`; accepts PDF, DOCX and TXT, up to `MAX_RESUME_BYTES`.
- `GET /api/v1/resumes?offset=0&limit=20` — paginated owner listing.
- `GET /api/v1/resumes/{resume_id}` — metadata only.
- `GET /api/v1/resumes/{resume_id}/download` — owner-only binary download.
- `POST /api/v1/resumes/{resume_id}/extract` — parse and run the local constrained BERT NER plus regex pipeline.
- `GET /api/v1/resumes/{resume_id}/extraction` — persisted extraction and provenance.
- `DELETE /api/v1/resumes/{resume_id}` — removes the database record and stored binary.

Extraction returns fields and entities with category, evidence text, offsets and source. `review_required` is always preserved for this hiring-related workflow; model scores are not verified correctness probabilities. Inconsistency or extraction flags are not proof of fraud and must receive human review.

PDF, DOCX and TXT parsing is local and offline. Encrypted or malformed files are rejected. PDFs with no extractable text return `ocr_required`; OCR is intentionally deferred. DOCX ZIP paths and uncompressed size are bounded. Files are never executed.

Synchronous FastAPI handlers are used for local development; extraction runs in the worker thread and is bounded to one concurrent model extraction by default. Production deployment should use isolated workers, a job queue, antivirus scanning and stronger parser sandboxing.

## Privacy and limitations

Do not log credentials, resume contents or contact details. The storage directory is not a public static route. Configure retention and backups separately. Test fixtures use fictional data. Existing research models retain their synthetic benchmark limitations and require verification before employment decisions.
