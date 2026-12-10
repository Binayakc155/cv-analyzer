"""Generate fictional CV-integrity development examples with verified offsets."""

from __future__ import annotations

import argparse
import hashlib
import json
from datetime import date
from pathlib import Path


CASES = [
    {
        "record_id": "integrity-001",
        "category": "employment_duration_contradiction",
        "text": "Employment: Northstar Labs, Jan 2020 to Dec 2022.\nSummary: I worked at Northstar Labs for five years.",
        "phrases": ["Jan 2020 to Dec 2022", "worked at Northstar Labs for five years"],
        "relation": "contradicts",
        "reason_code": "duration_conflict",
        "verification": "resume_internal_only",
    },
    {
        "record_id": "integrity-002",
        "category": "reversed_dates",
        "text": "Employment: Blue Oak Systems, March 2023 to August 2021.",
        "phrases": ["March 2023 to August 2021"],
        "relation": "unknown",
        "reason_code": "date_conflict",
        "verification": "human_review_required",
    },
    {
        "record_id": "integrity-003",
        "category": "overlapping_employment_consistent",
        "text": "Employment: Cedar Works, Jan 2021 to Jun 2022, part-time consultant.\nEmployment: River Apps, Feb 2021 to Jun 2022, full-time engineer.",
        "phrases": ["Jan 2021 to Jun 2022, part-time consultant", "Feb 2021 to Jun 2022, full-time engineer"],
        "relation": "consistent",
        "reason_code": "overlap_with_context",
        "verification": "resume_internal_only",
    },
    {
        "record_id": "integrity-004",
        "category": "conflicting_experience_claims",
        "text": "Experience: eight years of backend engineering.\nTimeline: backend engineering from 2019 to 2023.",
        "phrases": ["eight years of backend engineering", "backend engineering from 2019 to 2023"],
        "relation": "contradicts",
        "reason_code": "duration_conflict",
        "verification": "resume_internal_only",
    },
    {
        "record_id": "integrity-005",
        "category": "skill_possession_contradiction",
        "text": "Skills: I have never used SQL.\nProjects: Built SQL reporting queries for a finance dashboard.",
        "phrases": ["never used SQL", "Built SQL reporting queries"],
        "relation": "contradicts",
        "reason_code": "skill_scope_conflict",
        "verification": "resume_internal_only",
    },
    {
        "record_id": "integrity-006",
        "category": "education_inconsistency",
        "text": "Education: BSc Computer Science, awarded 2022.\nEducation summary: Graduated with a BSc Computer Science degree in 2024.",
        "phrases": ["awarded 2022", "Graduated with a BSc Computer Science degree in 2024"],
        "relation": "contradicts",
        "reason_code": "credential_conflict",
        "verification": "external_verification_required",
    },
    {
        "record_id": "integrity-007",
        "category": "certification_inconsistency",
        "text": "Certification: AWS Certified Developer, earned 2021.\nCredentials: AWS Certified Developer, planned for 2026.",
        "phrases": ["earned 2021", "planned for 2026"],
        "relation": "contradicts",
        "reason_code": "credential_conflict",
        "verification": "external_verification_required",
    },
    {
        "record_id": "integrity-008",
        "category": "project_timeline_contradiction",
        "text": "Project: Atlas platform launched in 2018.\nProject tools: Used Kubernetes 1.20 throughout the Atlas launch in 2018.",
        "phrases": ["launched in 2018", "Kubernetes 1.20 throughout the Atlas launch in 2018"],
        "relation": "unknown",
        "reason_code": "technology_timeline",
        "verification": "external_verification_required",
    },
    {
        "record_id": "integrity-009",
        "category": "technology_timeline_contradiction",
        "text": "Project: Production migration completed in January 2020.\nTechnology: Python 3.11 was used in that production migration.",
        "phrases": ["January 2020", "Python 3.11 was used"],
        "relation": "unknown",
        "reason_code": "technology_timeline",
        "verification": "external_verification_required",
        "external_reference": "Python 3.11.0 official release date: 2022-10-24; https://www.python.org/downloads/release/python-3110/",
    },
    {
        "record_id": "integrity-010",
        "category": "cross_section_contradiction",
        "text": "Summary: Based in Kathmandu.\nLocation: Remote role from Toronto, Canada.",
        "phrases": ["Based in Kathmandu", "Remote role from Toronto, Canada"],
        "relation": "unknown",
        "reason_code": "role_conflict",
        "verification": "insufficient_evidence",
    },
    {
        "record_id": "integrity-011",
        "category": "duplicate_content_signal",
        "text": "Experience: Reduced build time by 30 percent.\nProjects: Reduced build time by 30 percent.",
        "phrases": ["Reduced build time by 30 percent", "Reduced build time by 30 percent"],
        "relation": "unknown",
        "reason_code": "duplicate_or_stuffing",
        "verification": "human_review_required",
    },
    {
        "record_id": "integrity-012",
        "category": "misleading_keyword_overlap",
        "text": "Skills: Python, SQL, Kubernetes.\nEvidence: Interested in learning Python and have read about SQL.",
        "phrases": ["Python, SQL, Kubernetes", "Interested in learning Python and have read about SQL"],
        "relation": "unknown",
        "reason_code": "insufficient_evidence",
        "verification": "resume_internal_only",
    },
    {
        "record_id": "integrity-013",
        "category": "ambiguous_claim",
        "text": "Experience: Led a large platform migration.\nDetails: Supported migration activities as needed.",
        "phrases": ["Led a large platform migration", "Supported migration activities as needed"],
        "relation": "unknown",
        "reason_code": "insufficient_evidence",
        "verification": "human_review_required",
    },
    {
        "record_id": "integrity-014",
        "category": "insufficient_evidence",
        "text": "Certification: Cloud security certification.\nNo issuer, credential number, date or verification link is provided.",
        "phrases": ["Cloud security certification", "No issuer, credential number, date or verification link is provided"],
        "relation": "unknown",
        "reason_code": "insufficient_evidence",
        "verification": "external_verification_required",
    },
    {
        "record_id": "integrity-015",
        "category": "unusual_career_history_consistent",
        "text": "Employment: Horizon Studio, 2018 to 2020, full-time designer.\nEmployment: Open Source Collective, 2019 to 2020, volunteer maintainer on weekends.",
        "phrases": ["2018 to 2020, full-time designer", "2019 to 2020, volunteer maintainer on weekends"],
        "relation": "consistent",
        "reason_code": "overlap_with_context",
        "verification": "resume_internal_only",
    },
    {
        "record_id": "integrity-016",
        "category": "consistent_claims",
        "text": "Employment: Maple Analytics, 2021 to 2023.\nSummary: Worked at Maple Analytics for two years.",
        "phrases": ["2021 to 2023", "Worked at Maple Analytics for two years"],
        "relation": "consistent",
        "reason_code": "no_observed_inconsistency",
        "verification": "resume_internal_only",
    },
]


