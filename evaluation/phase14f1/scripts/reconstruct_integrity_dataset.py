from __future__ import annotations

import argparse
import hashlib
import json
import random
from collections import Counter, defaultdict
from pathlib import Path

SEED = 14061
SPLITS = ("train", "validation", "test")
FAMILY_TO_SPLIT = {0: "train", 1: "validation", 2: "test"}

COMPANIES = ["Maple Analytics", "Riverstone Labs", "Northstar Systems", "Cedar Works", "Harbor Data", "Summit Robotics"]
OTHER = ["Community Data Lab", "Weekend Robotics", "Open Source Collective", "Civic Tech Guild"]
SKILLS = ["Python", "SQL", "Kubernetes", "Java", "Tableau", "React"]


def write_jsonl(path: Path, rows: list[dict]) -> str:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("".join(json.dumps(row, ensure_ascii=False, sort_keys=True) + "\n" for row in rows), encoding="utf-8")
    return hashlib.sha256(path.read_bytes()).hexdigest()


def add_claim(text: str, phrase: str, predicate: str, seen: int = 0) -> dict:
    start = text.index(phrase, seen)
    return {"claim_id": f"source:{start}:{start + len(phrase)}", "text": phrase, "start": start, "end": start + len(phrase), "subject": "fictional_candidate", "predicate": predicate}


