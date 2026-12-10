# CV Integrity Architecture V2

```text
CV text -> claim extraction -> normalization -> filtered claim pairs
        -> temporal rules ------------------------------┐
        -> lexical semantic review adapter -------------┤
        -> cross-section evidence rules -----------------┤
        -> knowledge reference -------------------------┤ -> hybrid review assessment
        -> document/duplicate signals ------------------┤       -> evidence + abstention
        -> existing chronology autoencoder (weak) -------┘
```

The implementation lives only under `evaluation/phase14e/`. It does not alter FastAPI, database, frontend, `MODEL_REGISTRY.json`, or original checkpoints. The unchanged `ner_pipeline_v1`/`ner_bert_v1` path is available through a local-only adapter probe; research claim extraction remains conservative because NER alone does not establish employment or education relationships.

## Outcome policy

The engine emits `evidence_supported_contradiction`, `potential_inconsistency`, `no_contradiction_detected`, or `insufficient_evidence`. It always sets `review_required=true`; weak signals cannot independently create a definitive contradiction. A result is never a fraud probability, hiring score, or automatic rejection.

## Deviations

The architecture specifies pretrained claim-pair NLI, but no eligible local NLI checkpoint or acquired transfer corpus exists. That module is blocked and represented by a clearly named lexical adapter only. Existing NER was probed offline but is not allowed to infer relationships by itself. External background verification and document authenticity claims are intentionally not implemented.
