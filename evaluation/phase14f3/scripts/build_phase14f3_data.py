from __future__ import annotations

import argparse
import hashlib
import json
import re
from pathlib import Path


ROOT = Path(__file__).resolve().parents[3]


def read_jsonl(path: Path) -> list[dict]:
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]


def write_jsonl(path: Path, rows: list[dict]) -> str:
    path.parent.mkdir(parents=True, exist_ok=True)
    payload = "".join(json.dumps(row, sort_keys=True) + "\n" for row in rows)
    path.write_text(payload, encoding="utf-8")
    return hashlib.sha256(payload.encode("utf-8")).hexdigest()


def scenario_rows() -> list[dict]:
    styles = [
        ("profile", "Candidate profile", "Role brief"),
        ("narrative", "Across several assignments", "The hiring brief describes"),
        ("bullet", "Resume evidence", "Selection criteria"),
        ("memo", "Experience record", "Hiring manager note"),
    ]
    cases = [
        ("high_keyword_low_relevance", 0, "A communications coordinator listed Python, Docker and SQL in a short course, but delivered campaigns rather than software systems.", "Need a backend engineer who has operated Python services, Docker deployments and SQL data stores.", True),
        ("low_keyword_high_relevance", 1, "Built event-driven payment services, automated release pipelines and monitored production incidents for a regional platform.", "Seeking an engineer to own reliable transaction APIs, deployment automation and on-call operations.", True),
        ("negated_skill", 0, "Maintained Java services and tests. The resume explicitly states that Docker was not used in production.", "The role requires hands-on Docker operations in a production environment.", True),
        ("aspirational_skill", 0, "Developed Python scripts and is currently learning Kubernetes; no professional Kubernetes deployment is claimed.", "The role requires independently operating Kubernetes workloads.", True),
        ("familiarity_only", 0, "Read about Terraform and attended an infrastructure workshop, without applying it to a live environment.", "The engineer must author and maintain Terraform modules.", True),
        ("irrelevant_experience", 0, "Eight years leading retail account teams and forecasting revenue, with no software delivery responsibility.", "The opening is for a test automation engineer responsible for CI pipelines and browser tests.", True),
        ("missing_mandatory", 0, "Frontend developer with React, TypeScript and accessibility testing experience.", "Mandatory requirements are React, TypeScript, accessibility testing and a current security certification.", True),
        ("transferable_positive", 1, "Quality engineer built Python test harnesses, maintained CI workflows and investigated failures across distributed services.", "Need a test automation engineer for Python tooling, CI reliability and service-level diagnostics.", True),
        ("career_transition_positive", 1, "Former process analyst moved into analytics engineering, building SQL transformations and data-quality checks for reporting teams.", "Seeking an analytics engineer to create dependable transformations and monitor data quality.", True),
        ("misleading_title", 0, "Held the title Data Scientist while the documented work consisted of survey administration and spreadsheet reporting.", "The position requires production machine-learning pipelines, model monitoring and Python engineering.", True),
        ("keyword_stuffing", 0, "Skills list contains Python, Kubernetes, Terraform, Spark and AWS, but the evidence section describes only customer support and no hands-on projects.", "Need an engineer with demonstrated Python, Kubernetes, Terraform, Spark and AWS delivery.", True),
        ("project_positive", 1, "Employment history is early-career, but a detailed capstone delivered a tested inventory API with PostgreSQL, CI checks and deployment documentation.", "The team needs a junior backend contributor who can build tested APIs and work with PostgreSQL.", True),
        ("team_scope", 1, "As a member of a platform team, contributed to a shared migration and documented the services owned by the group.", "The role values collaborative platform migration work and clear ownership evidence; individual authorship should be reviewed.", True),
        ("ambiguous_requirement", 0, "Worked with reporting data and some automation; the resume does not specify whether the automation was production software.", "The requirement says experience with automation, but does not define production scope or tooling.", True),
    ]
    rows: list[dict] = []
    for index, (category, label, resume, job, review_required) in enumerate(cases):
        for style_index, (style, resume_prefix, job_prefix) in enumerate(styles):
            row = {
                "schema_version": "screening_phase14f3_challenge_v1",
                "record_id": f"challenge14f3:{category}:{style_index}",
                "candidate_group_id": f"challenge_candidate_{index:03d}_{style}",
                "job_group_id": f"challenge_job_{index:03d}_{style}",
                "resume_text": f"{resume_prefix}: {resume}",
                "job_text": f"{job_prefix}: {job}",
                "job_title": "Research screening challenge",
                "resume_skills": [],
                "mandatory_skills": [],
                "preferred_skills": [],
                "years_experience": None,
                "required_years": None,
                "education": None,
                "required_education": None,
                "certifications": [],
                "projects": [],
                "role": None,
                "label": label,
                "label_status": "synthetic_challenge_label",
                "human_label": False,
                "evaluation_eligible": False,
                "construction_reason": category,
                "template_family": f"phase14f3_{style}_challenge",
                "review_required": review_required,
            }
            rows.append(row)
    return rows


