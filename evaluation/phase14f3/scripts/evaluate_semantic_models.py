from __future__ import annotations

import argparse
import gc
import json
import os
import sys
import time
from pathlib import Path

import numpy as np
import psutil
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT))
from evaluation.phase14f3.src.metrics import classification_metrics, ranking_metrics, threshold_from_validation

PROCESS = psutil.Process()


def read(path: Path) -> list[dict]:
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]


def score_metrics(validation: list[dict], test: list[dict], validation_scores: np.ndarray, test_scores: np.ndarray) -> dict:
    labels = np.asarray([int(row["label"]) for row in validation])
    test_labels = np.asarray([int(row["label"]) for row in test])
    threshold = threshold_from_validation(labels, validation_scores)
    return {
        "classification": classification_metrics(test_labels, test_scores, threshold),
        "ranking": ranking_metrics([str(row["job_group_id"]) for row in test], test_labels, test_scores),
        "threshold_from_validation": threshold,
        "validation_records": len(validation),
        "test_records": len(test),
    }


def tfidf_scores(train: list[dict], rows: list[dict]) -> np.ndarray:
    vectorizer = TfidfVectorizer(ngram_range=(1, 2), sublinear_tf=True, max_features=50000)
    vectorizer.fit([str(row.get("resume_text") or "") for row in train] + [str(row.get("job_text") or "") for row in train])
    resumes = vectorizer.transform([str(row.get("resume_text") or "") for row in rows])
    jobs = vectorizer.transform([str(row.get("job_text") or "") for row in rows])
    return cosine_similarity(resumes, jobs).diagonal().astype("float32"), len(vectorizer.vocabulary_)


