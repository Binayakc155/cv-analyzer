# Screening Architecture V2

```text
resume/job rows
  -> contracts + structured views
  -> local retrieval (TF-IDF now; SBERT optional and offline)
  -> evidence-aware feature groups
  -> null-aware weighted fusion / future learned fusion
  -> grouped ranking and abstention
  -> explanation packet with provenance and human review
```

The isolated implementation maps to:

| Layer | Module | Phase 14D status |
|---|---|---|
| Contracts | `src/phase14d/contracts.py` | Implemented and tested |
| Structured features | `features.py` | Implemented for available development fields |
| Retrieval | `retrieval.py` | TF-IDF implemented; SBERT local-only adapter blocked/not run |
| Fusion | `fusion.py` | Null-aware weighted fusion implemented |
| Ranking | `ranking.py` | Group metrics and review-preserving ranking implemented |
| Calibration | `calibration.py` | Validation-only threshold helper implemented |
| Training | `training.py` and experiment script | Isolated checkpoints created |
| Explainability | `engine.py::explain_result` | Evidence/provenance explanation implemented |

No integrity/anomaly signal is used as a ranking penalty. No candidate is
automatically rejected.

