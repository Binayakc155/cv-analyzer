"""Prepare bounded, leakage-aware synthetic screening and integrity datasets."""

from __future__ import annotations

import argparse
import hashlib
import json
import random
from collections import Counter, defaultdict
from pathlib import Path

import pandas as pd


SEED = 1404
SPLITS = ("train", "validation", "test")
SPLIT_RATIOS = {"train": 0.70, "validation": 0.15, "test": 0.15}


def stable_split(value: str) -> str:
    fraction = int(hashlib.sha256(value.encode("utf-8")).hexdigest()[:8], 16) / 0xFFFFFFFF
    if fraction < SPLIT_RATIOS["train"]:
        return "train"
    if fraction < SPLIT_RATIOS["train"] + SPLIT_RATIOS["validation"]:
        return "validation"
    return "test"


def write_jsonl(path: Path, rows: list[dict]) -> str:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8", newline="\n") as handle:
        for row in rows:
            handle.write(json.dumps(row, ensure_ascii=False, sort_keys=True) + "\n")
    return hashlib.sha256(path.read_bytes()).hexdigest()


def read_jsonl(path: Path) -> list[dict]:
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]


def text_list(value) -> list[str]:
    if value is None:
        return []
    return [str(item) for item in list(value)]


def load_public_tables(input_dir: Path):
    resumes = pd.read_parquet(next(input_dir.glob("resumes_*.parquet"))).to_dict("records")
    jobs = pd.read_parquet(next(input_dir.glob("jobs_*.parquet"))).to_dict("records")
    matches = pd.read_parquet(next(input_dir.glob("matches_*.parquet"))).to_dict("records")
    return resumes, jobs, matches


def load_onet_titles(path: Path) -> list[str]:
    titles = []
    for row in read_jsonl(path):
        occupation = row.get("occupation", {})
        title = occupation.get("Title") or occupation.get("Title (also called)")
        if title:
            titles.append(str(title))
    return sorted(set(titles))


