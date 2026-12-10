# Phase 14E research workspace

This directory contains the isolated CV integrity research engine and fictional development data. It is intentionally outside the application runtime.

Run from the repository root with `.venv\Scripts\python.exe`:

```powershell
python evaluation/phase14e/scripts/prepare_integrity_dataset.py --source evaluation/phase14c4/integrity/cv_integrity_development_v2.jsonl --output evaluation/phase14e/data/clean --report reports/cv_integrity_dataset_quality_v2.json
python evaluation/phase14e/scripts/run_integrity_experiments.py --dataset evaluation/phase14c4/integrity/cv_integrity_development_v2.jsonl --challenge evaluation/phase14e/data/challenge/cv_integrity_challenge_v1.jsonl --output reports/cv_integrity_semantic_experiments_v2.json --checkpoint-dir evaluation/phase14e/checkpoints
python evaluation/phase14e/scripts/run_end_to_end.py --challenge evaluation/phase14e/data/challenge/cv_integrity_challenge_v1.jsonl --output reports/cv_integrity_end_to_end_verification_v1.json
```

No command downloads data or modifies application artifacts. The source corpus and challenge remain synthetic and evaluation-ineligible.