def bounded_cross_encoder(path: Path, validation: list[dict], test: list[dict], max_records: int) -> dict:
    result = {
        "path": str(path.relative_to(ROOT)).replace("\\", "/"),
        "status": "blocked",
        "device": "cpu",
        "local_files_only": True,
        "bounded": True,
        "synthetic_only": True,
    }
    validation = validation[:max_records]
    test = test[:max_records]
    before = PROCESS.memory_info().rss
    load_start = time.perf_counter()
    try:
        import torch
        from transformers import AutoModelForSequenceClassification, AutoTokenizer

        torch.set_num_threads(2)
        tokenizer = AutoTokenizer.from_pretrained(path, local_files_only=True)
        model = AutoModelForSequenceClassification.from_pretrained(path, local_files_only=True).to("cpu").eval()
        result["load_seconds"] = round(time.perf_counter() - load_start, 4)
        result["label_schema"] = {str(k): str(v) for k, v in model.config.id2label.items()}
        peak = max(before, PROCESS.memory_info().rss)

        def infer(rows: list[dict]) -> np.ndarray:
            nonlocal peak
            scores: list[float] = []
            for start in range(0, len(rows), 4):
                batch = rows[start : start + 4]
                encoded = tokenizer(
                    [str(row.get("resume_text") or "") for row in batch],
                    [str(row.get("job_text") or "") for row in batch],
                    return_tensors="pt",
                    truncation=True,
                    max_length=256,
                    padding=True,
                )
                with torch.inference_mode():
                    probabilities = torch.softmax(model(**encoded).logits, dim=-1).cpu().numpy()
                id2label = {int(key): str(value).lower() for key, value in model.config.id2label.items()}
                positive_ids = [index for index, label in id2label.items() if any(token in label for token in ("potential", "good", "fit", "relevant", "positive"))]
                if not positive_ids:
                    positive_ids = [int(np.argmax(probabilities, axis=1).max())]
                scores.extend([float(sum(probability[index] for index in positive_ids)) for probability in probabilities])
                peak = max(peak, PROCESS.memory_info().rss)
            return np.asarray(scores, dtype="float32")

        infer_start = time.perf_counter()
        validation_scores = infer(validation)
        test_scores = infer(test)
        result.update(
            {
                "status": "passed",
                "inference_seconds": round(time.perf_counter() - infer_start, 4),
                "peak_rss_bytes": int(peak),
                "rss_delta_bytes": int(peak - before),
                "validation_records": len(validation),
                "test_records": len(test),
                "metrics": score_metrics(validation, test, validation_scores, test_scores),
                "output_schema": "positive-class probability adapter for bounded synthetic evaluation only",
                "warnings": ["Cross-encoder result is bounded and synthetic; it is not a full-benchmark or hiring probability."],
            }
        )
    except Exception as exc:  # pragma: no cover - environment-specific model loading
        result.update({"error_type": type(exc).__name__, "error": str(exc), "load_seconds": round(time.perf_counter() - load_start, 4), "peak_rss_bytes": int(PROCESS.memory_info().rss)})
    finally:
        for name in ("model", "tokenizer"):
            if name in locals():
                del locals()[name]
        gc.collect()
    return result


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--clean", type=Path, default=ROOT / "evaluation/phase14d2/data/screening_relevance_v2_clean_candidate_split_v1.jsonl")
    parser.add_argument("--feature-matrix", type=Path, default=ROOT / "evaluation/phase14f3/cache/screening_feature_matrix_v1.npz")
    parser.add_argument("--output", type=Path, default=ROOT / "reports/screening_semantic_evaluation_v3.json")
    parser.add_argument("--cross-encoder-records", type=int, default=256)
    args = parser.parse_args()
    clean = read(args.clean)
    train = [row for row in clean if row.get("split") == "train"]
    validation = [row for row in clean if row.get("split") == "validation"]
    test = [row for row in clean if row.get("split") == "test"]
    matrix = np.load(args.feature_matrix)
    feature_names = ["lexical_similarity", "frozen_sbert_similarity", "finetuned_sbert_similarity"]
    all_names = [str(value) for value in json.loads((args.feature_matrix.with_suffix(".manifest.json")).read_text(encoding="utf-8"))["feature_names"]]
    index = {name: all_names.index(name) for name in feature_names}
    split_array = matrix["splits"].astype(str)[: len(clean)]
    report_models: dict[str, dict] = {}
    for name in feature_names:
        values = matrix["features"][: len(clean), index[name]]
        val_mask = split_array == "clean_validation"
        test_mask = split_array == "clean_test"
        report_models[name] = {"status": "passed", "source": "local_phase14f3_embedding_cache" if "sbert" in name else "feature_matrix", "metrics": score_metrics(validation, test, values[val_mask], values[test_mask])}
    all_tfidf, vocab_size = tfidf_scores(train, clean)
    val_mask = split_array == "clean_validation"
    test_mask = split_array == "clean_test"
    report_models["tfidf_cosine"] = {"status": "passed", "feature_count": vocab_size, "metrics": score_metrics(validation, test, all_tfidf[val_mask], all_tfidf[test_mask])}

    bounded_validation = validation[: args.cross_encoder_records]
    bounded_test = test[: args.cross_encoder_records]
    for name, path in (("original_bert_cross_encoder", ROOT / "models/matching_bert_v1/best_model"), ("contextual_bert_cross_encoder", ROOT / "models/matching_context_v1/best_model")):
        report_models[name] = bounded_cross_encoder(path, bounded_validation, bounded_test, args.cross_encoder_records)

    report = {
        "schema_version": "screening_semantic_evaluation_v3",
        "scope": "full_clean_sbert_tfidf_and_bounded_cross_encoder",
        "data": {"records": len(clean), "train": len(train), "validation": len(validation), "test": len(test), "source_template_family": "public_matching_v1", "synthetic_only": True, "evaluation_eligible": False, "candidate_group_cross_split_leakage": 0, "job_group_cross_split_leakage": 0},
        "models": report_models,
        "environment": {"python": sys.version, "cpu_count": os.cpu_count(), "ram_available_before_bytes": int(psutil.virtual_memory().available), "gpu_verified": False, "local_files_only": True},
        "limitations": ["The clean source is a synthetic public-reference copy and is not independently evaluation eligible.", "Cross-encoder measurements are bounded to deterministic prefixes to control CPU/RAM.", "Scores are experimental relevance diagnostics, not hiring probabilities.", "No checkpoint was modified or registered."],
    }
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()