def make_screening_datasets(input_dir: Path, onet_path: Path, out_dir: Path) -> dict:
    resumes, jobs, matches = load_public_tables(input_dir)
    resume_by_id = {row["resume_id"]: row for row in resumes}
    job_by_id = {row["job_id"]: row for row in jobs}
    relevant_by_job = {row["job_id"]: set(text_list(row["relevant_resume_ids"])) for row in matches}
    onet_titles = load_onet_titles(onet_path)
    required_years = {"Junior": 0, "Mid": 3, "Senior": 6}
    education_order = {"High School": 0, "BA": 1, "BSc": 1, "MSc": 2, "MBA": 2}
    candidates_by_split = defaultdict(list)
    for resume in resumes:
        candidates_by_split[stable_split(resume["resume_id"])].append(resume)

    pairs_by_split = defaultdict(list)
    positive_seen = defaultdict(int)
    negative_seen = defaultdict(int)
    for job in jobs:
        job_id = job["job_id"]
        job_split = stable_split(job_id)
        relevant = relevant_by_job.get(job_id, set())
        compatible = [r for r in candidates_by_split[job_split] if r["resume_id"] in relevant]
        negatives = [r for r in candidates_by_split[job_split] if r["resume_id"] not in relevant]
        negatives.sort(key=lambda r: (r["industry"] != job["industry"], r["role"], r["resume_id"]))
        for resume, label, reason in [
            *[(row, 1, "public_synthetic_relevance_mapping") for row in compatible[:4]],
            *[(row, 0, "same_group_hard_negative") for row in negatives[:4]],
        ]:
            resume_skills = text_list(resume["skills"])
            mandatory = text_list(job["must_have_skills"])
            preferred = text_list(job["nice_to_have_skills"])
            resume_text = " ".join([resume["summary"], *text_list(resume["experience_bullets"]), "Skills: " + ", ".join(resume_skills)])
            job_text = " ".join([job["description"], "Mandatory: " + ", ".join(mandatory), "Preferred: " + ", ".join(preferred), *text_list(job["requirements"])])
            overlap = set(resume_skills) & set(mandatory)
            record = {
                "schema_version": "screening_development_v2",
                "record_id": f"pair:{resume['resume_id']}:{job_id}",
                "source_type": "synthetic_public_reference",
                "label_status": "synthetic_public_label",
                "human_label": False,
                "evaluation_eligible": False,
                "candidate_group_id": resume["resume_id"],
                "job_group_id": job_id,
                "template_family": "public_matching_v1",
                "split": job_split,
                "resume_text": resume_text,
                "job_text": job_text,
                "resume_skills": resume_skills,
                "mandatory_skills": mandatory,
                "preferred_skills": preferred,
                "skill_overlap_count": len(overlap),
                "years_experience": int(resume["years_experience"]),
                "required_years": required_years.get(job["seniority"], 0),
                "education": resume["education"],
                "required_education": "BSc",
                "role": resume["role"],
                "job_title": job["job_title"],
                "occupation_reference": onet_titles[(len(pairs_by_split["all"]) + len(pairs_by_split[job_split])) % max(len(onet_titles), 1)] if onet_titles else None,
                "label": label,
                "label_reason": reason,
            }
            pairs_by_split[job_split].append(record)
            pairs_by_split["all"].append(record)
            if label:
                positive_seen[job_split] += 1
            else:
                negative_seen[job_split] += 1

    pairs = []
    for split in SPLITS:
        rows = pairs_by_split[split]
        positives = [row for row in rows if row["label"] == 1]
        negatives = [row for row in rows if row["label"] == 0]
        limit = min(len(positives), len(negatives), 2500)
        pairs.extend(positives[:limit])
        pairs.extend(negatives[:limit])
    pairs.sort(key=lambda row: row["record_id"])
    screening_path = out_dir / "screening_relevance_v2.jsonl"
    screening_hash = write_jsonl(screening_path, pairs)

    hard_negatives = [row for row in pairs if row["label"] == 0][:2000]
    hard_hash = write_jsonl(out_dir / "screening_hard_negatives_v2.jsonl", hard_negatives)

    skill_rows = []
    experience_rows = []
    qualification_rows = []
    project_rows = []
    for index, row in enumerate(pairs[:2000]):
        skill = (row["resume_skills"] or ["Python"])[index % len(row["resume_skills"] or ["Python"])]
        skill_rows.extend([
            {"record_id": f"skill:{index}:confirmed", "source_type": "synthetic_public_reference", "human_label": False, "evaluation_eligible": False, "candidate_group_id": row["candidate_group_id"], "split": row["split"], "text": f"Implemented production workflows using {skill}.", "skill": skill, "label": "possessed"},
            {"record_id": f"skill:{index}:aspirational", "source_type": "synthetic_generated", "human_label": False, "evaluation_eligible": False, "candidate_group_id": row["candidate_group_id"], "split": row["split"], "text": f"Interested in learning {skill}; no work evidence is provided.", "skill": skill, "label": "aspirational"},
        ])
        experience_rows.append({"record_id": f"experience:{index}", "source_type": "synthetic_generated", "human_label": False, "evaluation_eligible": False, "candidate_group_id": row["candidate_group_id"], "job_group_id": row["job_group_id"], "split": row["split"], "text": row["resume_text"] + " " + row["job_text"], "years_experience": row["years_experience"], "required_years": row["required_years"], "label": "relevant" if row["years_experience"] >= row["required_years"] else "insufficient_evidence"})
        qualification_rows.append({"record_id": f"qualification:{index}", "source_type": "synthetic_generated", "human_label": False, "evaluation_eligible": False, "candidate_group_id": row["candidate_group_id"], "job_group_id": row["job_group_id"], "split": row["split"], "education": row["education"], "required_education": row["required_education"], "label": "meets" if education_order.get(row["education"], 0) >= education_order[row["required_education"]] else "unknown"})
        project_rows.append({"record_id": f"project:{index}", "source_type": "synthetic_generated", "human_label": False, "evaluation_eligible": False, "candidate_group_id": row["candidate_group_id"], "job_group_id": row["job_group_id"], "split": row["split"], "text": f"Project evidence: built a small system using {skill}.", "skill": skill, "label": "supported" if skill in row["mandatory_skills"] + row["preferred_skills"] else "uncertain"})
    skill_rows = skill_rows[:2000]
    files = {
        "screening_relevance": (screening_path, len(pairs), screening_hash),
        "screening_hard_negatives": (out_dir / "screening_hard_negatives_v2.jsonl", len(hard_negatives), hard_hash),
        "contextual_skill": (out_dir / "contextual_skill_v2.jsonl", len(skill_rows), write_jsonl(out_dir / "contextual_skill_v2.jsonl", skill_rows)),
        "experience_reasoning": (out_dir / "experience_reasoning_v2.jsonl", len(experience_rows), write_jsonl(out_dir / "experience_reasoning_v2.jsonl", experience_rows)),
        "qualification_reasoning": (out_dir / "qualification_reasoning_v2.jsonl", len(qualification_rows), write_jsonl(out_dir / "qualification_reasoning_v2.jsonl", qualification_rows)),
        "project_relevance": (out_dir / "project_relevance_v2.jsonl", len(project_rows), write_jsonl(out_dir / "project_relevance_v2.jsonl", project_rows)),
    }

    ranking = []
    jobs_used = sorted({row["job_group_id"] for row in pairs})[:100]
    for job_id in jobs_used:
        candidates = [row for row in pairs if row["job_group_id"] == job_id]
        if len(candidates) >= 5:
            ranking.append({"group_id": f"rank:{job_id}", "job_group_id": job_id, "split": candidates[0]["split"], "candidates": [{"candidate_group_id": row["candidate_group_id"], "label": row["label"], "resume_text": row["resume_text"]} for row in candidates[:10]]})
    ranking_hash = write_jsonl(out_dir / "candidate_ranking_groups_v2.jsonl", ranking)
    files["candidate_ranking_groups"] = (out_dir / "candidate_ranking_groups_v2.jsonl", len(ranking), ranking_hash)
    return {"files": files, "split_counts": dict(Counter(row["split"] for row in pairs)), "label_counts": dict(Counter(row["label"] for row in pairs)), "ranking_groups": len(ranking)}


