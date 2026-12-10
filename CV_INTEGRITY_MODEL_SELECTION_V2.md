# CV Integrity Model Selection V2

## Actual local comparisons

The existing 5,000-record synthetic corpus was evaluated with TF-IDF logistic regression, structured random forest, histogram gradient boosting and the unified research engine. The first three reproduced perfect synthetic held-out scores; this is treated as shortcut evidence, not quality evidence. The unified engine preserved review semantics but had low recall on the synthetic challenge, which is preferable to unsupported accusation but demonstrates incompleteness.

The existing `anomaly_final_v1` chronology detector and autoencoder were loaded without modification. The autoencoder remains a weak supporting anomaly signal and is not a contradiction classifier.

## Selection decision

Keep the unified evidence-preserving engine as the research integration surface. Do not promote the synthetic classifiers or autoencoder to production. A pretrained NLI comparison, calibration, fairness assessment and model selection require approved human-labelled CV claim pairs and an eligible local or explicitly approved checkpoint.

## Resource observations

The local environment is Python 3.13.2, CPU-only with 22 logical CPUs, approximately 2.9 GB available RAM at the Phase 14E inspection, and approximately 562 GB free disk. Experiments used sequential local execution; no large download or new dependency was performed.

