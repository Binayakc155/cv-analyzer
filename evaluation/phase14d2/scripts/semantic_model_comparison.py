from __future__ import annotations

import argparse
import gc
import hashlib
import json
import os
import sys
import time
from collections import defaultdict
from pathlib import Path

import numpy as np
import psutil
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics import f1_score, precision_score, recall_score
from sklearn.metrics.pairwise import cosine_similarity

ROOT = Path(__file__).resolve().parents[3]
PROCESS = psutil.Process()


def rows(path):
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]


def sample_groups(records, split, count):
    selected = []
    seen = set()
    for row in records:
        if row["split"] == split and row["job_group_id"] not in seen:
            seen.add(row["job_group_id"])
        if row["split"] == split and row["job_group_id"] in seen and row not in selected:
            selected.append(row)
        if len(seen) >= count and row["split"] == split and row["job_group_id"] not in seen:
            break
    # The loop above can stop before the final selected group is fully read;
    # select deterministically in a second pass.
    groups = []
    seen = set()
    for row in records:
        if row["split"] != split:
            continue
        if row["job_group_id"] not in seen and len(seen) >= count:
            continue
        seen.add(row["job_group_id"])
        groups.append(row)
    return groups


def threshold(labels, scores):
    return float(max(((value, f1_score(labels, scores >= value, average="macro", zero_division=0)) for value in np.linspace(0.05, 0.95, 19)), key=lambda item: item[1])[0])


def grouped_metrics(records, scores, val_labels=None, val_scores=None):
    labels = np.asarray([row["label"] for row in records])
    selected = threshold(val_labels, val_scores) if val_labels is not None else 0.5
    pred = (scores >= selected).astype(int)
    groups = defaultdict(list)
    for row, score in zip(records, scores):
        groups[row["job_group_id"]].append((float(score), int(row["label"])))
    ndcgs, recalls5, recalls10 = [], [], []
    for values in groups.values():
        ordered = sorted(values, reverse=True)
        ideal = sorted((label for _, label in values), reverse=True)
        for k, bucket in ((5, ndcgs), (10, recalls10)):
            top = ordered[:k]
            dcg = sum((2 ** label - 1) / np.log2(index + 2) for index, (_, label) in enumerate(top))
            idcg = sum((2 ** label - 1) / np.log2(index + 2) for index, label in enumerate(ideal[:k]))
            bucket.append(dcg / idcg if idcg else 0.0)
        positives = sum(label for _, label in values)
        recalls5.append(sum(label for _, label in ordered[:5]) / positives if positives else 0.0)
    return {"macro_f1": float(f1_score(labels, pred, average="macro", zero_division=0)), "precision": float(precision_score(labels, pred, zero_division=0)), "recall": float(recall_score(labels, pred, zero_division=0)), "ndcg_at_5": float(np.mean(ndcgs)), "ndcg_at_10": float(np.mean(recalls10)), "recall_at_5": float(np.mean(recalls5)), "threshold_from_validation": selected, "groups": len(groups)}


def rss():
    return PROCESS.memory_info().rss


