# Phase 14G Independent Evaluation Workspace

This directory contains preparation tooling for an independent, human-labelled evaluation of the research-only screening and integrity engines.

Current gate: **human evaluation pending**. No eligible consented CV/JD records or independent human labels are stored here. Existing synthetic records remain outside the independent benchmark and are never copied into it.

The workspace provides:

- immutable selected-model and checkpoint manifest generation;
- provenance, consent and anonymization templates;
- a browser-local annotation workbench with save/resume and JSON/CSV export;
- screening, ranking and integrity annotation schemas;
- agreement and adjudication tooling;
- duplicate, near-duplicate, group-leakage, offset and completeness validation;
- independent evaluation runners that refuse to report metrics until the eligibility gate passes;
- blocked/pending reports with null metrics.

No script in this directory modifies application code, `MODEL_REGISTRY.json`, original checkpoints or the database.

## Safe workflow

1. Obtain source/license/consent approval and record it in the provenance register.
2. Anonymize and pseudonymize records before placing them in an evaluation workspace.
3. Prepare annotation tasks with model predictions hidden.
4. Have two independent evaluators annotate before adjudication.
5. Validate duplicates, group separation, evidence offsets and completeness.
6. Freeze the benchmark and hash its manifest.
7. Run independent evaluation once, without tuning on the frozen set.

The current public-source investigation is recorded in `templates/source_approval_matrix_v1.json`. No resume-like source was acquired in Phase 14G.

