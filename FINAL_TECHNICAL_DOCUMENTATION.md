# Final Technical Documentation

## Problem and objectives

CV Analyzer is an explainable AI-based recruitment and personalized career-development prototype. Its objectives are to process resumes, expose structured evidence, compare resumes with job descriptions, support review-scoped candidate ranking, identify possible inconsistencies, recommend local jobs, identify possible skill gaps and produce learning roadmaps.

The system supports recruitment research and demonstration. It is not an autonomous hiring or fraud-detection system.

## Scope and requirements

Functional scope includes authenticated candidate, employer and administrator workflows; private resume processing; local AI inference; PostgreSQL persistence; candidate/employer dashboards; protected report generation; and opt-in experimental core-AI previews.

Non-functional requirements include CPU-first offline inference, lazy loading, bounded model caching, role and ownership authorization, same-origin BFF access, CSRF protection, HttpOnly cookies, evidence provenance, explicit uncertainty and human review.

## Architecture

The architecture is documented with implementation-derived Mermaid diagrams in [FINAL_SYSTEM_ARCHITECTURE.md](FINAL_SYSTEM_ARCHITECTURE.md). FastAPI provides the API layer, SQLAlchemy/Alembic and PostgreSQL provide persistence, local storage keeps resume/report binaries outside PostgreSQL, and Next.js App Router provides the frontend through an allowlisted same-origin BFF.

## AI/ML architecture

The runtime prototype uses PyPDF/python-docx/TXT parsing, constrained BERT NER with Viterbi decoding and regex contact extraction, taxonomy-based contextual skill extraction, BERT matching, Sentence-BERT embeddings, FAISS retrieval, weighted feature fusion, a pointwise ranker, rule-based inconsistency validation, frozen Sentence-BERT recommendation fusion, contextual skill-gap classifiers and a curated learning graph.

Phase 14H adds opt-in research components: TF-IDF primary retrieval with local SBERT/FAISS fallback, Histogram Gradient Boosting feature fusion, Random Forest ranking and fine-tuned MiniLM NLI integrity reasoning. These components remain experimental and are not in `MODEL_REGISTRY.json` as production-qualified models.

## Dataset and training methodology

Historical development evidence is synthetic and evaluation-ineligible. The repository contains grouped split, duplicate, provenance and annotation tooling under `evaluation/`. Phase 14G established an independent evaluation gate, but no eligible human-labelled benchmark was available. Therefore no independent accuracy, fairness or real-world calibration claim is made.

## Model comparison and research results

The final research selection retained validation-only evidence: TF-IDF retrieval, HGB fusion, Random Forest ranking and hybrid MiniLM NLI integrity reasoning. The original reports record the exact synthetic metrics and failure cases. In particular, integrity retrieval generalization is unresolved and must not be hidden by the strong synthetic precision result.

## Database and API

The current inspected SQLAlchemy metadata contains 21 application ORM entities/tables, with Alembic migration metadata maintained separately. The API is divided into authentication, resume, skills/jobs, matching, applications/ranking, anomaly, recommendations, skill gaps/roadmaps, dashboards/reports, administrator operations and additive experimental core-AI routes. Authorization is enforced server-side; employer resume access requires an active submitted application share.

## Frontend and explainability

The Next.js frontend uses typed API clients, shared design tokens, accessible status states, Recharts/Lucide where appropriate and a strict same-origin BFF. Visualizations preserve evidence spans, null values, unavailable fields, review-required states, stale results, prototype-only status and model provenance. They do not render unsanitized resume HTML or infer hiring probabilities.

## Security and privacy

Resume binaries are stored outside PostgreSQL in controlled storage. Upload validation covers extension/signature, size, generated identifiers, duplicate ownership and parser limits. Authentication uses HttpOnly cookies and CSRF checks. Reports and private candidate data are authorization-checked on every read/download. Antivirus scanning, stronger parser isolation and production secret/deployment controls remain required before production use.

## Testing methodology

Testing combines unit tests, PostgreSQL integration tests, offline CPU model checks, isolated fictional Playwright workflows, static checks, artifact manifest validation and JSON/secret/diff checks. Passing a smoke or browser test confirms implementation behavior for the tested fixture; it does not establish model quality or production readiness.

## Limitations and future work

See [PROJECT_LIMITATIONS_AND_FUTURE_WORK.md](PROJECT_LIMITATIONS_AND_FUTURE_WORK.md). The next research requirement is an approved, consented, anonymized, independently human-labelled and frozen benchmark with leakage controls. Any future model promotion must preserve abstention, evidence review, fairness analysis and independent evaluation gates.