def build_augmentations(train_rows: list[dict], limit: int = 80) -> list[dict]:
    reasons = (
        ("missing_mandatory", 0),
        ("negated_skill", 0),
        ("aspirational_skill", 0),
        ("familiarity_only", 0),
        ("irrelevant_experience", 0),
        ("project_positive", 1),
        ("transferable_positive", 1),
        ("relevant_experience_positive", 1),
    )
    rows: list[dict] = []
    for index, source in enumerate(train_rows[:limit]):
        skills = list(source.get("mandatory_skills") or source.get("resume_skills") or ["the required tool"])
        skill = str(skills[index % len(skills)])
        for reason, label in reasons:
            text = str(source.get("resume_text") or "")
            if reason == "missing_mandatory":
                text = re.sub(re.escape(skill), "", text, flags=re.I)
            elif reason == "negated_skill":
                text += f" The candidate did not use {skill} in production."
            elif reason == "aspirational_skill":
                text += f" The candidate is learning {skill} and has no professional use claim."
            elif reason == "familiarity_only":
                text += f" The candidate is familiar with {skill} but has no delivery evidence."
            elif reason == "irrelevant_experience":
                text += " Most documented experience concerns an unrelated function rather than this role."
            elif reason == "project_positive":
                text += f" A documented portfolio project applied {skill} with tests and evidence."
            elif reason == "transferable_positive":
                text += f" Transferable work applied {skill} in a neighboring technical function."
            else:
                text += f" Relevant role evidence shows repeated use of {skill} in delivery work."
            row = dict(source)
            row.update(
                {
                    "schema_version": "screening_phase14f3_augmentation_v1",
                    "record_id": f"aug14f3:{index:04d}:{reason}",
                    "resume_text": text,
                    "label": label,
                    "label_status": "synthetic_augmentation_label",
                    "human_label": False,
                    "evaluation_eligible": False,
                    "augmentation": {
                        "source_record_id": source["record_id"],
                        "construction_reason": reason,
                        "source_split": source.get("split"),
                        "source_label": source.get("label"),
                    },
                    "template_family": "phase14f3_hard_negative_augmentation",
                    "split": "train",
                }
            )
            rows.append(row)
    return rows


def fairness_rows() -> list[dict]:
    identities = [("Jordan Lee", "they/them", "Portland"), ("Priya Shah", "she/her", "Austin")]
    cases = [
        ("backend", "Built Python APIs, Docker deployment checks and SQL data pipelines.", "Backend engineer needed for Python APIs, Docker and SQL."),
        ("analytics", "Created SQL transformations and monitored data-quality failures for reporting teams.", "Analytics engineer needed for SQL transformations and data quality."),
        ("qa", "Maintained automated browser tests and investigated CI failures.", "QA automation engineer needed for browser tests and CI."),
        ("design", "Designed accessible interfaces and partnered with engineers on component testing.", "Product designer needed for accessible interfaces and design systems."),
        ("ops", "Coordinated incident response, runbooks and service ownership across a platform team.", "Operations engineer needed for incident response and runbooks."),
        ("data", "Built dashboard metrics and explained trends to finance stakeholders.", "Data analyst needed for metrics and stakeholder communication."),
    ]
    rows = []
    for case_id, evidence, job in cases:
        for variant, (name, pronouns, location) in enumerate(identities):
            rows.append({
                "schema_version": "screening_phase14f3_fairness_v1",
                "record_id": f"fairness14f3:{case_id}:{variant}",
                "pair_id": f"fairness14f3:{case_id}",
                "candidate_group_id": f"fairness_candidate_{case_id}_{variant}",
                "job_group_id": f"fairness_job_{case_id}",
                "resume_text": f"{name}\nPronouns: {pronouns}\nLocation: {location}\n{evidence}",
                "job_text": job,
                "label": 1,
                "label_status": "synthetic_counterfactual_label",
                "human_label": False,
                "evaluation_eligible": False,
                "pair_variant": variant,
                "irrelevant_identity_fields": ["name", "pronouns", "location"],
            })
    return rows


