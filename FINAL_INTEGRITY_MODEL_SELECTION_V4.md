# Final Integrity Model Selection V4

## Decision status

The research selection is a hybrid claim-pair retrieval strategy plus the isolated fine-tuned MiniLM semantic component and structured temporal/scope rules. It remains research-only and is not connected to application APIs.

## Retrieval evidence

The selection comparison used a bounded common synthetic subset: 400 validation records for selection and a separate 400-record test subset for diagnostics. Hybrid retrieval selected on validation using Recall@5, then Precision@5, then candidate count:

- Validation: Recall@5 `0.8571`, Precision@5 `0.5714`, mean candidates `3.5714`, unrelated-pair rate `0.4176`.
- Test: Recall@5 `0.1000`, Precision@5 `0.0333`, mean candidates `3.0000`, unrelated-pair rate `0.9667`.

The validation target of `0.85` was reached, but the test result demonstrates synthetic-template sensitivity and prevents a claim of robust retrieval. The previous Phase 14F-2 Recall@5 diagnostic of `0.4611` is historical and not directly comparable because the extractor, mapping and subset differ.

## Complete-CV verification

The final offline engine processed 16 frozen fictional complete-CV records locally on CPU. Strict evidence-supported contradiction precision was `1.0000`, recall `0.3333`, and false-positive rate `0.0000`. The broader review signal had precision `0.2500` and recall `1.0000`; all records required review. Mean document time was `2.0349` seconds and observed RSS delta was `430,350,336` bytes.

These measurements do not establish real-world performance. Claim extraction had offset accuracy `1.0000` on the synthetic challenge, but no independent human span annotations were available, so claim precision and recall remain unknown.

## Safety interpretation

The engine emits potential inconsistencies and evidence for human verification. It never emits a fraud verdict, does not accuse a candidate, and must not be used as an automatic rejection or ranking penalty.

