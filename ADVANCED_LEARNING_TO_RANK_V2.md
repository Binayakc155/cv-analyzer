# Advanced Learning-to-Rank V2

## Implemented research comparisons

Phase 14F-3 used group-aware train/validation/test handling over the 4,615-row
clean synthetic copy. It evaluated fixed weighted fusion, pointwise logistic,
random forest, histogram gradient boosting, an MLP fusion model and the local
RankNet probe. Pairwise preference construction used training groups only;
2,554 preference pairs were recorded. XGBoost and LightGBM were not installed
and are explicitly blocked rather than substituted.

On the synthetic test copy, the strongest classification diagnostic was
histogram gradient boosting (macro-F1 0.9751, false-positive rate 0.0447).
Random forest reached macro-F1 0.9677 and pointwise logistic 0.9611. Ranking
was much less differentiated: random forest NDCG@5 0.8395, histogram gradient
boosting 0.8387, pointwise logistic 0.8381 and RankNet NDCG@10 0.8256.

The existing neural ranking probe remains conservative: unresolved evidence
keeps outputs in `evidence_review` and does not invent rank positions. The
Phase 14F-3 fictional end-to-end run therefore reports a research ordering but
keeps all ten cases in `evidence_review` and `candidate_rejection=false`.

## Selection gate

No ranker is selected for application use. A future selection requires an
independent human-labelled test set, pairwise/listwise annotation quality,
hard-negative robustness, missing-evidence abstention, calibration, subgroup
review and an explanation audit. Experimental ranking scores must remain
separate from weighted match scores and must never be described as hiring
probabilities.
