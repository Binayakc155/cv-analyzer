from __future__ import annotations

import gc
import json
import sys
import time
from pathlib import Path

import psutil

ROOT = Path(__file__).resolve().parents[3]
PROCESS = psutil.Process()


def main():
    result = {"schema_version": "screening_structured_component_probe_v1", "device": "cpu", "local_files_only": True, "components": {}}
    resume = "Alex Morgan\nBackend Engineer\nPython, Docker, SQL\nWorked at Example Systems from 2019 - 2022."
    job = "Backend Engineer. Python and Docker required; SQL preferred."
    started = time.perf_counter()
    try:
        sys.path.insert(0, str(ROOT))
        from models.skill_engine_v1.skill_engine import SkillEngine
        from models.jd_requirements_v1.requirements import classify
        engine = SkillEngine(ROOT)
        skill = engine.analyze(resume, mode="fast", document_type="resume")
        target = job.index("Python"); rule = classify(job, target, target + len("Python"))
        result["components"]["contextual_skill_possession"] = {"status": "passed", "skill_count": len(skill["skills"]), "evidence_count": len(skill["evidence"]), "review_required": skill["review_required"], "prototype_only": skill["prototype_only"]}
        result["components"]["requirement_rule_classification"] = {"status": "passed", "classification": rule, "evidence_offset_validated": job[target:target + len("Python")] == "Python"}
    except Exception as exc:
        result["components"]["contextual_skill_possession"] = {"status": "failed", "error_type": type(exc).__name__, "error": str(exc)}
    gc.collect()
    ner_started = time.perf_counter(); before = PROCESS.memory_info().rss
    try:
        from models.ner_pipeline_v1.pipeline import ResumeExtractor
        extractor = ResumeExtractor(ROOT / "models/ner_bert_v1/best_model", device="cpu")
        output = extractor.extract(resume)
        result["components"]["constrained_bert_ner"] = {"status": "passed", "entity_count": len(output["entities"]), "field_categories": sorted(output["fields"]), "review_required": output["review_required"], "inference_seconds": round(time.perf_counter() - ner_started, 4), "rss_delta_bytes": PROCESS.memory_info().rss - before, "offsets_validated": all(0 <= item["start"] < item["end"] <= len(resume) and resume[item["start"]:item["end"]] == item["text"] for item in output["entities"])}
    except Exception as exc:
        result["components"]["constrained_bert_ner"] = {"status": "failed", "error_type": type(exc).__name__, "error": str(exc), "inference_seconds": round(time.perf_counter() - ner_started, 4)}
    result["total_seconds"] = round(time.perf_counter() - started, 4)
    print(json.dumps(result, indent=2))
    out = ROOT / "reports/screening_structured_component_probe_v1.json"; out.write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")


if __name__ == "__main__": main()
