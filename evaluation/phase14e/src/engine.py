from __future__ import annotations

import importlib.util
import time
from pathlib import Path
from typing import Any

from .claims import extract_claims, generate_claim_pairs
from .contracts import Finding
from .knowledge import load_knowledge
from .anomaly import load_existing_chronology_detector
from .signals import document_signals, semantic_findings
from .temporal import analyze_temporal_consistency


class AdvancedCVIntegrityEngineV2:
    """Unified, research-only integrity assessment with neutral review outcomes."""

    version = "advanced_cv_integrity_engine_v2"

    def __init__(self, knowledge_path: Path | None = None, anomaly_model_dir: Path | None = None):
        self.knowledge = load_knowledge(knowledge_path) if knowledge_path and knowledge_path.exists() else {}
        self.anomaly_model_dir = anomaly_model_dir
        self._detector = None

    def extract_claims(self, text: str):
        return extract_claims(text)

    def normalize_claims(self, claims):
        return [claim.to_dict() for claim in claims]

    def generate_claim_pairs(self, claims):
        return generate_claim_pairs(claims)

    def analyze_temporal_consistency(self, text, claims):
        return analyze_temporal_consistency(text, claims, self.knowledge)

    def analyze_semantic_consistency(self, claims, pairs):
        return semantic_findings(claims, pairs)

    def analyze_cross_section_consistency(self, claims, pairs):
        # Cross-section reasoning currently reuses the conservative lexical layer;
        # no unsupported transformer NLI claim is made.
        findings = [finding for finding in semantic_findings(claims, pairs) if len(finding.claim_ids) == 2]
        for left in claims:
            for right in claims:
                if left.claim_id >= right.claim_id or left.object_value is None or right.object_value is None:
                    continue
                if left.object_value.lower() != right.object_value.lower():
                    continue
                left_neg = left.predicate.startswith("negated_") or "no " in left.text.lower() or "never " in left.text.lower()
                right_neg = right.predicate.startswith("negated_") or "no " in right.text.lower() or "never " in right.text.lower()
                if left_neg != right_neg:
                    findings.append(Finding("potential_inconsistency", "skill_or_claim_scope_conflict", "The same entity is described with conflicting possession or scope wording across claims.", "cross_section_rule", "cross_section_v2", "medium", [left.claim_id, right.claim_id], [{"claim_id": left.claim_id, "text": left.text, "start": left.start, "end": left.end}, {"claim_id": right.claim_id, "text": right.text, "start": right.start, "end": right.end}], ["The claims may refer to different periods or levels of experience."], weak_signal=True))
        lowered = " ".join(claim.text.lower() for claim in claims)
        missing_credential_detail = bool(__import__("re").search(r"\bno\s+(?:issuer|date|credential)|without\s+(?:an\s+)?(?:issuer|date|credential)", lowered))
        if "certification" in lowered and missing_credential_detail:
            findings.append(Finding("insufficient_evidence", "missing_credential_evidence", "A certification is mentioned without enough issuer, date or credential evidence for verification.", "evidence_completeness_rule", "cross_section_v2", "high", [], [], ["The credential may be valid but cannot be checked from this text."], abstention_reason="missing issuer/date/credential details"))
        if any(term in lowered for term in ("interested in learning", "as needed", "supported migration")):
            findings.append(Finding("insufficient_evidence", "ambiguous_claim_scope", "The wording does not establish the claimed level of responsibility or possession.", "evidence_completeness_rule", "cross_section_v2", "high", [], [], ["Request supporting evidence or clarification."], abstention_reason="ambiguous or aspirational wording"))
        degree_terms = {term for term in ("bsc", "bachelor", "msc", "master", "mba", "phd") if term in lowered}
        if len(degree_terms) >= 2 and any(year in lowered for year in ("2018", "2019", "2020", "2021", "2022")):
            findings.append(Finding("potential_inconsistency", "qualification_claim_conflict", "Multiple qualification levels appear in the same education context and require document review.", "cross_section_rule", "cross_section_v2", "medium", [], [], ["Separate degrees may be legitimate; institution and completion dates must be checked."], weak_signal=True))
        return findings

    def analyze_knowledge_consistency(self, text, claims):
        return [finding for finding in analyze_temporal_consistency(text, claims, self.knowledge) if finding.category == "technology_release_timeline"]

    def analyze_anomaly_signals(self, text, claims):
        return document_signals(text, claims)

    def analyze_existing_autoencoder(self, claims):
        if not self.anomaly_model_dir:
            return {"status": "not_configured", "records": 0, "signals": []}
        try:
            if self._detector is None:
                self._detector = load_existing_chronology_detector(self.anomaly_model_dir)
            outputs = []
            for claim in claims:
                if not claim.interval:
                    continue
                years_match = __import__("re").search(r"\b(\d+(?:\.\d+)?)\s+years?\b", claim.text, __import__("re").I)
                if not years_match:
                    continue
                end = claim.interval.get("end_year")
                if end is None:
                    end = 2026
                output = self._detector.predict(claim.interval.get("start_year"), end, float(years_match.group(1)))
                output["claim_id"] = claim.claim_id
                outputs.append(output)
            return {"status": "executed", "records": len(outputs), "signals": outputs, "model": "anomaly_final_v1", "experimental_only": True}
        except Exception as exc:
            return {"status": "error", "records": 0, "signals": [], "error": str(exc), "model": "anomaly_final_v1", "experimental_only": True}

    def aggregate_findings(self, findings: list[Finding], claims: list[Any]) -> dict[str, Any]:
        strong = [finding for finding in findings if finding.outcome == "evidence_supported_contradiction"]
        potential = [finding for finding in findings if finding.outcome == "potential_inconsistency"]
        insufficient = [finding for finding in findings if finding.outcome == "insufficient_evidence"]
        weak = [finding for finding in findings if finding.weak_signal]
        if strong:
            status = "evidence_supported_contradiction"
        elif potential or weak:
            status = "potential_inconsistency"
        elif insufficient:
            status = "insufficient_evidence"
        else:
            status = "no_contradiction_detected"
        return {"status": status, "evidence_supported_contradictions": [f.to_dict() for f in strong], "potential_inconsistencies": [f.to_dict() for f in potential], "weak_supporting_signals": [f.to_dict() for f in weak], "insufficient_evidence": [f.to_dict() for f in insufficient], "review_required": True, "abstention_reasons": ["Text-only research inference cannot verify external facts or intent.", "Ambiguous, missing or scope-limited claims require human review."], "claim_count": len(claims)}

    def explain_findings(self, aggregate):
        return aggregate

    def analyze_resume(self, text: str, document_id: str = "research-document") -> dict[str, Any]:
        started = time.perf_counter()
        claims = self.extract_claims(text)
        pairs = self.generate_claim_pairs(claims)
        temporal = self.analyze_temporal_consistency(text, claims)
        semantic = self.analyze_semantic_consistency(claims, pairs)
        cross_section = self.analyze_cross_section_consistency(claims, pairs)
        knowledge = self.analyze_knowledge_consistency(text, claims)
        anomaly = self.analyze_anomaly_signals(text, claims)
        autoencoder = self.analyze_existing_autoencoder(claims)
        all_findings = temporal + semantic + cross_section + knowledge + anomaly
        aggregate = self.aggregate_findings(all_findings, claims)
        return {"document_id": document_id, "claims": [claim.to_dict() for claim in claims], "claim_pairs": [pair.to_dict() for pair in pairs], "temporal_findings": [f.to_dict() for f in temporal], "semantic_findings": [f.to_dict() for f in semantic], "cross_section_findings": [f.to_dict() for f in cross_section], "knowledge_findings": [f.to_dict() for f in knowledge], "anomaly_signals": [f.to_dict() for f in anomaly], "experimental_autoencoder": autoencoder, "assessment": aggregate, "model_provenance": {"engine": self.version, "semantic_model": "lexical_heuristic_not_nli", "pretrained_nli_verified": False, "existing_anomaly_model_reused": autoencoder.get("status") == "executed", "device": "cpu", "knowledge_reference_version": "cv_integrity_knowledge_v1"}, "rule_version": "temporal_v2/document_v1/semantic_v2", "review_required": True, "fraud_verdict": None, "inference_seconds": round(time.perf_counter() - started, 6)}
