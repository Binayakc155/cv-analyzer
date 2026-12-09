# Professional Report Generation — Phase 13G

## Supported report types

Existing backend report types remain the source of truth:

- Candidate: `candidate_dashboard`, `resume_analysis`, `extracted_skills`, `resume_matching`, `resume_inconsistency`, `job_recommendation`, `skill_gap_analysis`, and `learning_roadmap`.
- Employer: `employer_dashboard`, `employer_analytics`, and `candidate_ranking` for an employer-owned job.
- Administrator: `admin_health` only, with operational information.

All report types support JSON, PDF, and CSV output. The portal report manager requires an authorized source when the selected report type needs one, shows stale state, rechecks access on download, and asks for confirmation before deletion.

## PDF format

PDF reports now include CV Analyzer branding, title, generation timestamp, authorized subject, an executive summary, report metadata, structured persisted-data tables, provenance, human-review language, limitations, repeating headers, and page numbers. Long values use wrapped paragraphs and multi-page tables. CSV formula-leading values are neutralized and JSON preserves Unicode and null values.

Reports never expose filesystem storage paths. SHA-256, size, content type, source IDs, source versions, authorization scope, and stale metadata remain persisted with the report record.

## Privacy and limitations

Candidate reports are candidate-owned. Employer reports are scoped to employer-owned jobs and active application sharing; withdrawal can make a report stale and unavailable. Administrator reports are operational-only and do not include private resume content. Report metrics are persisted research-system evidence, not hiring probabilities, real-world model accuracy, or production telemetry.

Representative fictional samples are stored under `samples/reports/phase13g_*`. Programmatic PDF text/page checks passed; no PDF rendering utility is installed, so visual screenshot inspection is not claimed.

