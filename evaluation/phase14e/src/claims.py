from __future__ import annotations

import re
from itertools import combinations
from typing import Any

from .contracts import Claim, ClaimPair

SENTENCE_RE = re.compile(r"[^.!?\n]+(?:[.!?]|$)")
DATE_RANGE_RE = re.compile(r"\b(?P<start>(?:19|20)\d{2})\s*(?:-|to|–|—)\s*(?P<end>(?:19|20)\d{2}|present|current)\b", re.I)
YEARS_RE = re.compile(r"\b(?P<years>\d+(?:\.\d+)?)\s+years?\b", re.I)
TECH_RE = re.compile(r"\b(?P<tech>Python|Java|Kubernetes|React|TensorFlow|PyTorch|SQL)(?:\s+v?(?P<version>\d+(?:\.\d+)?))?\b", re.I)
ORG_RE = re.compile(r"\b(?:at|with|for)\s+(?P<org>[A-Z][\w&.-]*(?:\s+[A-Z][\w&.-]*){0,3})")
NEGATION_RE = re.compile(r"\b(?:no|not|never|without|lack(?:ed|s)?|did not|does not)\b", re.I)
ASPIRATION_RE = re.compile(r"\b(?:interested in|learning|aspire(?:s|d)? to|would like to|familiarizing myself with)\b", re.I)


def _section(text: str, start: int) -> str:
    prefix = text[:start].splitlines()
    for line in reversed(prefix[-4:]):
        cleaned = line.strip().lower().rstrip(":")
        if cleaned and len(cleaned) <= 50 and not any(ch.isdigit() for ch in cleaned):
            return cleaned.replace(" ", "_")
    return "unlabelled"


def _interval(match: re.Match[str]) -> dict[str, Any]:
    start = int(match.group("start"))
    end_raw = match.group("end").lower()
    end = None if end_raw in {"present", "current"} else int(end_raw)
    return {"start_year": start, "end_year": end, "start": match.start(), "end": match.end()}


def extract_claims(text: str) -> list[Claim]:
    """Extract conservative sentence-level claims with exact source offsets.

    This is intentionally not a replacement for the production NER pipeline. It
    is a research adapter that never invents relationships absent from the text.
    """
    claims: list[Claim] = []
    for index, match in enumerate(SENTENCE_RE.finditer(text)):
        raw = match.group(0)
        stripped = raw.strip()
        if not stripped:
            continue
        start = match.start() + len(raw) - len(raw.lstrip())
        end = start + len(stripped)
        interval_match = DATE_RANGE_RE.search(stripped)
        interval = _interval(interval_match) if interval_match else None
        years_match = YEARS_RE.search(stripped)
        tech_match = TECH_RE.search(stripped)
        org_match = ORG_RE.search(stripped)
        subject = (org_match.group("org") if org_match else "document_claim").strip()
        predicate = "technology_claim" if tech_match else "statement"
        if interval:
            predicate = "employment_or_project_interval"
        elif years_match:
            predicate = "duration_claim"
        if NEGATION_RE.search(stripped):
            predicate = "negated_" + predicate
        elif ASPIRATION_RE.search(stripped):
            predicate = "aspirational_" + predicate
        object_value = tech_match.group(0) if tech_match else None
        uncertainty = "high" if interval is None and predicate == "statement" else "medium"
        claims.append(Claim(
            claim_id=f"claim:{index:04d}", text=stripped,
            normalized_value=" ".join(stripped.lower().split()), subject=subject,
            predicate=predicate, object_value=object_value, interval=interval,
            section=_section(text, start), start=start, end=end, uncertainty=uncertainty,
        ))
    return claims


def _tokens(value: str) -> set[str]:
    return {t for t in re.findall(r"[a-z][a-z0-9+#.-]{2,}", value.lower()) if t not in {"the", "and", "with", "from", "this", "that"}}


def generate_claim_pairs(claims: list[Claim], max_pairs: int = 500) -> list[ClaimPair]:
    pairs: list[ClaimPair] = []
    for left, right in combinations(claims, 2):
        if left.section == right.section and left.predicate == right.predicate == "statement":
            continue
        overlap = _tokens(left.text) & _tokens(right.text)
        same_object = left.object_value and right.object_value and left.object_value.lower() == right.object_value.lower()
        related = bool(overlap) or bool(same_object) or left.predicate != "statement" or right.predicate != "statement"
        if not related:
            continue
        reason = "shared_entity_or_terms" if overlap or same_object else "structured_claim_types"
        pairs.append(ClaimPair(f"pair:{len(pairs):04d}", left.claim_id, right.claim_id, "candidate", reason))
        if len(pairs) >= max_pairs:
            break
    return pairs


def claim_evidence(claim: Claim) -> dict[str, Any]:
    return {"claim_id": claim.claim_id, "text": claim.text, "start": claim.start, "end": claim.end, "section": claim.section}

