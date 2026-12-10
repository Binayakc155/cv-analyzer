from __future__ import annotations

import re
from typing import Any

from .claims import claim_evidence
from .contracts import Claim, Finding

DATE_RANGE_RE = re.compile(r"\b(?P<start>(?:19|20)\d{2})\s*(?:-|to|–|—)\s*(?P<end>(?:19|20)\d{2}|present|current)\b", re.I)
YEARS_RE = re.compile(r"\b(?P<years>\d+(?:\.\d+)?)\s+years?\b", re.I)
TECH_VERSION_RE = re.compile(r"\b(?P<tech>Python|Java|Kubernetes|React|TensorFlow|PyTorch)\s+v?(?P<version>\d+(?:\.\d+)?)\b.*?\b(?P<year>(?:19|20)\d{2})\b", re.I)


def _year(value: str, reference_year: int) -> int:
    return reference_year if value.lower() in {"present", "current"} else int(value)


def analyze_temporal_consistency(text: str, claims: list[Claim], knowledge: dict[str, Any] | None = None, reference_year: int = 2026) -> list[Finding]:
    findings: list[Finding] = []
    ranges: list[tuple[int, int, int, int, Claim]] = []
    for claim in claims:
        match = DATE_RANGE_RE.search(claim.text)
        if not match:
            continue
        start = int(match.group("start")); end = _year(match.group("end"), reference_year)
        ranges.append((start, end, claim.start + match.start(), claim.start + match.end(), claim))
        if end < start:
            findings.append(Finding("evidence_supported_contradiction", "reversed_dates", "The stated end year precedes the stated start year.", "deterministic_temporal_rule", "temporal_v2", "low", [claim.claim_id], [claim_evidence(claim)], ["The year may be a transcription error; verify the original document."]))
        duration = YEARS_RE.search(claim.text)
        if duration and end >= start:
            claimed = float(duration.group("years")); calculated = float(end - start)
            if abs(claimed - calculated) > 1e-6:
                findings.append(Finding("potential_inconsistency", "duration_discrepancy", f"The claimed duration ({claimed:g} years) differs from the year-only interval ({calculated:g} years).", "deterministic_temporal_rule", "temporal_v2", "medium", [claim.claim_id], [claim_evidence(claim)], ["Month-level dates or concurrent work may explain the difference."]))
    for index, left in enumerate(ranges):
        for right in ranges[index + 1:]:
            if left[1] < right[0] or right[1] < left[0]:
                continue
            combined = (left[4].text + " " + right[4].text).lower()
            if any(term in combined for term in ("volunteer", "part-time", "freelance", "weekend", "consult")):
                findings.append(Finding("potential_inconsistency", "legitimate_overlap_for_review", "Employment intervals overlap, but the text contains part-time, volunteer, freelance or similar context.", "deterministic_temporal_rule", "temporal_v2", "medium", [left[4].claim_id, right[4].claim_id], [claim_evidence(left[4]), claim_evidence(right[4])], ["Concurrent full-time roles cannot be resolved from text alone."], weak_signal=True))
            else:
                findings.append(Finding("potential_inconsistency", "overlapping_intervals", "Employment-related intervals overlap and require context review.", "deterministic_temporal_rule", "temporal_v2", "high", [left[4].claim_id, right[4].claim_id], [claim_evidence(left[4]), claim_evidence(right[4])], ["Concurrent roles can be legitimate; no deception conclusion is made."]))
    for claim in claims:
        match = TECH_VERSION_RE.search(claim.text)
        if not match or not knowledge:
            continue
        key = f"{match.group('tech').lower()} {match.group('version')}"
        release = knowledge.get(key)
        if release and int(match.group("year")) < int(release["release_year"]):
            findings.append(Finding("potential_inconsistency", "technology_release_timeline", f"The claim places {key} before the recorded public release year {release['release_year']}.", "knowledge_reference_rule", "knowledge_v1", "medium", [claim.claim_id], [claim_evidence(claim)], ["Preview, beta, internal or later-corrected dates may explain the claim."], weak_signal=True))
    return findings
