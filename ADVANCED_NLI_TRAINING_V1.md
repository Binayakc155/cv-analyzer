# Advanced NLI Training — Phase 14F-2

## Scope

This is an isolated research experiment for the research-only CV integrity engine. It does not change the application, `MODEL_REGISTRY.json`, original checkpoints, APIs, frontend, database or hiring workflow.

## Data and split policy

- Source: 5,760 reconstructed synthetic NLI claim pairs from Phase 14F-1.
- Augmentation: 448 synthetic records (320 train, 128 validation).
- Final challenge: 32 newly generated synthetic records (14 contradiction, 8 entailment, 10 neutral).
- Corrected validation: zero exact duplicate groups, zero cross-split family leakage, and zero challenge/development ID overlap.
- The final challenge was not used for selection or calibration.
- All labels are synthetic and are not human ground truth; the data is not evaluation-eligible for real-world claims.

## Training configuration actually executed

The locally feasible run fine-tuned the acquired local `cross-encoder/nli-MiniLM2-L6-H768` checkpoint for one CPU epoch. It used batch size 4, gradient accumulation 4, learning rate `2e-5`, maximum sequence length 128 and the preserved three-class mapping: contradiction, entailment, neutral. It completed in 504.815 seconds with a measured RSS increase of 750,981,120 bytes. The best checkpoint is stored separately at `evaluation/phase14f2/checkpoints/minilm_cv_nli/best`; the Phase 14F-1 checkpoint was not modified.

The requested broader 2–5 epoch search, PEFT/LoRA comparison and alternative-model fine-tuning were not claimed. A one-epoch CPU feasibility run was selected because available memory was approximately 4.6 GiB at inspection and CPU inference/training is expensive.

## Actual results

On the synthetic validation split, the fine-tuned model produced macro F1 1.000, contradiction precision/recall 1.000/1.000 and neutral precision/recall 1.000/1.000. On the 32-record synthetic final challenge it also produced macro F1 1.000 with contradiction precision/recall 1.000/1.000 and neutral precision/recall 1.000/1.000.

These perfect values are a warning about synthetic lexical/template shortcuts, not evidence of production quality. They must be replaced or complemented by independently human-labelled, leakage-controlled evaluation data before any quality or fairness claim.

## Reproduction

```powershell
.\.venv\Scripts\python.exe evaluation/phase14f2/scripts/build_integrity_data.py
.\.venv\Scripts\python.exe evaluation/phase14f2/scripts/validate_phase14f2_data.py
.\.venv\Scripts\python.exe evaluation/phase14f2/scripts/finetune_minilm.py --help
```

The Colab notebooks under `evaluation/phase14f2/notebooks/` are executable templates, not executed evidence. They include checksum and split checks, offline/local-path controls, validation-only selection, checkpoint export and manifest generation.

