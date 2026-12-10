from __future__ import annotations

import re
import sys
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "evaluation" / "phase14e"))
from src.contracts import Finding


YEAR_RANGE = re.compile(r"\b(?P<start>(?:19|20)\d{2})\s*(?:-|to|through|until|–|—)\s*(?P<end>(?:19|20)\d{2})\b", re.I)
DURATION = re.compile(r"\b(?P<years>\d+(?:\.\d+)?)\s+years?\b", re.I)
PERCENT = re.compile(r"\b(?P<value>\d+(?:\.\d+)?)\s*(?:%|percent)\b", re.I)
WORD_NUMBERS = {"one": 1, "two": 2, "three": 3, "four": 4, "five": 5, "six": 6, "seven": 7, "eight": 8, "nine": 9, "ten": 10}


def evidence(text: str, match: re.Match[str]) -> dict[str, Any]:
    return {"text": match.group(0), "start": match.start(), "end": match.end()}


def analyze_structured_reasoning(text: str) -> tuple[list[Finding], list[dict[str, Any]]]:
    findings: list[Finding] = []
    observations: list[dict[str, Any]] = []
    ranges = list(YEAR_RANGE.finditer(text))
    for match in ranges:
        start, end = int(match.group("start")), int(match.group("end"))
        if start > end:
            findings.append(Finding("evidence_supported_contradiction", "reversed_employment_or_project_dates", "The stated interval ends before it starts; the source dates require human review.", "deterministic_temporal_rule", "structured_reasoning_v3", "high", [], [evidence(text, match)], ["The date may be a transcription error or may refer to a different event."], weak_signal=False))
        observations.append({"type": "interval", "start_year": start, "end_year": end, "start": match.start(), "end": match.end()})
    durations = list(DURATION.finditer(text))
    if ranges and durations:
        for duration in durations:
            years = float(duration.group("years")); span_years = max(int(ranges[0].group("end")) - int(ranges[0].group("start")), 0)
            if abs(years - span_years) > 1.0:
                findings.append(Finding("evidence_supported_contradiction", "duration_arithmetic_conflict", "The stated duration does not agree with the stated date interval under a simple calendar-year comparison.", "deterministic_duration_rule", "structured_reasoning_v3", "high", [], [evidence(text, ranges[0]), evidence(text, duration)], ["Inclusive-month dates or partial employment may explain the difference."], weak_signal=False))
                break
    word_duration = re.search(r"\b(one|two|three|four|five|six|seven|eight|nine|ten)\s+years?\b", text, re.I)
    if ranges and word_duration:
        claimed = WORD_NUMBERS[word_duration.group(1).lower()]; span_years = max(int(ranges[0].group("end")) - int(ranges[0].group("start")), 0)
        if abs(claimed - span_years) > 1:
            findings.append(Finding("evidence_supported_contradiction", "duration_arithmetic_conflict", "The stated duration does not agree with the stated date interval under a simple calendar-year comparison.", "deterministic_duration_rule", "structured_reasoning_v3", "high", [], [evidence(text, ranges[0]), evidence(text, word_duration)], ["Inclusive-month dates or partial employment may explain the difference."], weak_signal=False))
    percentages = list(PERCENT.finditer(text))
    if len(percentages) >= 2 and re.search(r"\b(same|one|identical|the outcome)\b", text, re.I):
        values = [float(match.group("value")) for match in percentages]
        if len(set(values)) > 1:
            findings.append(Finding("potential_inconsistency", "numeric_scope_conflict", "Different numerical values appear for a possibly shared outcome; scope and attribution require review.", "deterministic_numeric_rule", "structured_reasoning_v3", "medium", [], [evidence(text, match) for match in percentages[:4]], ["Team-level and individual-level measures may legitimately differ."], weak_signal=True))
    delivered = re.search(r"\b(?:delivered|completed)\s+(?:[A-Za-z0-9 -]+?)\s+in\s+((?:19|20)\d{2})", text, re.I)
    started = re.search(r"\b(?:started|began|development started)\s+(?:in\s+)?((?:19|20)\d{2})", text, re.I)
    if delivered and started and int(delivered.group(1)) < int(started.group(1)):
        findings.append(Finding("evidence_supported_contradiction", "project_date_order_conflict", "The stated project completion date precedes its stated start date.", "deterministic_project_timeline_rule", "structured_reasoning_v3", "high", [], [evidence(text, delivered), evidence(text, started)], ["The dates may describe separate phases or may contain a transcription error."], weak_signal=False))
    if re.search(r"\b(full[- ]time|primary role)\b", text, re.I) and re.search(r"\b(part[- ]time|freelance|volunteer|weekend|evening|limited[- ]hours)\b", text, re.I) and len(ranges) >= 2:
        observations.append({"type": "overlap_explained", "status": "consistent_context_possible", "reason": "secondary activity is explicitly limited or part-time"})
    if re.search(r"\b(without|no)\s+(?:an?\s+)?(?:issuer|date|credential|supporting record)\b", text, re.I):
        findings.append(Finding("insufficient_evidence", "missing_credential_or_claim_support", "A claim is present without the supporting detail needed for verification.", "evidence_completeness_rule", "structured_reasoning_v3", "high", [], [], ["The claim may be valid but cannot be checked from this text."], abstention_reason="missing supporting evidence", weak_signal=False))
    return findings, observations
