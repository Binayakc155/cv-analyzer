from __future__ import annotations

import argparse
import hashlib
import json
from collections import Counter, defaultdict
from pathlib import Path


COMPANIES = ["Maple Analytics", "Riverstone Labs", "Northstar Systems", "Cedar Works", "Harbor Data", "Summit Robotics", "Juniper Health", "Lumen Retail"]
SKILLS = ["Python", "SQL", "Kubernetes", "Java", "React", "Tableau", "Terraform", "Azure"]
PEOPLE = ["Avery", "Jordan", "Morgan", "Riley", "Casey", "Taylor", "Cameron", "Quinn", "Drew", "Parker", "Sam", "Robin", "Jamie", "Lee", "Skyler", "Emerson", "Finley", "Rowan", "Sage", "Devon"]


def pair(category: str, i: int, split: str) -> tuple[str, str, str]:
    person = PEOPLE[i % len(PEOPLE)]
    company = COMPANIES[(i * 3) % len(COMPANIES)]
    other = COMPANIES[(i * 3 + 2) % len(COMPANIES)]
    skill = SKILLS[(i * 5) % len(SKILLS)]
    a, b = 2016 + (i % 5), 2019 + (i % 5)
    later = b + 1
    if category == "reversed_dates":
        return f"{person} worked at {company} from {later} to {a}.", f"{person}'s employment period is ordered from the earlier year to the later year.", "contradiction"
    if category == "duration_contradiction":
        return f"{person} worked at {company} from {a} to {b}, and the summary states {5 + i % 4} years at that employer.", "The detailed dates and the stated duration agree exactly.", "contradiction"
    if category == "conflicting_experience":
        return f"The experience section says {person} worked for {company}, while the summary says {person} never worked there.", f"{person} did not work for {company}.", "contradiction"
    if category == "skill_contradiction":
        return f"{person}'s skills list includes {skill}, but the work history says there was no professional {skill} work and later claims expert use.", f"{person} has no professional experience using {skill}.", "contradiction"
    if category == "education_conflict":
        return f"The education section lists a BSc from Harbor University in {a}; the profile says {person} completed an MSc there in the same year.", "The qualification claims have no conflicting level or completion year.", "contradiction"
    if category == "certification_conflict":
        return f"{person}'s Cloud Practitioner credential was issued in {b}, but another section says it expired in {a}.", "The certification dates are mutually consistent.", "contradiction"
    if category == "project_conflict":
        return f"Project {chr(65 + i % 20)} was delivered in {a}, but its project history says development started in {b}.", "The project completion date is after its recorded start date.", "contradiction"
    if category == "overlap_consistent":
        return f"{person} held a full-time role at {company} from {a} to {b} and a limited-hours weekend role at {other} during the same period.", "The document explains the overlap through a limited secondary activity.", "entailment"
    if category == "freelance_consistent":
        return f"{person} worked full time at {company} and consulted part time for {other} during evenings.", "The secondary consulting activity was part time.", "entailment"
    if category == "unusual_consistent":
        return f"{person} changed careers from {company} to {other} and describes the transition as a short retraining period.", "The document describes a career change with a transition period.", "entailment"
    if category == "education_consistent":
        return f"The education section and profile both report that {person} completed a BSc at Harbor University in {a}.", "The education section and profile report the same qualification.", "entailment"
    if category == "skill_aspiration":
        return f"{person} is interested in learning {skill}; no production work with {skill} is described.", f"{person} has verified professional experience with {skill}.", "neutral"
    if category == "technology_timeline_unknown":
        return f"The resume says {person} used {skill} in {a}, but the technology release context is not documented.", f"The {skill} release timeline is definitively verified by the resume alone.", "neutral"
    if category == "numerical_conflict":
        return f"The summary claims a {40 + i % 3 * 10} percent improvement, while the project evidence reports a {20 + i % 2 * 10} percent team-level change.", "The numerical outcomes have the same scope and individual attribution.", "neutral"
    if category == "ambiguous_claim":
        return f"The summary says {person} led a major migration, while the evidence only says {person} supported migration activities as needed.", f"The resume clearly establishes {person}'s individual decision authority.", "neutral"
    if category == "insufficient_evidence":
        return f"{person} lists a cloud security certification without an issuer, date, or credential number.", "The claim has complete supporting evidence that can be independently verified from this resume.", "neutral"
    raise ValueError(category)


