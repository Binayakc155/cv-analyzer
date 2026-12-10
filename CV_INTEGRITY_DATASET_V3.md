# CV Integrity Dataset V3

Phase 14F-1 created an isolated, reconstructed development benchmark at `evaluation/phase14f1/data/datasets/cv_integrity_reconstructed_v3.jsonl` and a dedicated claim-pair view at `cv_claim_pair_nli_v1.jsonl`.

The reconstruction contains 5,760 fictional records across 16 integrity categories. Each of three template families is assigned to exactly one split: 1,920 train, 1,920 validation and 1,920 test. The relation distribution is 2,520 `contradicts`, 1,440 `consistent` and 1,800 `unknown`. The claim-pair view maps these to `contradiction`, `entailment` and `neutral` for NLI development.

Validation passed with zero exact duplicate groups, zero document-group leakage, zero claim-pair-group leakage and zero template-family cross-split leakage. Exact source claim offsets were checked for all 9,360 reconstructed claim spans. Dataset SHA-256 values are recorded in the manifests.

This is not human ground truth. Every record is synthetic, `human_label=false`, `evaluation_eligible=false`, and `review_required=true`. The benchmark is suitable for pipeline development, offset handling, leakage checks and bounded model smoke evaluation only. It must not support hiring decisions, fraud findings or production claims.

The original Phase 14C-4 corpus remains unchanged. Its historical template leakage and prior results remain separately documented; this reconstruction does not repair historical provenance.
