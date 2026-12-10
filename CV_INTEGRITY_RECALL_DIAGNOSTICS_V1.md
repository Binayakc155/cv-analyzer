# CV Integrity Recall Diagnostics V1

The prior Phase 14E unified engine reported synthetic held-out contradiction recall of 0.0776699029. A fresh read-only diagnostic on the original Phase 14C-4 validation/test records (1,480 records, 654 contradiction records) measured 53 detected contradictions and recall 0.0810397554. The anomaly model was disabled so the diagnosis isolates the claim/rule pipeline.

The 601 missed contradiction records were grouped by observed failure stage:

- `claim_pair_retrieval_failure`: 291
- `temporal_or_knowledge_reasoning_gap`: 121
- `other`: 189, including cases that produced only a potential review signal rather than the engine's strong contradiction outcome.

The largest category-level gaps were certification inconsistency, education inconsistency and project timeline contradiction because the conservative claim extractor did not generate usable related pairs. Reversed dates and employment duration cases reached temporal processing but were not converted into strong contradiction findings. Conflicting experience and skill possession cases often stopped at weak/potential signals.

These counts are synthetic diagnostics, not real-world error rates. The primary research actions are improved claim pairing, explicit temporal/numeric reasoning, category-aware semantic pairs, calibrated abstention and human-labelled evaluation. No automatic rejection or fraud classification is introduced.
