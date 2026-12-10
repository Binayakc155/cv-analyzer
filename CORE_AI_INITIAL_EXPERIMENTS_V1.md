# Core AI Initial Experiments v1

## Scope and safety

Phase 14C-4 ran bounded CPU development experiments for advanced CV screening and CV integrity. All measurements below are synthetic-development measurements. They are not independent human evaluation, real-world accuracy, hiring probabilities or fraud probabilities. No application model was replaced and no checkpoint under `models/` was modified.

## Data used

- Public synthetic matching reference: 10,000 resumes, 2,500 jobs and 2,500 mapping rows acquired as three parquet files; 607,629 bytes total; MIT license recorded in the acquisition manifest. Source card: <https://huggingface.co/datasets/BrainResearchGroup/candidate-matching-synthetic>.
- Screening development corpus: 10,118 balanced resume/JD pairs, 5,059 positive and 5,059 hard-negative records. Splits: 5,000 train, 2,374 validation, 2,744 held-out synthetic development test.
- Auxiliary screening sets: 2,000 contextual-skill records, 2,000 hard negatives, 2,000 experience records, 2,000 qualification records, 2,000 project records and 100 ranking groups.
- Integrity development corpus: 5,000 fictional cases, with 2,191 contradiction, 937 consistent and 1,872 insufficient/unknown cases across 16 categories.
- O*NET 31.0 was used only as occupational context; it is not an applicant label source or evaluation set. Official source and license information are recorded at <https://www.onetcenter.org/database.html> and <https://www.onetcenter.org/license_agreements.html>.

## Leakage and quality controls

The screening split has zero candidate-group leakage, zero job-group leakage and zero exact duplicate pairs. The integrity split has zero document-group leakage and zero exact duplicate records. The validator retained 847 screening near-duplicate buckets for manual review instead of silently removing them. All records are marked `human_label: false` and `evaluation_eligible: false`.

## Screening results

| Baseline | Macro F1 | Precision | Recall | NDCG@10 | Recall@5 |
|---|---:|---:|---:|---:|---:|
| TF-IDF + logistic regression | 0.9756 | 0.9895 | 0.9614 | 0.9880 | 0.9761 |
| Structured random forest | 0.9580 | 0.9227 | 1.0000 | 0.9780 | 0.9717 |
| TF-IDF cosine | 0.9119 | 0.8684 | 0.9716 | 0.9582 | 0.9367 |

Thresholds were selected on validation data only. Training durations were approximately 1.19 seconds, 0.28 seconds and 1.27 seconds respectively on the local CPU environment. These results are strongly limited by synthetic source construction and must not be generalized.

## Integrity results

| Baseline | Macro F1 | Contradiction precision | Contradiction recall | False-positive rate | Abstention coverage |
|---|---:|---:|---:|---:|---:|
| TF-IDF + logistic regression | 1.0000 | 1.0000 | 1.0000 | not applicable to multiclass output | not applicable |
| Structured random forest | 1.0000 | 1.0000 | 1.0000 | not reported by this multiclass model | not applicable |
| Deterministic rules | 0.7742 | 1.0000 | 0.5307 | 0.0000 | 0.3739 |

The perfect ML scores are a warning: the synthetic examples contain overt lexical/category cues. They are evidence that the pipeline runs, not evidence of contradiction-detection reliability. The deterministic rules had lower recall while preserving precision and abstaining on ambiguous evidence, which is consistent with the project’s human-review requirement.

## Existing models

The existing BERT, SBERT, FAISS and neural ranking artifacts remain locally verified and unchanged. They were not loaded against this new corpus because the run was intentionally bounded, available RAM was approximately 1.36 GiB before training, historical training overlap is unresolved, and the synthetic labels are not suitable for promoting or recalibrating those models. Existing runtime verification remains historical evidence only.

The existing chronology/autoencoder interface was inspected. The new integrity JSONL does not provide the structured employment inputs required by `ChronologyDetector.predict(start, end, claimed_years)`, so it was not misrepresented as an autoencoder benchmark. A deterministic text-rule baseline was run instead.

XGBoost and LightGBM were unavailable in the virtual environment; no dependency was installed. No GPU was verified.

## Artifacts

- Dataset preparation: `evaluation/phase14c4/scripts/prepare_development_datasets.py`
- Dataset validation: `evaluation/phase14c4/scripts/validate_development_datasets.py`
- Experiment runner: `evaluation/phase14c4/scripts/run_initial_experiments.py`
- Dataset manifest: `evaluation/phase14c4/phase14c4_development_manifest_v1.json`
- Validation report: `reports/phase14c4_dataset_validation_v1.json`
- Experiment report: `reports/core_ai_development_experiments_v1.json`
- New isolated checkpoints: `evaluation/phase14c4/checkpoints/`

## Next gate

Before training or integrating stronger models, obtain a licensed, anonymized, independently human-annotated and frozen evaluation set. Test for template shortcuts, paraphrase robustness, occupation and demographic fairness, abstention quality, evidence localization and category-specific false positives. Keep all outputs review-only and do not use them for automatic candidate rejection.
