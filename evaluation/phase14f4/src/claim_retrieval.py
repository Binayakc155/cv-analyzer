from __future__ import annotations

import itertools
import re
import time
from dataclasses import dataclass
from typing import Any

import numpy as np

from evaluation.phase14e.src.claims import extract_claims, generate_claim_pairs
from evaluation.phase14e.src.contracts import Claim, ClaimPair


TECH_RE = re.compile(r"\b(?:python|java|kubernetes|react|tensorflow|pytorch|sql|docker|aws|azure|gcp)\b", re.I)
YEAR_RE = re.compile(r"\b(?:19|20)\d{2}\b")
NEGATION_RE = re.compile(r"\b(?:no|not|never|without|lack(?:ed|s)?|did not|does not)\b", re.I)
ASPIRATION_RE = re.compile(r"\b(?:interested in|learning|aspire(?:s|d)? to|would like to|familiarizing myself with)\b", re.I)


@dataclass(frozen=True)
class RetrievedPair:
    left_index: int
    right_index: int
    score: float
    lexical_score: float
    structured_score: float
    semantic_score: float | None
    reason: str
    cross_section: bool


def _tokens(value: str) -> set[str]:
    return {token for token in re.findall(r"[a-z][a-z0-9+#.-]{2,}", value.lower()) if token not in {"the", "and", "with", "from", "this", "that", "candidate"}}


def _section(text: str, start: int) -> str:
    lines = text[:start].splitlines()
    for line in reversed(lines[-4:]):
        value = line.strip().lower().rstrip(":")
        if value and len(value) <= 60 and not any(char.isdigit() for char in value):
            return value.replace(" ", "_")
    return "unlabelled"


def extract_claim_units(text: str) -> list[Claim]:
    """Split a resume into conservative evidence units without inventing text."""
    units: list[Claim] = []
    # Headers, sentence punctuation, semicolons and line boundaries expose
    # distinct evidence spans that the legacy sentence extractor can miss.
    boundaries = [0]
    for match in re.finditer(r"[.!?;\n]+|(?:(?<=:)\s+)", text):
        boundaries.append(match.end())
    boundaries.append(len(text))
    for index, (start, end) in enumerate(zip(boundaries, boundaries[1:])):
        raw = text[start:end].strip()
        if len(raw) < 4:
            continue
        offset = text.find(raw, start, end)
        if offset < 0:
            continue
        normalized = " ".join(raw.lower().split())
        predicate = "statement"
        if YEAR_RE.search(raw):
            predicate = "temporal_claim"
        if TECH_RE.search(raw):
            predicate = "technology_claim"
        if NEGATION_RE.search(raw):
            predicate = "negated_claim"
        elif ASPIRATION_RE.search(raw):
            predicate = "aspirational_claim"
        years = YEAR_RE.findall(raw)
        object_value = (TECH_RE.search(raw).group(0) if TECH_RE.search(raw) else (years[0] if years else None))
        subject_match = re.search(r"\b(?:at|with|for|record:|degree:|certification:)\s+([A-Z][\w&.-]*(?:\s+[A-Z][\w&.-]*){0,3})", raw)
        subject = subject_match.group(1).strip() if subject_match else "document_claim"
        units.append(Claim(f"unit:{index:04d}", raw, normalized, subject, predicate, object_value, None, _section(text, offset), offset, offset + len(raw), "medium"))
    # Add exact atomic evidence spans for entities and years. This is still
    # extracted text, not a label: it lets the retriever compare an employer,
    # date or technology independently when they share one sentence.
    atomic_index = len(units)
    for match in list(YEAR_RE.finditer(text)) + list(TECH_RE.finditer(text)):
        raw = match.group(0)
        predicate = "temporal_atom" if YEAR_RE.fullmatch(raw) else "technology_atom"
        units.append(Claim(f"atom:{atomic_index:04d}", raw, raw.lower(), "document_claim", predicate, raw, None, _section(text, match.start()), match.start(), match.end(), "low"))
        atomic_index += 1
    for match in re.finditer(r"\b(?:at|with|for|record:|employer:|organization:)\s+([A-Z][\w&.-]*(?:\s+[A-Z][\w&.-]*){0,3})", text):
        raw = match.group(1)
        entity_start = match.start(1)
        if raw.lower() in {"Candidate Note".lower(), "Role History".lower(), "Review Reference".lower()}:
            continue
        units.append(Claim(f"atom:{atomic_index:04d}", raw, raw.lower(), raw, "entity_atom", raw, None, _section(text, entity_start), entity_start, entity_start + len(raw), "low"))
        atomic_index += 1
    # Preserve the legacy extraction as a fallback for text with no explicit
    # punctuation or headers, while deduplicating identical spans.
    if not units:
        units = extract_claims(text)
    return units