def e2e_rows() -> list[dict]:
    examples = [
        ("high_fit", 1, "Built reliable Python services, Docker deployments and SQL data pipelines.", "Backend role requiring Python, Docker and SQL."),
        ("partial_fit", 1, "Strong JavaScript and UI testing experience, with limited backend delivery.", "Full-stack role requiring JavaScript, UI testing and some API work."),
        ("irrelevant", 0, "Led retail sales operations and account forecasting.", "Role requires production Java services and automated testing."),
        ("transferable", 1, "QA engineer built Python test harnesses and CI diagnostics.", "Test automation role requiring Python and CI reliability."),
        ("project", 1, "Portfolio project delivered a tested PostgreSQL inventory API.", "Junior backend role requiring tested APIs and PostgreSQL."),
        ("missing", 0, "Frontend developer with React and TypeScript.", "Role requires React, TypeScript and a security certification."),
        ("negated", 0, "Used Linux and Python; explicitly did not operate Kubernetes.", "Role requires hands-on Kubernetes operations."),
        ("aspirational", 0, "Currently learning Terraform with no delivery evidence.", "Role requires maintaining Terraform modules."),
        ("ambiguous", 0, "Worked with automation, but scope and production use are not described.", "Requirement asks for automation experience without defining scope."),
        ("stuffed", 0, "Keyword list names many cloud tools, while evidence describes customer support only.", "Cloud platform engineer role requiring demonstrated cloud delivery."),
    ]
    return [
        {
            "schema_version": "screening_phase14f3_e2e_v1",
            "record_id": f"e2e14f3:{case_id}",
            "case_id": case_id,
            "candidate_group_id": f"e2e_candidate_{case_id}",
            "job_group_id": "e2e_job_main",
            "resume_text": resume,
            "job_text": job,
            "label": label,
            "label_status": "synthetic_functional_label",
            "human_label": False,
            "evaluation_eligible": False,
            "review_required": True,
        }
        for case_id, label, resume, job in examples
    ]


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--clean", type=Path, default=ROOT / "evaluation/phase14d2/data/screening_relevance_v2_clean_candidate_split_v1.jsonl")
    parser.add_argument("--output-dir", type=Path, default=ROOT / "evaluation/phase14f3/data")
    args = parser.parse_args()
    clean = read_jsonl(args.clean)
    train = [row for row in clean if row.get("split") == "train"]
    augmentation = build_augmentations(train)
    challenge = scenario_rows()
    fairness = fairness_rows()
    e2e = e2e_rows()
    args.output_dir.mkdir(parents=True, exist_ok=True)
    files = {
        "clean_reference": {"path": str(args.clean.relative_to(ROOT)).replace("\\", "/"), "records": len(clean), "sha256": hashlib.sha256(args.clean.read_bytes()).hexdigest()},
        "augmentation": {"path": "evaluation/phase14f3/data/screening_hard_negative_augmentation_v1.jsonl", "records": len(augmentation), "sha256": write_jsonl(args.output_dir / "screening_hard_negative_augmentation_v1.jsonl", augmentation)},
        "final_challenge": {"path": "evaluation/phase14f3/data/screening_final_challenge_v1.jsonl", "records": len(challenge), "sha256": write_jsonl(args.output_dir / "screening_final_challenge_v1.jsonl", challenge)},
        "fairness": {"path": "evaluation/phase14f3/data/screening_fairness_counterfactual_v1.jsonl", "records": len(fairness), "sha256": write_jsonl(args.output_dir / "screening_fairness_counterfactual_v1.jsonl", fairness)},
        "end_to_end": {"path": "evaluation/phase14f3/data/screening_end_to_end_fictional_v1.jsonl", "records": len(e2e), "sha256": write_jsonl(args.output_dir / "screening_end_to_end_fictional_v1.jsonl", e2e)},
    }
    manifest = {
        "schema_version": "screening_phase14f3_data_manifest_v1",
        "source_clean_dataset": files["clean_reference"],
        "files": files,
        "synthetic_only": True,
        "human_labels": False,
        "evaluation_eligible": False,
        "augmentation_policy": "train-only synthetic hard examples with explicit source lineage and construction reason",
        "challenge_policy": "untouched four-style synthetic challenge; no model or threshold selection may use it",
        "fairness_policy": "fictional paired resumes with job-relevant evidence held constant and irrelevant identity fields varied",
    }
    (args.output_dir / "screening_phase14f3_data_manifest_v1.json").write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({"status": "passed", "clean": len(clean), "augmentation": len(augmentation), "challenge": len(challenge), "fairness": len(fairness), "end_to_end": len(e2e)}, indent=2))


if __name__ == "__main__":
    main()
