from __future__ import annotations

from typing import Any
import re

from evaluation.phase14f1.src.engine_v2 import AdvancedCVIntegrityEngineV2Semantic

from .structured_reasoning import analyze_structured_reasoning


class AdvancedCVIntegrityEngineV2Optimized(AdvancedCVIntegrityEngineV2Semantic):
    """Research-only hierarchical rules + NLI integrity engine."""

    version = "advanced_cv_integrity_engine_v2_hybrid_research"

    def extract_claims(self, text: str):
        claims = super().extract_claims(text)
        if len(claims) >= 2 or not re.search(r"\b(?:but|while|although)\b|;", text, re.I):
            return claims
        from evaluation.phase14e.src.contracts import Claim
        enhanced = []; index = 0
        for segment in re.finditer(r"[^.;]+", text):
            segment_text = segment.group(0)
            cursor = 0
            for connector in list(re.finditer(r"\b(?:but|while|although)\b", segment_text, re.I)) + [None]:
                end_cursor = connector.start() if connector else len(segment_text)
                raw = segment_text[cursor:end_cursor].strip(" ,")
                if len(raw.split()) >= 4:
                    start = text.find(raw, segment.start() + cursor, segment.start() + end_cursor); end = start + len(raw)
                    enhanced.append(Claim(f"enhanced_claim:{index:04d}", raw, " ".join(raw.lower().split()), "document_claim", "statement", None, None, "unlabelled", start, end, "high")); index += 1
                if connector:
                    cursor = connector.end()
        return enhanced or claims

    def generate_claim_pairs(self, claims):
        pairs = super().generate_claim_pairs(claims)
        known = {(pair.left_claim_id, pair.right_claim_id) for pair in pairs}
        from itertools import combinations
        from evaluation.phase14e.src.contracts import ClaimPair
        for left, right in combinations(claims, 2):
            if (left.claim_id, right.claim_id) in known:
                continue
            left_tokens = set(re.findall(r"[a-z][a-z0-9+#.-]{2,}", left.text.lower())); right_tokens = set(re.findall(r"[a-z][a-z0-9+#.-]{2,}", right.text.lower())); left_numbers = set(re.findall(r"\b(?:19|20)\d{2}\b", left.text)); right_numbers = set(re.findall(r"\b(?:19|20)\d{2}\b", right.text))
            if len(left_tokens & right_tokens) >= 1 or left_numbers & right_numbers or bool(re.search(r"\b(no|not|never|without|denies)\b", left.text + " " + right.text, re.I)):
                pairs.append(ClaimPair(f"enhanced_pair:{len(pairs):04d}", left.claim_id, right.claim_id, "candidate", "enhanced_clause_retrieval"))
        return pairs

    def analyze_resume(self, text: str, document_id: str = "research-document") -> dict[str, Any]:
        result = super().analyze_resume(text, document_id)
        structured_findings, observations = analyze_structured_reasoning(text)
        claims = self.extract_claims(text)
        from evaluation.phase14e.src.contracts import Finding
        all_findings = [Finding(**finding) for finding in result["temporal_findings"] + result["semantic_findings"] + result["cross_section_findings"] + result["knowledge_findings"] + result["anomaly_signals"] + result.get("semantic_nli_findings", [])] + structured_findings
        result["structured_reasoning_findings"] = [finding.to_dict() for finding in structured_findings]
        result["structured_reasoning_observations"] = observations
        result["assessment"] = self.aggregate_findings(all_findings, claims)
        result["model_provenance"].update({"engine": self.version, "structured_reasoning": "structured_reasoning_v3", "hybrid_aggregation": "strong deterministic evidence takes precedence; NLI remains potential review evidence", "application_integration": False})
        return result