def sbert_eval(path: Path, validation, test, cache_dir: Path):
    result = {"path": str(path.relative_to(ROOT)).replace("\\", "/"), "artifact_bytes": sum(item.stat().st_size for item in path.rglob("*") if item.is_file()), "status": "blocked", "device": "cpu", "local_files_only": True}
    before = rss()
    started = time.perf_counter()
    try:
        from sentence_transformers import SentenceTransformer
        import faiss
        model = SentenceTransformer(str(path), device="cpu", local_files_only=True)
        model.max_seq_length = 128
        result["load_seconds"] = round(time.perf_counter() - started, 4)
        peak = rss()
        cache_dir.mkdir(parents=True, exist_ok=True)
        key = hashlib.sha256((str(path) + "|" + "|".join(row["record_id"] for row in validation + test)).encode()).hexdigest()[:16]
        cache_path = cache_dir / f"{path.parent.name}_{key}.npz"
        all_rows = validation + test
        texts = [row["resume_text"] for row in all_rows] + [row["job_text"] for row in all_rows]
        infer_start = time.perf_counter()
        if cache_path.exists():
            vectors = np.load(cache_path)["vectors"]
            cache_hit = True
        else:
            vectors = np.asarray(model.encode(texts, normalize_embeddings=True, batch_size=4, show_progress_bar=False), dtype="float32")
            np.savez_compressed(cache_path, vectors=vectors)
            cache_hit = False
        peak = max(peak, rss())
        similarities = np.sum(vectors[:len(all_rows)] * vectors[len(all_rows):], axis=1)
        val_scores, test_scores = similarities[:len(validation)], similarities[len(validation):]
        result.update({"status": "passed", "inference_seconds": round(time.perf_counter() - infer_start, 4), "peak_rss_bytes": peak, "rss_delta_bytes": peak - before, "cache_path": str(cache_path.relative_to(ROOT)).replace("\\", "/"), "cache_hit": cache_hit, "metrics": grouped_metrics(test, test_scores, np.asarray([r["label"] for r in validation]), val_scores), "embedding_dimension": int(vectors.shape[1]), "warnings": ["Representative grouped sample only; not a full-benchmark result."]})
        # FAISS retrieval on the same sample, retaining all candidates outside top-k.
        retrieval = []
        for job_id in sorted({row["job_group_id"] for row in test}):
            candidates = [row for row in test if row["job_group_id"] == job_id]
            indexes = [test.index(row) for row in candidates]
            matrix = vectors[len(all_rows) + len(validation):][indexes]
            query = vectors[len(all_rows) + len(validation) + indexes[0]]
            index = faiss.IndexFlatIP(vectors.shape[1]); index.add(matrix)
            distances, order = index.search(query.reshape(1, -1), len(candidates))
            top5 = [candidates[int(i)]["label"] for i in order[0][:5]]
            positives = sum(row["label"] for row in candidates)
            retrieval.append(sum(top5) / positives if positives else 0.0)
        result["faiss_retrieval"] = {"groups": len(retrieval), "recall_at_5": float(np.mean(retrieval)) if retrieval else 0.0, "index": "IndexFlatIP", "all_candidates_preserved": True}
    except Exception as exc:
        result.update({"error_type": type(exc).__name__, "error": str(exc), "load_seconds": round(time.perf_counter() - started, 4), "peak_rss_bytes": rss(), "rss_delta_bytes": rss() - before})
    finally:
        for name in ("model", "vectors"):
            if name in locals():
                del locals()[name]
        gc.collect()
    return result


def bert_eval(path: Path, validation, test):
    result = {"path": str(path.relative_to(ROOT)).replace("\\", "/"), "artifact_bytes": sum(item.stat().st_size for item in path.rglob("*") if item.is_file()), "status": "blocked", "device": "cpu", "local_files_only": True}
    before = rss(); load_start = time.perf_counter(); peak = before
    try:
        import torch
        from transformers import AutoModelForSequenceClassification, AutoTokenizer
        torch.set_num_threads(2)
        tokenizer = AutoTokenizer.from_pretrained(path, local_files_only=True)
        model = AutoModelForSequenceClassification.from_pretrained(path, local_files_only=True).to("cpu").eval()
        result["load_seconds"] = round(time.perf_counter() - load_start, 4)
        def infer(batch):
            scores = []
            labels = []
            for start in range(0, len(batch), 4):
                piece = batch[start:start + 4]
                enc = tokenizer([row["resume_text"] for row in piece], [row["job_text"] for row in piece], return_tensors="pt", truncation=True, max_length=256, padding=True)
                with torch.inference_mode():
                    probabilities = torch.softmax(model(**enc).logits, dim=-1).cpu().numpy()
                id2label = model.config.id2label
                scores.extend([float(sum(probability[int(index)] for index, label in id2label.items() if label in {"Potential Fit", "Good Fit"})) for probability in probabilities])
                labels.extend([id2label[int(probability.argmax())] for probability in probabilities])
                nonlocal_peak[0] = max(nonlocal_peak[0], rss())
            return np.asarray(scores), labels
        nonlocal_peak = [peak]
        infer_start = time.perf_counter(); val_scores, val_labels = infer(validation); test_scores, predicted_labels = infer(test)
        peak = nonlocal_peak[0]
        result.update({"status": "passed", "inference_seconds": round(time.perf_counter() - infer_start, 4), "peak_rss_bytes": peak, "rss_delta_bytes": peak - before, "label_schema": dict(model.config.id2label), "output_schema": "three-class BERT mapped to positive=Potential Fit or Good Fit for synthetic binary evaluation", "metrics": grouped_metrics(test, test_scores, np.asarray([row["label"] for row in validation]), val_scores), "warnings": ["Representative grouped sample only; binary mapping is an evaluation adapter, not a production decision rule."]})
    except Exception as exc:
        result.update({"error_type": type(exc).__name__, "error": str(exc), "load_seconds": round(time.perf_counter() - load_start, 4), "peak_rss_bytes": rss(), "rss_delta_bytes": rss() - before})
    finally:
        for name in ("model", "tokenizer"):
            if name in locals():
                del locals()[name]
        gc.collect()
    return result


