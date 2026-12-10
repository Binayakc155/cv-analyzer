from __future__ import annotations

import re
from difflib import SequenceMatcher
from typing import Any

from .contracts import Claim, Finding


def document_signals(text: str, claims: list[Claim]) -> list[Finding]:
    findings: list[Finding] = []
    sentences = [c for c in claims if len(c.text.split()) >= 5]
    for index, left in enumerate(sentences):
        for right in sentences[index + 1:]:
            ratio = SequenceMatcher(None, left.normalized_value, right.normalized_value).ratio()
            if ratio >= 0.92 and left.normalized_value != right.normalized_value:
                findings.append(Finding("potential_inconsistency", "near_duplicate_content", "Two resume statements are nearly duplicated; this is a document-quality signal only.", "document_signal", "document_v1", "high", [left.claim_id, right.claim_id], [{"claim_id": left.claim_id, "text": left.text, "start": left.start, "end": left.end}, {"claim_id": right.claim_id, "text": right.text, "start": right.start, "end": right.end}], ["Repeated legitimate accomplishments can produce similar wording."], weak_signal=True))
                break
    words = re.findall(r"[a-z][a-z0-9+#.-]+", text.lower())
    if words:
        counts: dict[str, int] = {}
        for word in words:
            counts[word] = counts.get(word, 0) + 1
        repeated = sorted(((word, count) for word, count in counts.items() if count >= 6), key=lambda x: (-x[1], x[0]))
        if repeated:
            top = ", ".join(f"{word} ({count})" for word, count in repeated[:5])
            findings.append(Finding("potential_inconsistency", "keyword_density_signal", f"Repeated terms were observed: {top}.", "document_signal", "document_v1", "high", [], [], ["A tailored resume may naturally repeat job-relevant terms."], weak_signal=True))
    return findings


def heuristic_claim_nli(left: Claim, right: Claim) -> dict[str, Any]:
    """A transparent lexical heuristic, explicitly not a pretrained NLI model."""
    left_tokens = set(re.findall(r"[a-z][a-z0-9+#.]*", left.text.lower()))
    right_tokens = set(re.findall(r"[a-z][a-z0-9+#.]*", right.text.lower()))
    overlap = left_tokens & right_tokens
    left_neg = bool(re.search(r"\b(no|not|never|without|lack(?:ed|s)?)\b", left.text.lower()))
    right_neg = bool(re.search(r"\b(no|not|never|without|lack(?:ed|s)?)\b", right.text.lower()))
    if overlap and left_neg != right_neg:
        label = "contradiction"
    elif len(overlap) >= 2 and left_neg == right_neg:
        label = "entailment"
    else:
        label = "neutral"
    return {"label": label, "overlap_terms": sorted(overlap), "model": "lexical_heuristic_not_nli", "verified_pretrained": False}


def semantic_findings(claims: list[Claim], pairs: list[Any]) -> list[Finding]:
    by_id = {claim.claim_id: claim for claim in claims}
    findings: list[Finding] = []
    for pair in pairs:
        left = by_id[pair.left_claim_id]; right = by_id[pair.right_claim_id]
        result = heuristic_claim_nli(left, right)
        if result["label"] == "contradiction":
            findings.append(Finding("potential_inconsistency", "semantic_claim_conflict", "Claim wording contains opposing negation and shared terms; semantic review is required.", "lexical_heuristic_not_nli", "semantic_v2", "high", [left.claim_id, right.claim_id], [{"claim_id": left.claim_id, "text": left.text, "start": left.start, "end": left.end}, {"claim_id": right.claim_id, "text": right.text, "start": right.start, "end": right.end}], ["The statements may refer to different scopes, time periods or levels of experience."], weak_signal=True))
    return findings