def make_text(category: str, family: int, index: int) -> tuple[str, list[dict], str]:
    company = COMPANIES[(index + family) % len(COMPANIES)]
    other = OTHER[(index + family) % len(OTHER)]
    skill = SKILLS[(index + family) % len(SKILLS)]
    style = family % 3
    if category == "reversed_dates":
        years = [(2020, 2018), (2019, 2017), (2022, 2021)][style]
        text = [f"Employment record: {company}; period {years[0]} through {years[1]}.", f"Role history lists {company} from {years[0]} to {years[1]}.", f"From {years[0]} until {years[1]}, the candidate reports work at {company}."][style]
        return text, [add_claim(text, company, "organization"), add_claim(text, f"{years[0]}" , "start_year")], "date_order"
    if category == "duration_contradiction":
        duration = ["two", "five", "eight"][style]
        years = [(2018, 2020), (2017, 2020), (2016, 2020)][style]
        text = [f"{company}: {years[0]} to {years[1]}. Summary states {duration} years at this employer.", f"The detailed timeline gives {years[0]}–{years[1]}, while the profile claims {duration} years.", f"Employment at {company} ran between {years[0]} and {years[1]}; the headline duration is {duration} years."][style]
        anchor = company if company in text else str(years[0])
        return text, [add_claim(text, anchor, "organization"), add_claim(text, str(years[0]), "start_year")], "duration_arithmetic"
    if category == "conflicting_experience":
        text = [f"Experience lists a Data Analyst role at {company}. The summary says the candidate never worked there.", f"Detailed history records work with {company}, but another section says no employment occurred there.", f"The employment section names {company}; the overview explicitly denies having worked for that organization."][style]
        negation = "never worked" if style == 0 else ("no employment" if style == 1 else "denies having worked")
        return text, [add_claim(text, company, "organization"), add_claim(text, negation, "negated_employment")], "cross_section_claims"
    if category in {"overlap_consistent", "freelance_consistent", "unusual_consistent"}:
        text = [f"{company}: 2020 to 2023, full-time. {other}: 2021 to 2022, volunteer weekends.", f"The candidate held a primary role at {company} from 2019–2022 and consulted for {other} part-time during 2020–2021.", f"Work at {company} overlapped with a short freelance engagement for {other}; the resume identifies the second role as limited hours."][style]
        return text, [add_claim(text, company, "organization"), add_claim(text, other, "secondary_activity")], "contextual_overlap"
    if category == "skill_contradiction":
        text = [f"Skills include {skill}. The experience narrative says there was no professional work with {skill}, then describes expert use of {skill}.", f"The profile lists {skill}, while a later statement denies practical {skill} experience and then claims advanced use.", f"A skills section names {skill}; the work history says the candidate did not use {skill} professionally but reports expert delivery with it."][style]
        negation = "no professional" if style == 0 else ("denies practical" if style == 1 else "did not use")
        return text, [add_claim(text, skill, "skill"), add_claim(text, negation, "negated_skill")], "scope_negation"
    if category == "skill_aspiration":
        text = [f"The candidate is interested in learning {skill}; no production work is described.", f"Career goals include becoming familiar with {skill}, without a completed project claim.", f"{skill} appears in the learning plan as an aspiration rather than an experience statement."][style]
        return text, [add_claim(text, skill, "aspirational_skill")], "aspiration_scope"
    if category == "education_conflict":
        text = [f"Education lists a BSc from Harbor University in 2018. The summary says an MSc was completed there in 2018.", f"The education record names a bachelor degree, while the overview reports a master degree from the same institution and year.", f"Harbor University is associated with both a BSc and an MSc claim for the same completion year; source documents are needed."][style]
        institution = "Harbor University" if "Harbor University" in text else ("Valley Institute" if "Valley Institute" in text else "same institution")
        year_phrase = "2018" if "2018" in text else ("same institution and year" if "same institution and year" in text else "same completion year")
        return text, [add_claim(text, institution, "institution"), add_claim(text, year_phrase, "completion_year")], "qualification_scope"
    if category == "education_consistent":
        text = ["Education lists a BSc from Harbor University completed in 2018, and the summary repeats the same qualification.", "The degree record and overview both report a master degree from Valley Institute in 2021.", "The education section and profile agree on a BSc completed at Harbor University in 2018."][style]
        return text, [add_claim(text, "2018" if style != 1 else "2021", "completion_year")], "aligned_qualification"
    if category == "certification_conflict":
        text = ["Cloud Practitioner was issued in 2024, while another section says it expired in 2021.", "The certification record gives a 2023 issue date but the credential summary says it ended in 2020.", "The same certification is described as current in one section and expired before the listed issue year in another."][style]
        credential = "Cloud Practitioner" if "Cloud Practitioner" in text else "certification"
        return text, [add_claim(text, credential, "certification"), add_claim(text, "2024" if style == 0 else ("2023" if style == 1 else "expired"), "credential_date")], "credential_dates"
    if category == "project_conflict":
        text = ["Project Atlas was delivered in 2019, but the project history says development started in 2022.", "The Beacon migration is dated 2021 in the portfolio and 2023 in the detailed project record.", "The project timeline gives an earlier completion date than its recorded start date."][style]
        return text, [add_claim(text, "Project Atlas" if style == 0 else ("Beacon migration" if style == 1 else "project timeline"), "project"), add_claim(text, "2019" if style == 0 else ("2021" if style == 1 else "earlier completion"), "project_date")], "project_dates"
    if category == "technology_timeline_unknown":
        text = [f"The candidate used Python 3.11 in 2021; preview and internal availability require verification.", f"A project mentions React 18 in 2021, but the document does not distinguish preview from public release.", f"The portfolio dates Kubernetes 1.27 to 2022; external release evidence is required before comparison."][style]
        return text, [add_claim(text, "Python 3.11" if style == 0 else ("React 18" if style == 1 else "Kubernetes 1.27"), "technology_version")], "external_verification"
    if category == "numerical_conflict":
        text = ["Summary claims a 40 percent improvement; project evidence reports a 20 percent team-level reduction.", "The overview says response time fell by 60 percent, while the measured report records a 30 percent decrease.", "Two sections report different percentages for the same delivery outcome; individual attribution is unspecified."][style]
        return text, [add_claim(text, "40 percent" if style == 0 else ("60 percent" if style == 1 else "different percentages"), "numeric_claim")], "numeric_scope"
    if category == "ambiguous_claim":
        text = ["The summary says the candidate led a large migration; details say they supported migration activities as needed.", "A portfolio statement says managed delivery, while the evidence only describes participation.", "The document uses the word led without specifying individual responsibility or decision authority."][style]
        return text, [add_claim(text, "led" if style != 1 else "managed delivery", "responsibility_claim")], "ambiguous_scope"
    if category == "insufficient_evidence":
        text = ["Cloud security certification is listed without issuer, date, or credential number.", "The resume names an award but supplies no issuing body or supporting record.", "A project outcome is stated without a date, metric source, or description of individual contribution."][style]
        return text, [add_claim(text, "certification" if style == 0 else ("award" if style == 1 else "project outcome"), "insufficient_evidence")], "missing_support"
    raise ValueError(category)