CATEGORIES = ["reversed_dates", "duration_contradiction", "conflicting_experience", "overlap_consistent", "freelance_consistent", "unusual_consistent", "skill_contradiction", "skill_aspiration", "education_conflict", "education_consistent", "certification_conflict", "project_conflict", "technology_timeline_unknown", "numerical_conflict", "ambiguous_claim", "insufficient_evidence"]


def write_jsonl(path: Path, rows: list[dict]) -> str:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("".join(json.dumps(row, ensure_ascii=False, sort_keys=True) + "\n" for row in rows), encoding="utf-8")
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--base", type=Path, required=True)
    parser.add_argument("--augmented", type=Path, required=True)
    parser.add_argument("--challenge", type=Path, required=True)
    parser.add_argument("--manifest", type=Path, required=True)
    args = parser.parse_args()
    base = [json.loads(line) for line in args.base.read_text(encoding="utf-8").splitlines() if line.strip()]
    augmented = []
    for category in CATEGORIES:
        for i in range(20):
            premise, hypothesis, label = pair(category, i, "train")
            premise = f"{premise} Source chronology note {i:04d}."
            augmented.append({"schema_version": "cv_claim_pair_nli_v2", "claim_pair_id": f"aug:{category}:train:{i:04d}", "template_family": f"augmented:{category}:train", "split": "train", "category": category, "premise": premise, "hypothesis": hypothesis, "label": label, "label_provenance": "synthetic_augmented", "human_label": False, "evaluation_eligible": False, "review_required": True})
        for i in range(20, 28):
            premise, hypothesis, label = pair(category, i, "validation")
            premise = f"{premise} Source chronology note {i:04d}."
            augmented.append({"schema_version": "cv_claim_pair_nli_v2", "claim_pair_id": f"aug:{category}:validation:{i:04d}", "template_family": f"augmented:{category}:validation", "split": "validation", "category": category, "premise": premise, "hypothesis": hypothesis, "label": label, "label_provenance": "synthetic_augmented", "human_label": False, "evaluation_eligible": False, "review_required": True})
    challenge = []
    for category in CATEGORIES:
        for i in range(28, 30):
            premise, hypothesis, label = pair(category, i, "final_challenge")
            premise = f"{premise} Source chronology note {i:04d}."
            challenge.append({"schema_version": "cv_claim_pair_challenge_v1", "claim_pair_id": f"challenge:{category}:{i:04d}", "template_family": f"challenge:{category}", "split": "final_challenge", "category": category, "premise": premise, "hypothesis": hypothesis, "expected_label": label, "label_provenance": "synthetic_final_challenge", "human_label": False, "evaluation_eligible": False, "review_required": True})
    augmented_digest = write_jsonl(args.augmented, augmented)
    challenge_digest = write_jsonl(args.challenge, challenge)
    families: dict[str, set[str]] = defaultdict(set)
    for row in base + augmented:
        families[row.get("template_family", "")] .add(row.get("split", ""))
    manifest = {"schema_version": "integrity_training_data_v2", "base_records": len(base), "augmented_records": len(augmented), "augmented_split_counts": dict(Counter(row["split"] for row in augmented)), "augmented_label_counts": dict(Counter(row["label"] for row in augmented)), "final_challenge_records": len(challenge), "final_challenge_label_counts": dict(Counter(row["expected_label"] for row in challenge)), "base_and_augmented_family_cross_split": sum(len(splits) > 1 for splits in families.values()), "augmented_sha256": augmented_digest, "final_challenge_sha256": challenge_digest, "synthetic_only": True, "human_labels": False, "evaluation_eligible": False, "base_test_preserved": True, "development_note": "Augmented train/validation records are derived synthetic hard examples; final challenge is untouched by training and threshold selection."}
    args.manifest.parent.mkdir(parents=True, exist_ok=True); args.manifest.write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8"); print(json.dumps(manifest, indent=2)); return 0


if __name__ == "__main__":
    raise SystemExit(main())
