from __future__ import annotations

import json
from pathlib import Path
from uuid import UUID

from fastapi import APIRouter, Depends, Query
from sqlalchemy import func, select, text
from sqlalchemy.orm import Session

from app.api.dependencies import require_roles
from app.config import settings
from app.database.session import engine, get_db
from app.ml.registry import ModelRegistry
from app.models import AuditLog, User
from app.schemas.admin import AuditLogRead, ModelMonitoringRead, SystemHealthRead

router = APIRouter(prefix="/api/v1/admin", tags=["administrator"])
ROOT = Path(__file__).resolve().parents[3]

_TRANSPARENCY_METADATA = {
    "resume_parsing_and_ner": ("constrained BERT NER + Viterbi decoding + regex", "ner_bert_v1"),
    "skill_normalization_and_extraction": ("taxonomy/contextual skill extraction", "skill_engine_v1"),
    "original_bert_matching": ("BERT sequence-classification matcher", "matching_bert_v1"),
    "contextual_bert_matching": ("context-aware BERT matcher", "matching_context_v1"),
    "fine_tuned_sentence_bert": ("fine-tuned Sentence-BERT encoder", "matching_sbert_v1_finetuned"),
    "frozen_sentence_bert": ("frozen Sentence-BERT encoder", "matching_sbert_v1_frozen"),
    "jd_requirement_classification": ("BERT JD requirement classifier", "jd_requirements_v1"),
    "match_scoring": ("weighted feature fusion", "match_scoring_v1"),
    "candidate_ranking": ("FAISS retrieval + neural pointwise ranking", "ranking_v1_neural_pointwise"),
    "resume_inconsistency_detection": ("rule-based chronology + experimental autoencoder", "anomaly_final_v1"),
    "job_recommendation": ("25% weighted skills + 75% rescaled frozen SBERT", "recommendation_hybrid_v1_tuned_fusion"),
    "skill_gap_analysis": ("contextual BERT possession/requirement classifiers", "skill_gap_v2"),
    "personalized_skill_development": ("curated skill knowledge graph + prerequisite ordering", "learning_roadmap_v1"),
}


def _sanitized_details(details: dict | None) -> dict:
    allowed = {"outcome", "status", "reason", "method", "route"}
    return {key: details[key] for key in allowed if details and key in details}


def _component_evidence(runtime: dict) -> list[dict]:
    rows = []
    for item in runtime.get("results", []):
        architecture, model_version = _TRANSPARENCY_METADATA.get(item.get("name", ""), ("Unavailable", "Unavailable"))
        rows.append({
            "name": item.get("name"),
            "architecture": architecture,
            "model_version": model_version,
            "dependencies": item.get("dependencies", []),
            "status": item.get("status"),
            "load_or_execution_seconds": item.get("load_or_execution_seconds"),
            "inference_seconds": item.get("inference_seconds"),
            "output_schema": item.get("output_schema"),
        })
    return rows


@router.get("/system-health", response_model=SystemHealthRead)
def system_health(_: User = Depends(require_roles("administrator")), session: Session = Depends(get_db)):
    database_status = "unavailable"
    migration_revision = None
    try:
        if engine is not None:
            with engine.connect() as connection:
                connection.execute(text("SELECT 1"))
                migration_revision = connection.execute(text("SELECT version_num FROM alembic_version LIMIT 1")).scalar()
                database_status = "ready"
    except Exception:
        database_status = "unavailable"
    try:
        registry = ModelRegistry()
        model_status = "ready" if all(registry.availability().values()) else "partial"
    except Exception:
        model_status = "unavailable"
    return SystemHealthRead(service=settings.app_name, application_version="0.1.0", service_status="ok", database_status=database_status, migration_revision=str(migration_revision) if migration_revision else None, model_runtime_status=model_status)


@router.get("/models", response_model=ModelMonitoringRead)
def model_monitoring(_: User = Depends(require_roles("administrator"))):
    registry = ModelRegistry()
    data = json.loads((ROOT / "MODEL_REGISTRY.json").read_text(encoding="utf-8"))
    runtime = json.loads((ROOT / data["runtime_verification"]["report"]).read_text(encoding="utf-8"))
    compatibility = json.loads((ROOT / data["runtime_verification"]["dependency_report"]).read_text(encoding="utf-8"))
    return ModelMonitoringRead(
        registry_version=registry.version,
        registered_count=registry.count,
        available_count=sum(registry.availability().values()),
        all_available=all(registry.availability().values()),
        runtime_verified_components=data["runtime_verification"].get("runtime_verified_components", []),
        runtime_failed_components=data["runtime_verification"].get("runtime_failed_components", []),
        selected_production_candidates=data.get("selected_production_candidates", []),
        experimental_alternatives=data.get("experimental_alternatives", []),
        runtime_examples_passed=int(runtime.get("summary", {}).get("passed", data["runtime_verification"].get("example_cases_passed", 0))),
        runtime_examples_total=int(runtime.get("summary", {}).get("total", data["runtime_verification"].get("example_cases_total", 0))),
        quality_qualification="research_prototype_review_required",
        skill_gap_qualified=False,
        component_evidence=_component_evidence(runtime),
        evaluation_dataset_type="fictional_short_text_runtime_examples",
        real_world_performance="unverified",
        limitations=data.get("missing_verification", []),
        compatibility_warnings=compatibility.get("warnings", []),
    )


@router.get("/audit-logs", response_model=list[AuditLogRead])
def audit_logs(offset: int = Query(0, ge=0), limit: int = Query(50, ge=1, le=100), action: str | None = Query(None, max_length=128), resource_type: str | None = Query(None, max_length=128), _: User = Depends(require_roles("administrator")), session: Session = Depends(get_db)):
    conditions = []
    if action:
        conditions.append(AuditLog.action == action)
    if resource_type:
        conditions.append(AuditLog.resource_type == resource_type)
    rows = list(session.scalars(select(AuditLog).where(*conditions).order_by(AuditLog.created_at.desc()).offset(offset).limit(limit)).all())
    return [AuditLogRead(id=row.id, actor_user_id=row.actor_user_id, action=row.action, resource_type=row.resource_type, resource_id=row.resource_id, details=_sanitized_details(row.details), created_at=row.created_at) for row in rows]