INTEGRITY_TEMPLATES = [
    ("employment_duration_contradiction", "contradicts", "Employment: {company}, {start} to {end}. Summary: {company} for {duration} years.", "date arithmetic"),
    ("reversed_dates", "contradicts", "Employment: {company}, {end} to {start}.", "reversed date order"),
    ("overlapping_employment_consistent", "consistent", "Employment: {company}, 2018 to 2020, full-time. Volunteer: {other}, 2019 to 2020, weekends.", "context explains overlap"),
    ("conflicting_experience_claims", "contradicts", "Experience: {role} at {company}. Summary: never worked at {company}.", "cross-section conflict"),
    ("skill_possession_contradiction", "contradicts", "Skills: {skill}. Experience: no professional experience with {skill}; later: expert in {skill}.", "possession wording conflict"),
    ("education_inconsistency", "contradicts", "Education: {degree} from {university}. Education summary: completed a different degree at {university}.", "education claim conflict"),
    ("certification_inconsistency", "contradicts", "Certification: {cert} issued in 2024. Certification section: {cert} expired in 2021.", "credential date conflict"),
    ("project_timeline_contradiction", "contradicts", "Project: {project} delivered in 2019. Project history: started in 2022.", "project date conflict"),
    ("technology_timeline_contradiction", "unknown", "Technology claim: used Python 3.11 in 2019. External release history requires verification.", "external technology verification"),
    ("cross_section_contradiction", "unknown", "Summary: based in Kathmandu. Work history: remote role from Toronto, Canada.", "context insufficient"),
    ("duplicate_content_signal", "unknown", "Experience: reduced build time by 30 percent. Projects: reduced build time by 30 percent.", "duplicate content signal"),
    ("misleading_keyword_overlap", "unknown", "Skills: Python, SQL. Evidence: interested in learning Python and read about SQL.", "keyword evidence insufficient"),
    ("ambiguous_claim", "unknown", "Summary: led a large migration. Details: supported migration activities as needed.", "ambiguous wording"),
    ("insufficient_evidence", "unknown", "Certification: cloud security certification. No issuer, credential number or date is provided.", "missing verification evidence"),
    ("unusual_career_history_consistent", "consistent", "Employment: {company}, 2018 to 2020, full-time. Volunteer: {other}, 2019 to 2020, weekends.", "unusual but explained overlap"),
    ("consistent_claims", "consistent", "Employment: {company}, 2021 to 2023. Summary: worked at {company} for two years.", "claims align"),
]


