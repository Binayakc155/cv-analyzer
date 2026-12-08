from __future__ import annotations

import gc
import threading
import time
from pathlib import Path

import psutil

from app.ml.loader import LazyModelLoader
from app.ml.registry import ModelRegistry

_loader = LazyModelLoader()
_registry = ModelRegistry()
_extraction_slots = threading.BoundedSemaphore(1)


def _model_factory():
    from models.ner_pipeline_v1.pipeline import ResumeExtractor
    model_path = _registry.resolve("models/ner_bert_v1/best_model/config.json").parent
    return ResumeExtractor(model_path, device="cpu")


def extract_resume_text(text: str) -> dict:
    started = time.perf_counter()
    rss_before = psutil.Process().memory_info().rss / (1024 * 1024)
    with _extraction_slots:
        model = _loader.get("resume_ner_v1", _model_factory)
        extraction_started = time.perf_counter()
        output = model.extract(text)
    extraction_seconds = time.perf_counter() - extraction_started
    total_seconds = time.perf_counter() - started
    rss_after = psutil.Process().memory_info().rss / (1024 * 1024)
    output.update({
        "model_version": "ner_bert_v1",
        "model_provenance": {"artifact": "models/ner_bert_v1/best_model", "pipeline": "models/ner_pipeline_v1/pipeline.py", "device": "cpu"},
        "timing": {"extraction_seconds": round(extraction_seconds, 4), "total_seconds": round(total_seconds, 4), "rss_before_mb": round(rss_before, 2), "rss_after_mb": round(rss_after, 2)},
        "review_required": True,
    })
    gc.collect()
    return output