def _lexical(left: Claim, right: Claim) -> float:
    a, b = _tokens(left.text), _tokens(right.text)
    if not a or not b:
        return 0.0
    return len(a & b) / max(len(a | b), 1)


def _structured(left: Claim, right: Claim) -> float:
    score = 0.0
    left_tokens, right_tokens = _tokens(left.text), _tokens(right.text)
    if left.subject != "document_claim" and left.subject.lower() == right.subject.lower():
        score += 1.0
    if left.object_value and right.object_value and left.object_value.lower() == right.object_value.lower():
        score += 1.0
    if left.predicate.split("_")[0] == right.predicate.split("_")[0] and left.predicate != "statement":
        score += 0.5
    if YEAR_RE.findall(left.text) and YEAR_RE.findall(right.text):
        score += 0.5
    if left_tokens & right_tokens:
        score += 0.25
    return min(score / 3.25, 1.0)


class ClaimPairRetriever:
    """Research-only multi-channel claim-pair retriever."""

    def __init__(self, semantic_model_path=None, max_pairs: int = 80):
        self.semantic_model_path = semantic_model_path
        self.max_pairs = max_pairs
        self._semantic_model = None
        self._semantic_vectors: dict[str, np.ndarray] = {}

    def _semantic(self, claims: list[Claim]) -> dict[str, float]:
        if not claims or self.semantic_model_path is None:
            return {}
        if self._semantic_model is None:
            from sentence_transformers import SentenceTransformer

            self._semantic_model = SentenceTransformer(str(self.semantic_model_path), device="cpu", local_files_only=True)
            self._semantic_model.max_seq_length = 128
        texts = [claim.text for claim in claims]
        missing = [text for text in texts if text not in self._semantic_vectors]
        if missing:
            vectors = np.asarray(self._semantic_model.encode(missing, normalize_embeddings=True, batch_size=8, show_progress_bar=False), dtype="float32")
            self._semantic_vectors.update({text: vector for text, vector in zip(missing, vectors)})
        vectors = np.asarray([self._semantic_vectors[text] for text in texts], dtype="float32")
        return {f"{left}:{right}": float(np.dot(vectors[left], vectors[right])) for left, right in itertools.combinations(range(len(claims)), 2)}

    def retrieve(self, claims: list[Claim], method: str = "hybrid") -> list[RetrievedPair]:
        semantic = self._semantic(claims) if method in {"sbert", "hybrid", "cross_section"} else {}
        legacy_pairs = generate_claim_pairs(claims, max_pairs=self.max_pairs)
        legacy_keys = {(pair.left_claim_id, pair.right_claim_id) for pair in legacy_pairs}
        output: list[RetrievedPair] = []
        for left_index, right_index in itertools.combinations(range(len(claims)), 2):
            left, right = claims[left_index], claims[right_index]
            lexical = _lexical(left, right)
            structured = _structured(left, right)
            semantic_score = semantic.get(f"{left_index}:{right_index}")
            cross_section = left.section != right.section
            if method == "existing":
                if (left.claim_id, right.claim_id) not in legacy_keys:
                    continue
                score, reason = 1.0, "legacy_generate_claim_pairs"
            elif method == "structured":
                if structured <= 0:
                    continue
                score, reason = structured, "structured_entity_claim_type"
            elif method == "lexical":
                score, reason = lexical, "lexical_overlap"
            elif method == "sbert":
                score, reason = float(semantic_score or 0.0), "sbert_cosine"
            elif method == "cross_section":
                if not cross_section or (structured <= 0 and lexical < 0.12 and (semantic_score or 0.0) < 0.45):
                    continue
                score = 0.4 * structured + 0.2 * lexical + 0.4 * float(semantic_score or 0.0)
                reason = "cross_section_hybrid"
            else:
                if structured <= 0 and lexical < 0.12 and (semantic_score or 0.0) < 0.45:
                    continue
                score = 0.35 * structured + 0.2 * lexical + 0.45 * float(semantic_score or 0.0)
                reason = "structured_lexical_sbert_union"
            output.append(RetrievedPair(left_index, right_index, float(score), lexical, structured, semantic_score, reason, cross_section))
        return sorted(output, key=lambda pair: (-pair.score, pair.left_index, pair.right_index))[: self.max_pairs]

    def release(self) -> None:
        self._semantic_model = None
        self._semantic_vectors = {}