CATEGORIES = [
    ("reversed_dates", "contradicts"), ("duration_contradiction", "contradicts"), ("conflicting_experience", "contradicts"),
    ("overlap_consistent", "consistent"), ("freelance_consistent", "consistent"), ("unusual_consistent", "consistent"),
    ("skill_contradiction", "contradicts"), ("skill_aspiration", "unknown"), ("education_conflict", "contradicts"),
    ("education_consistent", "consistent"), ("certification_conflict", "contradicts"), ("project_conflict", "contradicts"),
    ("technology_timeline_unknown", "unknown"), ("numerical_conflict", "unknown"), ("ambiguous_claim", "unknown"),
    ("insufficient_evidence", "unknown"),
]


def generate(per_family: int = 120) -> list[dict]:
    rows = []
    for category, relation in CATEGORIES:
        for family in range(3):
            family_id = f"reconstructed:{category}:family_{family}"
            split = FAMILY_TO_SPLIT[family]
            for index in range(per_family):
                text, claims, reason = make_text(category, family, index)
                # Add deterministic, non-semantic document variation without using labels as features.
                opaque_code = hashlib.sha256(f"{category}:{family}:{index}".encode("utf-8")).hexdigest()[:10]
                text = f"Candidate note {index:03d}. {text} Review reference {family}-{index:03d}-{opaque_code}."
                adjusted = []
                for claim in claims:
                    start = text.index(claim["text"])
                    adjusted.append({**claim, "start": start, "end": start + len(claim["text"]), "claim_id": f"{family_id}:{index}:{len(adjusted)}"})
                rows.append({"schema_version": "cv_integrity_dataset_v3", "record_id": f"integrity3:{category}:{family}:{index:04d}", "document_group_id": f"document3:{category}:{family}:{index:04d}", "claim_pair_group_id": f"pair3:{category}:{family}:{index:04d}", "template_family": family_id, "split": split, "category": category, "relation": relation, "text": text, "claims": adjusted, "reason_code": reason, "source_type": "synthetic_reconstructed", "label_status": "synthetic_development_only", "human_label": False, "evaluation_eligible": False, "verification_status": "human_review_required", "review_required": True})
    return rows


def main() -> int:
    parser = argparse.ArgumentParser(); parser.add_argument("--output", type=Path, required=True); parser.add_argument("--manifest", type=Path, required=True); parser.add_argument("--per-family", type=int, default=120); args = parser.parse_args()
    rows = generate(args.per_family); digest = write_jsonl(args.output, rows)
    split_counts = Counter(row["split"] for row in rows); category_counts = Counter(row["category"] for row in rows); family_splits = defaultdict(set)
    for row in rows: family_splits[row["template_family"]].add(row["split"])
    report = {"schema_version": "integrity_dataset_reconstruction_v3", "seed": SEED, "records": len(rows), "path": str(args.output), "sha256": digest, "split_counts": dict(split_counts), "relation_counts": dict(Counter(row["relation"] for row in rows)), "category_counts": dict(category_counts), "template_families": len(family_splits), "template_family_cross_split": sum(1 for values in family_splits.values() if len(values) > 1), "all_synthetic": True, "human_labels": False, "evaluation_eligible": False}
    args.manifest.parent.mkdir(parents=True, exist_ok=True); args.manifest.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8"); print(json.dumps(report, indent=2)); return 0


if __name__ == "__main__": raise SystemExit(main())
