# CV Integrity Hybrid Optimization — Phase 14F-2

## Research architecture

The research path is:

`resume text → structured claim extraction → claim normalization → compatible claim pairs → temporal/numeric reasoning → semantic NLI → evidence-preserving aggregation → review/abstention`

`evaluation/phase14f2/src/structured_reasoning.py` handles date intervals, duration arithmetic, numeric scope observations, project chronology and missing evidence. `hybrid_engine.py` preserves evidence spans, model provenance, rule findings and abstention reasons. Deterministically established arithmetic or chronology findings retain their explanations. Semantic NLI findings remain review-level unless supported by the configured policy.

The engine deliberately returns neutral review states, not genuine/fake decisions, fraud probabilities or automatic rejection signals. Every end-to-end case in the executed fictional suite required review and returned a null fraud verdict.

## Actual synthetic benchmark results

On the 32-record final challenge:

| Configuration | Macro F1 | Contradiction precision | Contradiction recall | False-positive rate |
| --- | ---: | ---: | ---: | ---: |
| Deterministic rules only | 0.6422 | 1.0000 | 0.2857 | 0.0000 |
| Fine-tuned NLI only | 1.0000 | 1.0000 | 1.0000 | 0.0000 |
| Hierarchical rules + fine-tuned NLI | 1.0000 | 1.0000 | 1.0000 | 0.0000 |

These are synthetic results only. The rule-only recall demonstrates the current retrieval/coverage bottleneck; the perfect NLI result demonstrates the need for independent hard negatives rather than a production-ready detector.

## End-to-end fictional cases

Ten fictional resume cases were processed. Offset validation passed for all cases, all cases contained claims, all cases required review, and all fraud verdicts were null. Reversed dates, duration conflicts and project chronology produced evidence-supported deterministic findings. Skill, education, technology and numeric scope cases remained potential or review states. Missing evidence remained insufficient evidence.

## Operational boundaries

- Anomaly/autoencoder signals are experimental and excluded from definitive contradiction decisions.
- Missing evidence is not contradiction.
- Overlap, freelance work, career changes and team claims require contextual review.
- This research module is not connected to application APIs and is not registered as a production model.

