# Phase 14C-1 Evaluation Workspace

This directory is an isolated, versioned benchmark foundation for the two
research objectives: CV screening and CV consistency review. It is not imported
by the FastAPI application and does not change existing models, artifacts,
dependencies, APIs, or database schemas.

## Contents

- `schemas/` - versioned annotation contracts and field definitions.
- `templates/` - fictional illustrative records only; they are not gold labels.
- `manifests/` - benchmark identity, provenance, split, and governance metadata.
- `scripts/validate_benchmark.py` - dependency-free structural validator.
- `tests/` - focused validator tests using the Python standard library.

Run from the repository root:

```powershell
python evaluation/phase14c1/scripts/validate_benchmark.py --root evaluation/phase14c1
python -m unittest discover -s evaluation/phase14c1/tests -p "test_*.py"
```

The templates deliberately use `annotation_status: illustrative_only` and
`split: illustrative`. They must not be reported as human annotation,
training data, evaluation data, model performance, or ground truth.

## Promotion gate

Before adding real records, create a new manifest revision with source hashes,
license/consent approval, anonymization review, candidate/document/job/source
group IDs, duplicate checks, annotator IDs, adjudication status, and a frozen
test-set hash. Do not place resumes, contact information, access tokens, or
database credentials in this directory.
