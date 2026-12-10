from __future__ import annotations

import sys
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "evaluation" / "phase14e"))
from src.contracts import Finding
from src.engine import AdvancedCVIntegrityEngineV2

from .nli_adapter import LocalNLIAdapter


class AdvancedCVIntegrityEngineV2Semantic(AdvancedCVIntegrityEngineV2):
    """Research-only Phase 14F semantic extension; never a fraud classifier."""

    version = "advanced_cv_integrity_engine_v2_semantic_research"

    def __init__(self, *args: Any, nli_adapter: LocalNLIAdapter, **kwargs: Any):
        super().__init__(*args, **kwargs)
        self.nli_adapter = nli_adapter

    def analyze_nli_consistency(self, claims: list[Any], pairs: list[Any]) -> tuple[list[Finding], list[dict[str, Any]]]:
        by_id = {claim.claim_id: claim for claim in claims}
        usable = [(by_id[pair.left_claim_id].text, by_id[pair.right_claim_id].text) for pair in pairs if pair.left_claim_id in by_id and pair.right_claim_id in by_id]
        outputs = self.nli_adapter.predict(usable)
        findings: list[Finding] = []
        details = []
        for pair, output in zip(pairs, outputs):
            left = by_id[pair.left_claim_id]; right = by_id[pair.right_claim_id]
            detail = {"pair_id": pair.pair_id, "left_claim_id": left.claim_id, "right_claim_id": right.claim_id, **output}
            details.append(detail)
            if output["label"] == "contradiction":
                findings.append(Finding("potential_inconsistency", "semantic_claim_conflict", "The local pretrained NLI model identified a possible contradiction between two resume claims; contextual and human review are required.", "pretrained_nli", "nli-MiniLM2-L6-H768", "high", [left.claim_id, right.claim_id], [{"claim_id": left.claim_id, "text": left.text, "start": left.start, "end": left.end}, {"claim_id": right.claim_id, "text": right.text, "start": right.start, "end": right.end}], ["NLI can confuse scope, dates, negation or unrelated claims; this is not proof of fraud."], weak_signal=True))
        return findings, details

    def analyze_resume(self, text: str, document_id: str = "research-document") -> dict[str, Any]:
        base = super().analyze_resume(text, document_id)
        claims = self.extract_claims(text)
        pairs = self.generate_claim_pairs(claims)
        nli_findings, nli_pairs = self.analyze_nli_consistency(claims, pairs)
        all_findings = [Finding(**finding) for finding in base["temporal_findings"] + base["semantic_findings"] + base["cross_section_findings"] + base["knowledge_findings"] + base["anomaly_signals"]] + nli_findings
        base["semantic_nli_findings"] = [finding.to_dict() for finding in nli_findings]
        base["semantic_nli_pairs"] = nli_pairs
        base["assessment"] = self.aggregate_findings(all_findings, claims)
        base["model_provenance"].update({"engine": self.version, "semantic_model": "cross-encoder/nli-MiniLM2-L6-H768", "pretrained_nli_verified": True, "nli_local_only": True, "nli_revision": "b95119ce93d3e065de6214e38cd4a97b0f2f2c6d"})
        return base
