from __future__ import annotations

import sys
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT))

from evaluation.phase14e.src.contracts import ClaimPair, Finding
from evaluation.phase14f1.src.engine_v2 import AdvancedCVIntegrityEngineV2Semantic
from evaluation.phase14f1.src.nli_adapter import LocalNLIAdapter
from evaluation.phase14f2.src.structured_reasoning import analyze_structured_reasoning
from evaluation.phase14f4.src.claim_retrieval import ClaimPairRetriever, extract_claim_units


class FinalIntegrityResearchEngine(AdvancedCVIntegrityEngineV2Semantic):
    """Phase 14F-4 research adapter; separate from application integrity code."""

    version = "advanced_cv_integrity_engine_v2_final_research"

    def __init__(self, nli_checkpoint: Path, sbert_checkpoint: Path, knowledge_path: Path | None = None):
        super().__init__(knowledge_path=knowledge_path, nli_adapter=LocalNLIAdapter(nli_checkpoint, batch_size=4, model_name="phase14f2_minilm_finetuned", verified_pretrained=False))
        self.retriever = ClaimPairRetriever(sbert_checkpoint, max_pairs=40)
        self.last_retrieval: dict[str, Any] = {"method": "hybrid", "candidate_pairs": 0}

    def extract_claims(self, text: str):
        return extract_claim_units(text)

    def generate_claim_pairs(self, claims):
        retrieved = self.retriever.retrieve(claims, method="hybrid")
        self.last_retrieval = {"method": "hybrid_structured_lexical_sbert_union", "candidate_pairs": len(retrieved), "cross_section_pairs": sum(pair.cross_section for pair in retrieved), "reasons": sorted({pair.reason for pair in retrieved})}
        return [ClaimPair(f"final_pair:{index:04d}", claims[pair.left_index].claim_id, claims[pair.right_index].claim_id, "candidate", pair.reason) for index, pair in enumerate(retrieved)]

    def analyze_resume(self, text: str, document_id: str = "research-document") -> dict[str, Any]:
        result = super().analyze_resume(text, document_id)
        claims = self.extract_claims(text)
        structured_findings, observations = analyze_structured_reasoning(text)
        existing = [Finding(**item) for item in result["temporal_findings"] + result["semantic_findings"] + result["cross_section_findings"] + result["knowledge_findings"] + result["anomaly_signals"] + result.get("semantic_nli_findings", [])]
        combined = existing + structured_findings
        result["structured_reasoning_findings"] = [finding.to_dict() for finding in structured_findings]
        result["structured_reasoning_observations"] = observations
        result["assessment"] = self.aggregate_findings(combined, claims)
        result["retrieval_provenance"] = self.last_retrieval
        result["model_provenance"].update({"engine": self.version, "claim_pair_retrieval": "structured_lexical_sbert_union", "semantic_checkpoint": "models/matching_sbert_v1/frozen_encoder", "nli_checkpoint": "evaluation/phase14f2/checkpoints/minilm_cv_nli/best", "application_integration": False})
        return result

    def release(self) -> None:
        self.retriever.release()
        self.nli_adapter.release()
