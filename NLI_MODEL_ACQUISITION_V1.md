# NLI Model Acquisition V1

## Selected checkpoint

The isolated research workspace contains `cross-encoder/nli-MiniLM2-L6-H768`, pinned to revision `b95119ce93d3e065de6214e38cd4a97b0f2f2c6d`. It was acquired only into `evaluation/phase14f1/models/`; no application model or `MODEL_REGISTRY.json` entry was changed.

The acquisition manifest records Apache-2.0 metadata, eight allow-listed files, a total of 331,114,396 bytes and per-file SHA-256 hashes. The actual local Transformers configuration reports `RobertaForSequenceClassification`, three labels and the mapping `0=contradiction`, `1=entailment`, `2=neutral`. Offline tokenizer, model loading and CPU inference passed.

The official model card describes training on SNLI and MultiNLI and provides the three-label mapping: [cross-encoder/nli-MiniLM2-L6-H768](https://huggingface.co/cross-encoder/nli-MiniLM2-L6-H768). Other inspected candidates were [cross-encoder/nli-deberta-v3-small](https://huggingface.co/cross-encoder/nli-deberta-v3-small) and [MoritzLaurer/DeBERTa-v3-base-mnli-fever-anli](https://huggingface.co/MoritzLaurer/DeBERTa-v3-base-mnli-fever-anli). They were not downloaded.

The first bounded snapshot transfer stalled and was stopped. A resumed, independently allow-listed transfer completed the selected files. The acquisition script excludes `pytorch_model.bin`, datasets, custom code and `.cache` metadata from the verified manifest. Anonymous Hub access produced a rate-limit warning; no credentials were used.

This is a general NLI checkpoint, not a CV-integrity model. Its output is a review signal and cannot establish fraud, dishonesty, hiring probability or factual truth. A future independent CV claim-pair corpus with approved provenance and human adjudication is required.
