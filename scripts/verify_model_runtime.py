"""Offline, CPU-only runtime verification for the transferred research prototypes."""

from __future__ import annotations

import gc
import importlib.metadata
import importlib.util
import json
import os
import sys
import time
import traceback
from pathlib import Path
from typing import Any, Callable

import psutil

os.environ.setdefault("HF_HUB_OFFLINE", "1")
os.environ.setdefault("TRANSFORMERS_OFFLINE", "1")
os.environ.setdefault("HF_DATASETS_OFFLINE", "1")
os.environ.setdefault("TOKENIZERS_PARALLELISM", "false")

ROOT = Path(__file__).resolve().parents[1]
PROCESS = psutil.Process()
RESUME = "Python developer with 4 years of experience using Python, SQL, and FastAPI."
JD = "Python and SQL are required. FastAPI experience is preferred."


def rss_mb() -> float:
    return round(PROCESS.memory_info().rss / (1024 * 1024), 2)


def load_module(name: str, path: Path) -> Any:
    spec = importlib.util.spec_from_file_location(name, path)
    if spec is None or spec.loader is None:
        raise ImportError(f"Cannot import {path}")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def schema(value: Any) -> Any:
    if isinstance(value, dict):
        return {str(key): schema(item) for key, item in list(value.items())[:50]}
    if isinstance(value, (list, tuple)):
        return {"type": "list", "length": len(value), "item": schema(value[0]) if value else None}
    if hasattr(value, "shape"):
        return {"type": type(value).__name__, "shape": list(value.shape)}
    return type(value).__name__


def versions() -> dict[str, str]:
    names = ("torch", "transformers", "sentence-transformers", "scikit-learn", "numpy", "pandas", "pyarrow", "faiss-cpu", "joblib", "safetensors", "pypdf", "python-docx")
    return {name: importlib.metadata.version(name) for name in names}


def run_case(name: str, dependencies: list[str], action: Callable[[], Any]) -> dict[str, Any]:
    before = rss_mb()
    started = time.perf_counter()
    result: dict[str, Any] = {"name": name, "dependencies": dependencies, "status": "failed", "rss_before_mb": before}
    try:
        loaded_at = time.perf_counter()
        value = action()
        completed = time.perf_counter()
        result.update({
            "status": "passed",
            "load_or_execution_seconds": round(loaded_at - started, 4),
            "inference_seconds": round(completed - loaded_at, 4),
            "rss_after_mb": rss_mb(),
            "output_schema": schema(value),
        })
    except Exception as exc:
        result.update({
            "error_type": type(exc).__name__,
            "error": str(exc),
            "traceback_tail": traceback.format_exc().splitlines()[-8:],
            "rss_after_mb": rss_mb(),
        })
    finally:
        gc.collect()
        try:
            import torch

            if torch.cuda.is_available():
                torch.cuda.empty_cache()
        except Exception:
            pass
    return result


