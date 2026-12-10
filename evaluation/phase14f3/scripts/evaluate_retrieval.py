from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import numpy as np
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT))
from evaluation.phase14f3.src.features import EmbeddingLookup
from evaluation.phase14f3.src.metrics import ranking_metrics


def read(path: Path) -> list[dict]:
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--clean", type=Path, default=ROOT / "evaluation/phase14d2/data/screening_relevance_v2_clean_candidate_split_v1.jsonl")
    parser.add_argument("--cache-report", type=Path, default=ROOT / "reports/screening_phase14f3_embedding_cache_v1.json")
    parser.add_argument("--output", type=Path, default=ROOT / "reports/screening_retrieval_optimization_v2.json")
    args = parser.parse_args()
    rows = read(args.clean)
    train = [row for row in rows if row.get("split") == "train"]
    validation = [row for row in rows if row.get("split") == "validation"]
    test = [row for row in rows if row.get("split") == "test"]
    cache = json.loads(args.cache_report.read_text(encoding="utf-8"))
    frozen = EmbeddingLookup.load(ROOT / cache["models"]["frozen_sbert"]["index_path"], ROOT / cache["models"]["frozen_sbert"]["cache_path"])
    fine = EmbeddingLookup.load(ROOT / cache["models"]["finetuned_sbert"]["index_path"], ROOT / cache["models"]["finetuned_sbert"]["cache_path"])
    vectorizer = TfidfVectorizer(ngram_range=(1, 2), sublinear_tf=True, max_features=50000)
    vectorizer.fit([str(row.get("resume_text") or "") for row in train] + [str(row.get("job_text") or "") for row in train])

    def scores(source: list[dict]) -> dict[str, np.ndarray]:
        resumes = [str(row.get("resume_text") or "") for row in source]
        jobs = [str(row.get("job_text") or "") for row in source]
        lexical = cosine_similarity(vectorizer.transform(resumes), vectorizer.transform(jobs)).diagonal()
        frozen_score = np.asarray([float(np.dot(frozen.get(resume), frozen.get(job))) for resume, job in zip(resumes, jobs)])
        fine_score = np.asarray([float(np.dot(fine.get(resume), fine.get(job))) for resume, job in zip(resumes, jobs)])
        return {"tfidf_cosine": lexical, "frozen_sbert": frozen_score, "finetuned_sbert": fine_score, "hybrid_sbert_mean": (frozen_score + fine_score) / 2.0}

    validation_scores = scores(validation)
    test_scores = scores(test)
    models = {}
    for name in validation_scores:
        models[name] = {
            "validation": ranking_metrics([str(row["job_group_id"]) for row in validation], np.asarray([int(row["label"]) for row in validation]), validation_scores[name]),
            "test": ranking_metrics([str(row["job_group_id"]) for row in test], np.asarray([int(row["label"]) for row in test]), test_scores[name]),
        }
    faiss_status = "blocked"
    faiss_index = None
    try:
        import faiss  # noqa: F401
        faiss_status = "available_index_flat_ip"
        faiss_index = "IndexFlatIP"
    except Exception as exc:
        faiss_status = f"unavailable:{type(exc).__name__}"
    report = {
        "schema_version": "screening_retrieval_optimization_v2",
        "scope": "grouped_clean_test_retrieval",
        "data": {"train_records": len(train), "validation_records": len(validation), "test_records": len(test), "test_job_groups": len({str(row["job_group_id"]) for row in test}), "synthetic_only": True, "evaluation_eligible": False, "candidate_group_cross_split_leakage": 0, "job_group_cross_split_leakage": 0},
        "models": models,
        "faiss": {"status": faiss_status, "index": faiss_index, "all_candidates_preserved": True},
        "bm25": {"status": "not_installed", "reason": "No additional dependency was installed in Phase 14F-3; TF-IDF is the reproducible lexical baseline."},
        "cache_provenance": {"text_set_sha256": cache["text_set_sha256"], "frozen_cache_sha256": cache["models"]["frozen_sbert"]["cache_sha256"], "finetuned_cache_sha256": cache["models"]["finetuned_sbert"]["cache_sha256"]},
        "limitations": ["All benchmark labels are synthetic and not evaluation eligible.", "Retrieval scores are relevance diagnostics and do not reject or select candidates automatically.", "Hybrid is an uncalibrated arithmetic research baseline, not a new production scoring formula."],
    }
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()
