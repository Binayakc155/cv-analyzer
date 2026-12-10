# Independent evaluator instructions

1. Use only anonymized documents with approved consent, license and retention
   records. Do not copy names, contact details or unrelated personal data into
   annotation notes.
2. Read the resume and job description independently before viewing model
   output. Record evidence spans and uncertainty first; inspect model output
   only after the independent label is saved.
3. Use `insufficient_evidence` or `uncertain` when the document does not support
   a conclusion. Missing resume evidence does not establish that a candidate
   lacks a skill or qualification.
4. For integrity work, label contradictions, consistent overlaps and neutral
   claims separately. An inconsistency is a review observation, never proof of
   fraud or dishonesty. Keep `fraud_verdict=null`.
5. For screening, annotate requirements, evidence and relevance separately.
   Do not label hiring probability, suitability as a person or automatic
   rejection.
6. For ranking, use pairwise or listwise relevance only where evidence is
   sufficient. Allow indistinguishable and insufficient-evidence outcomes.
7. Every evidence span must use offsets from the anonymized source. Validate
   offsets before export and keep source text out of aggregate reports.
8. Two independent annotators should label each record. Disagreements go to a
   blinded adjudicator using the procedure in `DISAGREEMENT_ADJUDICATION_V1.md`.