def occurrence_span(text: str, phrase: str, occurrence: int = 0) -> dict:
    start = -1
    for _ in range(occurrence + 1):
        start = text.index(phrase, start + 1)
    return {"text": phrase, "start": start, "end": start + len(phrase)}


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    args.output.parent.mkdir(parents=True, exist_ok=True)
    records = []
    for case in CASES:
        occurrence_counts = {}
        claims = []
        for phrase in case["phrases"]:
            occurrence = occurrence_counts.get(phrase, 0)
            occurrence_counts[phrase] = occurrence + 1
            span = occurrence_span(case["text"], phrase, occurrence)
            claims.append({
                "section": "synthetic_example",
                "subject": "fictional_candidate",
                "predicate": "contains_claim",
                "normalized_value": phrase,
                "temporal_precision": "exact" if any(char.isdigit() for char in phrase) else "unspecified",
                "evidence": span,
            })
        record = {
            "schema_version": "cv_integrity_dataset_v1",
            "record_id": case["record_id"],
            "document_group_id": case["record_id"],
            "source_type": "fictional",
            "label_status": "synthetic_development",
            "human_label": False,
            "evaluation_eligible": False,
            "provenance_ref": "phase14c3_fictional_integrity_pilot",
            "text": case["text"],
            "claims": claims,
            "relation": case["relation"],
            "category": case["category"],
            "reason_code": case["reason_code"],
            "verification_status": case["verification"],
            "review_required": True,
        }
        if "external_reference" in case:
            record["external_reference"] = case["external_reference"]
        records.append(record)
    with args.output.open("w", encoding="utf-8", newline="\n") as handle:
        for record in records:
            handle.write(json.dumps(record, ensure_ascii=False, sort_keys=True) + "\n")
    manifest = {
        "schema_version": "cv_integrity_manifest_v1",
        "dataset_id": "phase14c3_fictional_integrity_pilot",
        "created_at": date.today().isoformat(),
        "path": str(args.output).replace("\\", "/"),
        "records": len(records),
        "source_type": "fictional",
        "label_status": "synthetic_development",
        "human_labels": 0,
        "evaluation_eligible": 0,
        "sha256": hashlib.sha256(args.output.read_bytes()).hexdigest(),
        "categories": sorted({record["category"] for record in records}),
        "limitations": [
            "synthetic examples are not human ground truth",
            "technology timeline cases require external verification",
            "anomalies are review observations and not proof of fraud",
        ],
    }
    manifest_path = args.output.with_suffix(".manifest.json")
    manifest_path.write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(manifest, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