def tfidf_sample(validation, test):
    vectorizer = TfidfVectorizer(ngram_range=(1, 2), sublinear_tf=True)
    vectorizer.fit([row["resume_text"] for row in validation] + [row["job_text"] for row in validation])
    val = cosine_similarity(vectorizer.transform([row["resume_text"] for row in validation]), vectorizer.transform([row["job_text"] for row in validation])).diagonal()
    test_scores = cosine_similarity(vectorizer.transform([row["resume_text"] for row in test]), vectorizer.transform([row["job_text"] for row in test])).diagonal()
    return {"status": "passed", "metrics": grouped_metrics(test, test_scores, np.asarray([row["label"] for row in validation]), val), "feature_count": len(vectorizer.vocabulary_)}


def main():
    parser = argparse.ArgumentParser(); parser.add_argument("--output", type=Path, default=ROOT / "reports/screening_semantic_comparison_v2.json"); parser.add_argument("--groups", type=int, default=12); args = parser.parse_args()
    records = rows(ROOT / "evaluation/phase14c4/screening/screening_relevance_v2.jsonl")
    validation, test = sample_groups(records, "validation", args.groups), sample_groups(records, "test", args.groups)
    report = {"schema_version": "screening_semantic_comparison_v2", "scope": "bounded_local_representative_sample", "sample": {"validation_records": len(validation), "test_records": len(test), "validation_job_groups": len({r['job_group_id'] for r in validation}), "test_job_groups": len({r['job_group_id'] for r in test}), "source_synthetic": True, "full_benchmark": False}, "environment": {"python": sys.version, "cpu_count": os.cpu_count(), "ram_available_before_bytes": __import__("psutil").virtual_memory().available, "gpu_verified": False}, "models": {"tfidf_cosine": tfidf_sample(validation, test)}, "blocked_or_failed": []}
    cache = ROOT / "evaluation/phase14d2/cache"
    for name, path in (("frozen_sbert", ROOT / "models/matching_sbert_v1/frozen_encoder"), ("finetuned_sbert", ROOT / "models/matching_sbert_v1/finetuned_encoder")):
        result = sbert_eval(path, validation, test, cache); report["models"][name] = result
        if result["status"] != "passed": report["blocked_or_failed"].append({"name": name, "status": "blocked", "reason": result.get("error", "not available")})
    for name, path in (("original_bert_cross_encoder", ROOT / "models/matching_bert_v1/best_model"), ("contextual_bert_cross_encoder", ROOT / "models/matching_context_v1/best_model")):
        result = bert_eval(path, validation, test); report["models"][name] = result
        if result["status"] != "passed": report["blocked_or_failed"].append({"name": name, "status": "blocked", "reason": result.get("error", "not available")})
    report["limitations"] = ["Metrics are sample-based and synthetic, not full-benchmark or real-world accuracy.", "Scores remain experimental and require human review.", "No model artifact was modified or registered."]
    args.output.parent.mkdir(parents=True, exist_ok=True); args.output.write_text(json.dumps(report, indent=2, default=lambda value: value.item() if hasattr(value, "item") else str(value)) + "\n", encoding="utf-8"); print(json.dumps(report, indent=2, default=lambda value: value.item() if hasattr(value, "item") else str(value)))


if __name__ == "__main__":
    main()
