from __future__ import annotations

import importlib.util
import threading
import time
from pathlib import Path
from typing import Any

import psutil

from app.ml.loader import LazyModelLoader
from app.ml.registry import ModelRegistry
from app.services.employment_record_service import prepare_employment_records

_registry = ModelRegistry()
_loader = LazyModelLoader()
_slot = threading.BoundedSemaphore(1)


def _detector_factory():
    path = _registry.resolve("models/anomaly_final_v1/inference.py")
    spec = importlib.util.spec_from_file_location("cv_analyzer_anomaly_runtime", path)
    if spec is None or spec.loader is None:
        raise RuntimeError("Anomaly inference module cannot be loaded")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module.ChronologyDetector(path.parent)


def _years(value: Any) -> float | None:
    if value is None:
        return None
    try:
        text = str(value)
        import re
        match = re.search(r"\d+(?:\.\d+)?", text)
        return float(match.group()) if match else None
    except (TypeError, ValueError):
        return None


def analyze_extraction(extracted: dict, reference_date=None) -> dict:
    started = time.perf_counter()
    rss_before = psutil.Process().memory_info().rss / (1024 * 1024)
    prepared = prepare_employment_records(extracted, reference_date)
    results = []
    with _slot:
        detector = _loader.get("anomaly_final_v1", _detector_factory)
        for record in prepared["records"]:
            start = record.get("start_date") or {}
            end = record.get("end_date") or {}
            start_year = start.get("year")
            end_year = end.get("year")
            claimed = _years(record.get("claimed_years"))
            output = detector.predict(start_year, end_year, claimed)
            output["record"] = record
            results.append(output)
    rule_flags = [r for r in results if r.get("rule_flag") is not None]
    rule_inconsistent = any(r.get("rule_flag") for r in rule_flags)
    experimental_flags = [r for r in results if r.get("experimental_flag") is not None]
    experimental_inconsistent = any(r.get("experimental_flag") for r in experimental_flags)
    if not results or any(r.get("status") in {"insufficient_data", "invalid_input"} for r in results):
        status = "insufficient_evidence"
    elif rule_inconsistent:
        status = "inconsistency_detected"
    elif experimental_inconsistent:
        status = "review_required"
    else:
        status = "no_inconsistency_detected"
    elapsed = time.perf_counter() - started
    return {
        "status": status,
        "review_required": True,
        "rule_engine": {"status": status, "inconsistency": rule_inconsistent, "records_checked": len(results)},
        "experimental_autoencoder": {"inconsistency": experimental_inconsistent, "records_checked": len(experimental_flags)},
        "model_disagreement": bool(rule_flags and experimental_flags and rule_inconsistent != experimental_inconsistent),
        "employment_records": prepared["records"],
        "record_results": results,
        "reference_date": prepared["reference_date"],
        "explanations": ["This is an observation requiring human verification; it is not evidence of fraud or an employment-history determination."],
        "warnings": prepared["warnings"],
        "timing": {"record_preparation_seconds": round(elapsed, 4), "total_seconds": round(elapsed, 4), "rss_before_mb": round(rss_before, 2), "rss_after_mb": round(psutil.Process().memory_info().rss / (1024 * 1024), 2)},
        "model_provenance": {"primary": "models/anomaly_final_v1/inference.py", "experimental_artifacts": ["models/anomaly_final_v1/autoencoder.pt", "models/anomaly_final_v1/autoencoder_config.joblib"], "device": "cpu"},
    }
