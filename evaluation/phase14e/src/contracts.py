from __future__ import annotations

from dataclasses import asdict, dataclass, field
from typing import Any


OUTCOMES = {
    "evidence_supported_contradiction",
    "potential_inconsistency",
    "no_contradiction_detected",
    "insufficient_evidence",
}


@dataclass(frozen=True)
class Claim:
    claim_id: str
    text: str
    normalized_value: str
    subject: str
    predicate: str
    object_value: str | None
    interval: dict[str, Any] | None
    section: str
    start: int
    end: int
    uncertainty: str = "medium"

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass(frozen=True)
class ClaimPair:
    pair_id: str
    left_claim_id: str
    right_claim_id: str
    relation: str
    candidate_reason: str

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass
class Finding:
    outcome: str
    category: str
    explanation: str
    method: str
    rule_version: str
    uncertainty: str
    claim_ids: list[str] = field(default_factory=list)
    evidence: list[dict[str, Any]] = field(default_factory=list)
    alternatives: list[str] = field(default_factory=list)
    abstention_reason: str | None = None
    weak_signal: bool = False

    def __post_init__(self) -> None:
        if self.outcome not in OUTCOMES:
            raise ValueError(f"Unsupported integrity outcome: {self.outcome}")

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)

