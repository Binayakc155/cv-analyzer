from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, ConfigDict


class AuditLogRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: UUID
    actor_user_id: UUID | None
    action: str
    resource_type: str
    resource_id: UUID | None
    details: dict
    created_at: datetime


class ModelMonitoringRead(BaseModel):
    registry_version: str
    registered_count: int
    available_count: int
    all_available: bool
    runtime_verified_components: list[str]
    runtime_failed_components: list[str]
    selected_production_candidates: list[str]
    experimental_alternatives: list[str]
    runtime_examples_passed: int
    runtime_examples_total: int
    quality_qualification: str
    skill_gap_qualified: bool
    component_evidence: list[dict]
    evaluation_dataset_type: str
    real_world_performance: str
    limitations: list[str]
    compatibility_warnings: list[str]


class SystemHealthRead(BaseModel):
    service: str
    application_version: str
    service_status: str
    database_status: str
    migration_revision: str | None
    model_runtime_status: str