def main() -> int:
    results: list[dict[str, Any]] = []

    def ner() -> Any:
        module = load_module("runtime_ner_pipeline", ROOT / "models/ner_pipeline_v1/pipeline.py")
        extractor = module.ResumeExtractor(ROOT / "models/ner_bert_v1/best_model", device="cpu")
        return {"parsed_text": module.read_document, "extraction": extractor.extract(RESUME)}

    def skills() -> Any:
        module = load_module("runtime_skill_engine", ROOT / "models/skill_engine_v1/skill_engine.py")
        return module.SkillEngine(ROOT).analyze(RESUME, mode="fast", document_type="resume")

    def bert_match(path: str) -> Any:
        import torch
        from transformers import AutoModelForSequenceClassification, AutoTokenizer

        directory = ROOT / path
        tokenizer = AutoTokenizer.from_pretrained(directory, local_files_only=True)
        model = AutoModelForSequenceClassification.from_pretrained(directory, local_files_only=True).to("cpu").eval()
        encoded = tokenizer(RESUME, JD, return_tensors="pt", truncation=True, max_length=128)
        with torch.inference_mode():
            output = model(**encoded)
        return {"logits_shape": list(output.logits.shape), "id2label": model.config.id2label}

    def sbert(path: str) -> Any:
        from sentence_transformers import SentenceTransformer

        model = SentenceTransformer(str(ROOT / path), device="cpu")
        embeddings = model.encode([RESUME, JD], normalize_embeddings=True, show_progress_bar=False)
        return {"embedding_shape": list(embeddings.shape), "norms": [float((row * row).sum() ** 0.5) for row in embeddings]}

    def jd_requirements() -> Any:
        import torch
        from transformers import AutoModelForSequenceClassification, AutoTokenizer

        module = load_module("runtime_jd_rules", ROOT / "models/jd_requirements_v1/requirements.py")
        directory = ROOT / "models/jd_requirements_v1/best_model"
        tokenizer = AutoTokenizer.from_pretrained(directory, local_files_only=True)
        model = AutoModelForSequenceClassification.from_pretrained(directory, local_files_only=True).to("cpu").eval()
        encoded = tokenizer(JD, return_tensors="pt", truncation=True, max_length=128)
        with torch.inference_mode():
            output = model(**encoded)
        return {"rule": module.classify(JD, 0, 6), "logits_shape": list(output.logits.shape), "id2label": model.config.id2label}

    def scoring() -> Any:
        skill_module = load_module("runtime_scoring_skills", ROOT / "models/skill_engine_v1/skill_engine.py")
        rule_module = load_module("runtime_scoring_rules", ROOT / "models/jd_requirements_v1/requirements.py")
        score_module = load_module("runtime_score", ROOT / "models/matching_score_v1/scoring.py")
        skill_result = skill_module.SkillEngine(ROOT).analyze(RESUME, mode="fast", document_type="resume")
        requirements = [{"skill_id": item["skill_id"], "category": rule_module.classify(JD, 0, 6)} for item in skill_result["skills"]]
        return score_module.score(skill_result["skills"], requirements, cosine=0.8, context=0.5)

    def ranking() -> Any:
        module = load_module("runtime_ranking", ROOT / "models/ranking_engine_v1/ranking_engine.py")
        engine = module.RankingEngine(ROOT)
        return engine.rank(JD, [{"candidate_id": "c1", "text": RESUME}, {"candidate_id": "c2", "text": "Designer with Photoshop experience."}], top_k=2)

    def inconsistency() -> Any:
        module = load_module("runtime_anomaly", ROOT / "models/anomaly_final_v1/inference.py")
        detector = module.ChronologyDetector(ROOT / "models/anomaly_final_v1")
        return detector.predict(2020, 2024, 4)

    def recommendation() -> Any:
        module = load_module("runtime_recommendation", ROOT / "models/recommendation_final_v1/recommendation.py")
        engine = module.RecommendationEngine(ROOT, device="cpu")
        engine.prepare([{"job_id": "j1", "jd": JD}, {"job_id": "j2", "jd": "HTML and CSS design required."}])
        return engine.recommend(RESUME, top_k=2)

    def gap() -> Any:
        module = load_module("runtime_gap", ROOT / "models/skill_gap_hybrid_v3/skill_gap.py")
        return module.HybridGap(ROOT, device="cpu").analyze(RESUME, JD, mode="bert")

    def roadmap() -> Any:
        gap_module = load_module("runtime_gap_for_roadmap", ROOT / "models/skill_gap_hybrid_v3/skill_gap.py")
        roadmap_module = load_module("runtime_roadmap", ROOT / "models/skill_development_v1/roadmap.py")
        gap_result = gap_module.HybridGap(ROOT, device="cpu").analyze(RESUME, JD, mode="bert")
        return roadmap_module.roadmap(gap_result)

    results.append(run_case("resume_parsing_and_ner", ["torch", "transformers", "pypdf", "python-docx"], ner))
    results.append(run_case("skill_normalization_and_extraction", ["pandas", "pyarrow"], skills))
    results.append(run_case("original_bert_matching", ["torch", "transformers"], lambda: bert_match("models/matching_bert_v1/best_model")))
    results.append(run_case("contextual_bert_matching", ["torch", "transformers"], lambda: bert_match("models/matching_context_v1/best_model")))
    results.append(run_case("fine_tuned_sentence_bert", ["torch", "sentence-transformers"], lambda: sbert("models/matching_sbert_v1/finetuned_encoder")))
    results.append(run_case("frozen_sentence_bert", ["torch", "sentence-transformers"], lambda: sbert("models/matching_sbert_v1/frozen_encoder")))
    results.append(run_case("jd_requirement_classification", ["torch", "transformers"], jd_requirements))
    results.append(run_case("match_scoring", ["pandas"], scoring))
    results.append(run_case("candidate_ranking", ["torch", "transformers", "sentence-transformers", "faiss-cpu", "scikit-learn", "joblib"], ranking))
    results.append(run_case("resume_inconsistency_detection", ["torch", "pandas", "joblib"], inconsistency))
    results.append(run_case("job_recommendation", ["torch", "sentence-transformers", "faiss-cpu", "pandas"], recommendation))
    results.append(run_case("skill_gap_analysis", ["torch", "transformers", "pandas", "pyarrow"], gap))
    results.append(run_case("personalized_skill_development", ["torch", "transformers", "pandas", "pyarrow"], roadmap))

    report = {
        "schema_version": "0.1",
        "generated_at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        "python": sys.version,
        "device": "cpu",
        "offline_flags": {key: os.environ.get(key) for key in ("HF_HUB_OFFLINE", "TRANSFORMERS_OFFLINE", "HF_DATASETS_OFFLINE")},
        "versions": versions(),
        "examples": {"resume": RESUME, "job_description": JD},
        "results": results,
        "summary": {
            "total": len(results),
            "passed": sum(item["status"] == "passed" for item in results),
            "failed": sum(item["status"] != "passed" for item in results),
            "runtime_verified_components": [item["name"] for item in results if item["status"] == "passed"],
        },
        "limitations": [
            "Research prototypes were tested on fictional short text only.",
            "Passing load/inference smoke tests does not validate research metrics or hiring suitability.",
            "No automatic candidate rejection or hiring probability is produced.",
        ],
    }
    output = ROOT / "reports/model_runtime_verification_v1.json"
    output.write_text(json.dumps(report, indent=2, default=str), encoding="utf-8")
    print(json.dumps(report["summary"], indent=2))
    return 0 if report["summary"]["failed"] == 0 else 1


if __name__ == "__main__":
    raise SystemExit(main())
