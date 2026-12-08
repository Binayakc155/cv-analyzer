from __future__ import annotations

import importlib.util
import time
from pathlib import Path
from threading import BoundedSemaphore

import numpy as np
import psutil
import torch
from sentence_transformers import SentenceTransformer
from transformers import AutoModelForSequenceClassification, AutoTokenizer

from app.ml.loader import LazyModelLoader
from app.services.skill_service import analyze_text

ROOT = Path(__file__).resolve().parents[2]
_loader = LazyModelLoader()
_slots = BoundedSemaphore(1)


def _load(path: Path):
    spec = importlib.util.spec_from_file_location(path.stem, path)
    if spec is None or spec.loader is None:
        raise RuntimeError(f"Cannot load {path}")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def _bert_factory(directory: str):
    path = ROOT / directory
    return AutoTokenizer.from_pretrained(path, local_files_only=True), AutoModelForSequenceClassification.from_pretrained(path, local_files_only=True).to("cpu").eval()


def _sbert_factory(directory: str):
    return SentenceTransformer(str(ROOT / directory), device="cpu")


def _bert_label(directory: str, resume: str, job: str) -> dict:
    tokenizer, model = _loader.get(directory, lambda: _bert_factory(directory))
    encoded = tokenizer(resume, job, return_tensors="pt", truncation=True, max_length=512)
    with torch.inference_mode():
        logits = model(**encoded).logits
    probabilities = torch.softmax(logits, dim=-1)[0].tolist()
    label_id = int(torch.argmax(logits, dim=-1)[0])
    return {"label": model.config.id2label.get(label_id, str(label_id)), "probabilities": probabilities, "review_required": True, "prototype_only": True}


def analyze_match(resume_text: str, job_text: str, *, mode: str = "fast") -> dict:
    started = time.perf_counter()
    rss_before = psutil.Process().memory_info().rss / (1024 * 1024)
    with _slots:
        resume_skills = analyze_text(resume_text, mode=mode, document_type="resume")
        jd_skills = analyze_text(job_text, mode=mode, document_type="job_description")
        requirements_module = _load(ROOT / "models/jd_requirements_v1/requirements.py")
        requirements = []
        for item in jd_skills["evidence"]:
            if item.get("skill_id"):
                category = requirements_module.classify(job_text, item["start"], item["end"])
                requirements.append({"skill_id": item["skill_id"], "canonical_name": item["canonical_name"], "category": category, "evidence": item["term"], "start": item["start"], "end": item["end"], "review_required": category == "unspecified"})
        positive = {x["skill_id"] for x in resume_skills["skills"] if x["positive_claim"]}
        mandatory = {x["skill_id"] for x in requirements if x["category"] == "mandatory"}
        preferred = {x["skill_id"] for x in requirements if x["category"] == "preferred"}
        semantic_model = _loader.get("matching_sbert_v1/frozen_encoder", lambda: _sbert_factory("models/matching_sbert_v1/frozen_encoder"))
        vectors = semantic_model.encode([resume_text, job_text], normalize_embeddings=True, show_progress_bar=False)
        semantic_similarity = float(np.dot(vectors[0], vectors[1]))
        original = _bert_label("models/matching_bert_v1/best_model", resume_text, job_text)
        contextual = _bert_label("models/matching_context_v1/best_model", resume_text, job_text)
    label = contextual["label"]
    rss_after = psutil.Process().memory_info().rss / (1024 * 1024)
    return {"classification": label, "resume_skills": resume_skills, "requirements": requirements, "coverage": {"mandatory": (len(positive & mandatory) / len(mandatory)) if mandatory else None, "preferred": (len(positive & preferred) / len(preferred)) if preferred else None}, "semantic_similarity": semantic_similarity, "original_bert": original, "contextual_bert": contextual, "model_disagreement": original["label"] != contextual["label"], "evidence_based_explanations": {"matched_skill_ids": sorted(positive & (mandatory | preferred)), "unconfirmed_mandatory_skill_ids": sorted(mandatory - positive)}, "review_required": True, "prototype_only": True, "model_versions": {"skill": "skill_engine_v1", "semantic": "matching_sbert_v1_frozen", "original": "matching_bert_v1", "contextual": "matching_context_v1"}, "timing": {"total_seconds": round(time.perf_counter() - started, 4), "rss_before_mb": round(rss_before, 2), "rss_after_mb": round(rss_after, 2), "rss_delta_mb": round(rss_after - rss_before, 2)}}
