from pathlib import Path

import pytest

from app.config import Settings
from app.ml.experimental_registry import ExperimentalModelRegistry
from app.services.experimental_core_ai_service import ExperimentalCoreAIService, ExperimentalFeatureDisabled, ExperimentalInputError


def _settings(**overrides) -> Settings:
    values = {
        "experimental_core_ai_enabled": False,
        "experimental_screening_enabled": False,
        "experimental_integrity_enabled": False,
        "experimental_manifest_path": "evaluation/phase14g/manifests/frozen_model_manifest_v1.json",
    }
    values.update(overrides)
    return Settings(**values)


def test_experimental_registry_is_separate_and_not_production_qualified() -> None:
    registry = ExperimentalModelRegistry()
    assert registry.version == "independent_frozen_model_manifest_v1"
    assert registry.production_qualified is False
    assert "screening_fusion_hgb_phase14f3" in registry.identifiers()


def test_disabled_experimental_service_does_not_load_models() -> None:
    service = ExperimentalCoreAIService(settings_obj=_settings())
    with pytest.raises(ExperimentalFeatureDisabled):
        service.screen_resume_job("fictional resume", "fictional job")
    assert service.loader.status() == {}


def test_screening_feature_explanation_preserves_missing_values() -> None:
    service = ExperimentalCoreAIService(settings_obj=_settings(experimental_core_ai_enabled=True, experimental_screening_enabled=True))
    values = service._screening_features("Built Python services.", "Python engineer.", {"skills": ["Python"]}, {}, None, None)
    assert values["mandatory_skill_coverage"] is None
    assert values["education_relevance"] is None
    assert values["frozen_sbert_similarity"] is None
    assert values["lexical_similarity"] is None
    assert 0.0 <= values["missing_evidence_rate"] <= 1.0


def test_experimental_input_validation() -> None:
    service = ExperimentalCoreAIService(settings_obj=_settings(experimental_core_ai_enabled=True, experimental_screening_enabled=True))
    with pytest.raises(ExperimentalInputError):
        service.screen_resume_job("", "fictional job")

