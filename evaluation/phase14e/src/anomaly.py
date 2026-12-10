from __future__ import annotations

import importlib.util
from pathlib import Path
from typing import Any


def load_existing_chronology_detector(model_dir: Path):
    """Load the unchanged Phase 12H detector for research comparison only."""
    source = model_dir / "inference.py"
    spec = importlib.util.spec_from_file_location("phase14e_existing_anomaly", source)
    if spec is None or spec.loader is None:
        raise RuntimeError("Existing chronology module could not be loaded")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module.ChronologyDetector(model_dir)


def existing_autoencoder_probe(model_dir: Path, rows: list[dict[str, Any]]) -> dict[str, Any]:
    detector = load_existing_chronology_detector(model_dir)
    outputs = []
    for row in rows:
        outputs.append(detector.predict(row.get("start"), row.get("end"), row.get("claimed_years")))
    return {"artifact": str(model_dir / "autoencoder.pt"), "records": len(outputs), "outputs": outputs, "status": "executed"}

