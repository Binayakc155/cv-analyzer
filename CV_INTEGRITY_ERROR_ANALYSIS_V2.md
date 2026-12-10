# CV Integrity Error Analysis — Phase 14F-2

## Evidence recovered from executed experiments

The claim pipeline diagnostic on 5,760 synthetic records measured claim-text matching recall of 0.9744 and evidence-offset accuracy of 1.0000. Relevant claim-pair retrieval recall was 0.4611 on the diagnostic's synthetic gold/retrieval comparison. This makes pair retrieval and candidate pairing a more important next research bottleneck than adding another classifier.

The deterministic rules recovered only 0.2857 contradiction recall on the 32-record challenge while maintaining precision 1.0000. The semantic model recovered the synthetic challenge labels, but its perfect result is not independently credible because the data is synthetic and the augmentation exposed repeated construction patterns before the duplicate correction.

## Error classes to target next

- **Neutral versus contradiction:** claims with different subjects, scopes or time periods can look contradictory lexically.
- **Negation and aspiration:** “learning”, “familiar with” and “did not use” must not become confirmed possession or fraud findings.
- **Temporal reasoning:** legitimate concurrent employment, freelance work and part-time work require interval types and role context.
- **Numeric scope:** team versus individual achievements and incompatible units require scope-aware normalization.
- **Qualification evidence:** missing certificates or education evidence is insufficient evidence, not a contradiction.
- **Technology chronology:** release-date knowledge is external evidence and should remain a knowledge-supported review signal.
- **Retrieval:** extraction offsets are reliable in the synthetic diagnostic, but claim-pair candidate generation misses relevant pairs.

## False-positive controls

The engine keeps deterministic evidence separate from potential NLI findings, preserves alternative interpretations and emits abstention reasons. It does not call a candidate fraudulent, assign a fraud percentage, apply a ranking penalty or make a hiring decision. Independent human annotation should focus on difficult consistent cases, ambiguous claims and missing-evidence cases.

