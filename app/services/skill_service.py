from __future__ import annotations

import importlib.util
import time
from pathlib import Path
from threading import BoundedSemaphore

import pandas as pd
from sqlalchemy import func, or_, select
from sqlalchemy.orm import Session

from app.ml.loader import LazyModelLoader
from app.models import Job, JobSkill, Resume, ResumeExtraction, ResumeSkill, Skill

ROOT = Path(__file__).resolve().parents[2]
_loader = LazyModelLoader()
_slots = BoundedSemaphore(1)


def _load_module(name: str, path: Path):
    spec = importlib.util.spec_from_file_location(name, path)
    if spec is None or spec.loader is None:
        raise RuntimeError(f"Cannot load local module: {path}")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def taxonomy_records() -> tuple[list[dict], list[dict]]:
    base = ROOT / "models/skill_normalizer_v1"
    skills = pd.read_parquet(base / "skills.parquet").to_dict("records")
    aliases = pd.read_parquet(base / "aliases.parquet").to_dict("records")
    return skills, aliases


def sync_taxonomy(session: Session) -> dict[str, int | str]:
    skills, _ = taxonomy_records()
    for row in skills:
        existing = session.scalar(select(Skill).where(or_(Skill.skill_key == row["skill_id"], func.lower(Skill.canonical_name) == row["canonical_name"].casefold())))
        if existing is None:
            session.add(Skill(canonical_name=row["canonical_name"], skill_key=row["skill_id"], taxonomy_version="local_curated_v1", metadata_json={"category": row.get("category"), "source": row.get("source"), "status": row.get("status")}))
        else:
            existing.canonical_name = row["canonical_name"]
            existing.taxonomy_version = "local_curated_v1"
            existing.metadata_json = {"category": row.get("category"), "source": row.get("source"), "status": row.get("status")}
    session.flush()
    return {"canonical_count": len(skills), "alias_count": len(taxonomy_records()[1]), "taxonomy_version": "local_curated_v1"}


def get_engine():
    def factory():
        module = _load_module("phase12f_skill_engine", ROOT / "models/skill_engine_v1/skill_engine.py")
        return module.SkillEngine(ROOT)
    return _loader.get("skill_engine_v1", factory)


def analyze_text(text: str, *, mode: str, document_type: str) -> dict:
    started = time.perf_counter()
    with _slots:
        result = get_engine().analyze(text, mode=mode, document_type=document_type)
    result["model_version"] = "skill_engine_v1"
    result["timing"] = {"total_seconds": round(time.perf_counter() - started, 4)}
    return result


def persist_resume_skills(session: Session, resume: Resume, result: dict) -> None:
    session.query(ResumeSkill).filter(ResumeSkill.resume_id == resume.id).delete(synchronize_session=False)
    for row in result["skills"]:
        skill = session.scalar(select(Skill).where(Skill.skill_key == row["skill_id"]))
        if skill is None:
            continue
        session.add(ResumeSkill(resume_id=resume.id, skill_id=skill.id, status=row["status"], evidence={"model_version": result["model_version"], "evidence_count": row["evidence_count"], "positive_claim": row["positive_claim"], "review_required": row["review_required"]}))
    session.flush()


def persist_job_requirements(session: Session, job: Job, result: dict) -> None:
    session.query(JobSkill).filter(JobSkill.job_id == job.id).delete(synchronize_session=False)
    for row in result["requirements"]:
        skill = session.scalar(select(Skill).where(Skill.skill_key == row["skill_id"]))
        if skill is None:
            continue
        session.add(JobSkill(job_id=job.id, skill_id=skill.id, requirement_type=row["category"], verification_status="review_required" if row["review_required"] else "unverified"))
    session.flush()


def resume_text(session: Session, resume_id) -> tuple[Resume, str]:
    resume = session.get(Resume, resume_id)
    if resume is None:
        raise LookupError("Resume not found")
    extraction = session.scalar(select(ResumeExtraction).where(ResumeExtraction.resume_id == resume.id))
    if extraction is None or not extraction.extracted_text:
        raise LookupError("Resume must be extracted before skill analysis")
    return resume, extraction.extracted_text