def integrity_record(index: int) -> dict:
    family, relation, template, reason = INTEGRITY_TEMPLATES[index % len(INTEGRITY_TEMPLATES)]
    company = ["Maple Analytics", "Riverstone Labs", "Northstar Systems", "Cedar Works"][index % 4]
    other = ["Open Source Collective", "Weekend Robotics", "Community Data Lab"][index % 3]
    values = {"company": company, "other": other, "start": 2018 + index % 4, "end": 2016 + index % 3, "duration": 8 + index % 3, "role": ["Data Analyst", "Engineer", "Product Designer"][index % 3], "skill": ["Python", "SQL", "Kubernetes", "Java"][index % 4], "degree": ["BSc Computer Science", "MSc Information Systems"][index % 2], "university": ["Harbor University", "Valley Institute"][index % 2], "cert": ["Cloud Practitioner", "Data Engineering Certificate"][index % 2], "project": ["Atlas Dashboard", "Beacon Migration"][index % 2]}
    context_sectors = ["retail analytics", "healthcare operations", "education technology", "public services", "logistics", "financial operations", "media production", "manufacturing"]
    context_projects = ["Atlas", "Beacon", "Cedar", "Delta", "Evergreen", "Harbor", "Indigo", "Juniper", "Kite", "Lumen"]
    context = f"Context note: {context_sectors[index % len(context_sectors)]} team; review month {(index * 7) % 12 + 1}; project alias {context_projects[index % len(context_projects)]}-{index % 31:02d}."
    text = template.format(**values) + " " + context
    phrases = [value for key, value in values.items() if isinstance(value, str) and value in text]
    claims = []
    used = defaultdict(int)
    for phrase in phrases[:3]:
        start = text.index(phrase, used[phrase])
        used[phrase] = start + len(phrase)
        claims.append({"text": phrase, "start": start, "end": start + len(phrase), "subject": "fictional_candidate", "predicate": "claims"})
    return {"schema_version": "cv_integrity_dataset_v2", "record_id": f"integrity:{index:05d}", "document_group_id": f"integrity_candidate:{index // 10:04d}", "template_family": f"{family}:v{index % 4}", "source_type": "synthetic_generated", "label_status": "synthetic_development", "human_label": False, "evaluation_eligible": False, "split": stable_split(f"integrity_candidate:{index // 10:04d}"), "text": text, "claims": claims, "relation": relation, "category": family, "reason_code": reason, "verification_status": "human_review_required", "review_required": True}


def make_integrity_dataset(out_dir: Path, count: int = 5000) -> dict:
    rows = [integrity_record(index) for index in range(count)]
    path = out_dir / "cv_integrity_development_v2.jsonl"
    digest = write_jsonl(path, rows)
    return {"path": path, "records": len(rows), "sha256": digest, "split_counts": dict(Counter(row["split"] for row in rows)), "relation_counts": dict(Counter(row["relation"] for row in rows)), "category_counts": dict(Counter(row["category"] for row in rows))}


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--candidate-input", type=Path, required=True)
    parser.add_argument("--onet-input", type=Path, required=True)
    parser.add_argument("--screening-output", type=Path, required=True)
    parser.add_argument("--integrity-output", type=Path, required=True)
    args = parser.parse_args()
    random.seed(SEED)
    args.screening_output.mkdir(parents=True, exist_ok=True)
    args.integrity_output.mkdir(parents=True, exist_ok=True)
    screening = make_screening_datasets(args.candidate_input, args.onet_input, args.screening_output)
    integrity = make_integrity_dataset(args.integrity_output)
    manifest = {"schema_version": "phase14c4_development_manifest_v1", "seed": SEED, "screening": screening, "integrity": integrity, "all_synthetic": True, "independent_evaluation_ready": False}
    manifest_path = args.screening_output.parent / "phase14c4_development_manifest_v1.json"
    manifest_path.write_text(json.dumps(manifest, indent=2, default=str) + "\n", encoding="utf-8")
    print(json.dumps(manifest, indent=2, default=str))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
