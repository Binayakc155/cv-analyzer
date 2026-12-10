from __future__ import annotations

import importlib.util
from pathlib import Path
from typing import Any


def load_existing_ner_pipeline(root: Path):
    source = root / "models/ner_pipeline_v1/pipeline.py"
    spec = importlib.util.spec_from_file_location("phase14e_existing_ner_pipeline", source)
    if spec is None or spec.loader is None:
        raise RuntimeError("Existing NER pipeline could not be loaded")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module.ResumeExtractor(root / "models/ner_bert_v1/best_model", device="cpu")


def run_existing_ner_probe(root: Path, text: str) -> dict[str, Any]:
    extractor = load_existing_ner_pipeline(root)
    result = extractor.extract(text)
    entities = result.get("entities", [])
    offsets_valid = all(text[item["start"]:item["end"]] == item["text"] for item in entities)
    return {"status": "passed", "entity_count": len(entities), "offsets_valid": offsets_valid, "labels": sorted({item.get("label") for item in entities}), "review_required": result.get("review_required"), "warnings": result.get("warnings", []), "model": "ner_bert_v1", "pipeline": "ner_pipeline_v1", "offline_local_only": True}

