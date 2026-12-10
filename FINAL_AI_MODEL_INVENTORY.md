# Final AI Model Inventory

## Inventory status

The local transfer contains 71 verified files totaling 2,808,658,752 bytes. The original transfer report records size and SHA-256 equality for every copied file. `MODEL_REGISTRY.json` remains unchanged by Phase 14H-2 and this final acceptance.

## Default application candidate prototypes

These are the selected local application components verified in the 13/13 offline runtime report. They are research prototypes and do not imply production qualification.

| Capability | Runtime component | Main artifact/interface | Status |
| --- | --- | --- | --- |
| Parsing and NER | PyPDF/python-docx/TXT plus constrained BERT NER, Viterbi and regex | `models/ner_pipeline_v1/pipeline.py`, `models/ner_bert_v1/best_model` | Offline inference passed; review required |
| Skill extraction | Taxonomy, contextual extraction and possession rules | `models/skill_engine_v1`, `skill_context_v1`, `skill_possession_v1`, `skill_normalizer_v1` | Offline inference passed; prototype limitations |
| Matching | Original/contextual BERT plus Sentence-BERT representations | `models/matching_bert_v1`, `matching_context_v1`, `matching_sbert_v1` | Offline inference passed; bounded scores |
| Requirement classification | Rule classifier and JD BERT classifier | `models/jd_requirements_v1` | Offline inference passed |
| Match scoring | Weighted feature fusion | `models/matching_score_v1/scoring.py` | Offline inference passed; null-aware |
| Retrieval/ranking | Fine-tuned SBERT/FAISS and pointwise neural ranking | `models/matching_sbert_v1`, `models/ranking_engine_v1` | Offline inference passed; review-scoped |
| Inconsistency | Rule validation with experimental autoencoder | `models/anomaly_final_v1` | Offline inference passed; signals only |
| Recommendations | 25% weighted skill and 75% rescaled frozen SBERT fusion | `models/recommendation_final_v1` | Offline inference passed; candidate-private |
| Skill gap | Contextual BERT possession/requirement classifiers | `models/skill_gap_v1`, `models/skill_gap_v2` | Offline inference passed; `qualified=false` |
| Learning | Curated prerequisite knowledge graph | `models/skill_development_v1/roadmap.py` | Deterministic local workflow passed |

## Experimental Phase 14H components

| Component | Role | Evidence | Qualification |
| --- | --- | --- | --- |
| TF-IDF cosine retrieval | Primary lexical research retrieval | Phase 14F-4/14H-1 manifests | `production_qualified=false` |
| Frozen/fine-tuned SBERT and FAISS | Semantic fallback/retrieval | Local frozen manifest | `production_qualified=false` |
| Histogram Gradient Boosting | Screening feature fusion | `evaluation/phase14f3/checkpoints/histogram_gradient_boosting_v1.joblib` | Synthetic validation only |
| Random Forest | Grouped candidate ranking | `evaluation/phase14f3/checkpoints/random_forest_v1.joblib` | Synthetic validation only |
| Fine-tuned MiniLM NLI | Claim-pair semantic integrity signal | `evaluation/phase14f2/checkpoints/minilm_cv_nli/best` | Synthetic challenge only |

All experimental loading is local-only, lazy, CPU-compatible, bounded and gated by disabled-by-default server flags. It preserves review-required responses and does not produce a fraud verdict.

## Research-only alternatives

The historical registry lists autoencoder, Logistic Regression, SVM, Random Forest, Decision Tree, XGBoost, Isolation Forest, Ridge Regression, CRF, BiLSTM-CRF, Siamese BiLSTM, LightGBM LambdaMART and Histogram Gradient Boosting alternatives. Their presence does not mean they are active runtime models or validated for real-world use.

## Evidence and limitations

Exact hashes, package versions, output contracts, synthetic metrics and warnings are recorded in `MODEL_REGISTRY.json`, `reports/model_runtime_verification_v1.json`, `reports/model_transfer_verification_20261208.json`, `reports/core_ai_research_model_manifest_v1.json` and `evaluation/phase14g/manifests/frozen_model_manifest_v1.json`. Independent human labels, real-world calibration and production qualification remain unavailable.
