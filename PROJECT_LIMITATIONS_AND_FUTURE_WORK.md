# Project Limitations and Future Work

## Evidence limitations

- Available training and comparison data are synthetic development data and are not human ground truth.
- Phase 14G independent evaluation remains blocked because no eligible consented, anonymized, human-labelled frozen benchmark is available.
- The exact historical training environment and some upstream licensing evidence remain incomplete.

## CV screening limitations

- Experience, education, certification and project relevance are not fully populated in every runtime path; unavailable components remain null.
- Keyword overlap, negation, aspiration, transferable skills and ambiguous claims can still produce review-required disagreement.
- Ranking and score outputs are experimental relevance signals, not calibrated hiring probabilities.

## Integrity limitations

- Current application-facing anomaly detection is conservative chronology validation plus an experimental autoencoder.
- Phase 14F research added claim retrieval and NLI reasoning, but the frozen synthetic challenge showed strict contradiction recall of 0.3333.
- False positives are possible for legitimate overlaps, career changes, different time scopes and unusual but consistent careers.
- Missing evidence, uncertain claims and anomalies do not prove fraud, dishonesty or misrepresentation.
- External credential/employment verification is not implemented.

## Engineering and deployment limitations

- CPU inference is resource-heavy; representative local cold timings include approximately 5.84 seconds for hybrid matching, 5.62 seconds for ranking, 3.77 seconds for skill gap and 15.62 seconds for experimental screening.
- Some serialized scikit-learn artifacts emit version warnings because they were created with scikit-learn 1.6.1 and loaded with 1.8.0.
- Antivirus scanning, stronger parser sandboxing, OCR, background job queues, distributed capacity and operational monitoring are not production-complete.
- Browser evidence is Chromium-only local evidence; no penetration, load, real-device or deployment certification is claimed.

## Responsible-AI limitations

No automatic rejection, fraud verdict, hiring probability, integrity ranking penalty or competence certification is implemented. Human review and candidate verification remain mandatory.

## Future work

1. Obtain source, consent, privacy and license approval for independent data.
2. Collect independent human annotations with duplicate/leakage controls and adjudication.
3. Freeze screening and integrity test sets before further tuning.
4. Evaluate recall, abstention, false-positive rate, ranking quality, calibration and subgroup fairness.
5. Improve evidence-grounded experience/education/project reasoning and integrity retrieval.
6. Add external verification only with explicit legal, privacy and consent controls.
7. Reassess model promotion only after independent evidence and safe operational testing.