def matched_source_indices(claims: list[Claim], source_claims: list[dict[str, Any]]) -> set[int]:
    matched: set[int] = set()
    for source in source_claims:
        source_start, source_end = source.get("start"), source.get("end")
        source_text = str(source.get("text") or "").strip().lower()
        candidates = []
        for index, claim in enumerate(claims):
            overlap = 0 if source_start is None or source_end is None else max(0, min(claim.end, source_end) - max(claim.start, source_start))
            contains = source_text and (source_text in claim.text.lower() or claim.text.lower() in source_text)
            exact = int(source_start is not None and source_end is not None and claim.start == source_start and claim.end == source_end)
            overlap_ratio = overlap / max((source_end or 0) - (source_start or 0), 1)
            if overlap > 0 or contains:
                candidates.append((exact, overlap_ratio, -len(claim.text), index))
        if candidates:
            matched.add(max(candidates)[3])
    return matched


def retrieval_metrics(records: list[dict], retriever: ClaimPairRetriever, method: str, ks=(1, 3, 5, 10)) -> dict[str, Any]:
    started = time.perf_counter()
    counters = {f"recall_at_{k}": [] for k in ks} | {f"precision_at_{k}": [] for k in ks}
    pair_counts, unrelated_rates, gold_records, mapped_records = [], [], 0, 0
    for row in records:
        claims = extract_claim_units(str(row["premise"]))
        gold = matched_source_indices(claims, row.get("source_claims", []))
        if len(row.get("source_claims", [])) < 2:
            continue
        gold_records += 1
        if len(gold) < 2:
            continue
        mapped_records += 1
        pairs = retriever.retrieve(claims, method)
        relevant = {(pair.left_index, pair.right_index) for pair in pairs if pair.left_index in gold and pair.right_index in gold}
        pair_counts.append(len(pairs))
        unrelated_rates.append(1.0 - len(relevant) / max(len(pairs), 1))
        for k in ks:
            top = pairs[:k]
            top_relevant = sum((pair.left_index, pair.right_index) in relevant for pair in top)
            counters[f"recall_at_{k}"].append(float(top_relevant > 0))
            counters[f"precision_at_{k}"].append(top_relevant / max(len(top), 1))
    return {
        "method": method,
        "records_with_gold_pairs": gold_records,
        "records_with_mapped_gold_pairs": mapped_records,
        "candidate_pairs_mean": float(np.mean(pair_counts)) if pair_counts else 0.0,
        "unrelated_pair_rate_mean": float(np.mean(unrelated_rates)) if unrelated_rates else 0.0,
        "retrieval_seconds": round(time.perf_counter() - started, 4),
        **{key: float(np.mean(values)) if values else 0.0 for key, values in counters.items()},
    }
