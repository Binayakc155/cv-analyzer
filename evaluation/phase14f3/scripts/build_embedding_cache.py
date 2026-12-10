from __future__ import annotations

import argparse
import gc
import hashlib
import json
import time
from pathlib import Path

import numpy as np
import psutil


ROOT = Path(__file__).resolve().parents[3]
PROCESS = psutil.Process()


def read(path: Path) -> list[dict]:
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]


def unique_texts(rows: list[dict]) -> list[str]:
    values: dict[str, None] = {}
    for row in rows:
        for key in ("resume_text", "job_text"):
            text = str(row.get(key) or "").strip()
            if text:
                values[text] = None
    return sorted(values)


def cache_model(model_path: Path, texts: list[str], output_dir: Path) -> dict:
    from sentence_transformers import SentenceTransformer

    before = PROCESS.memory_info().rss
    started = time.perf_counter()
    model = SentenceTransformer(str(model_path), device="cpu", local_files_only=True)
    model.max_seq_length = 256
    load_seconds = time.perf_counter() - started
    infer_start = time.perf_counter()
    vectors = np.asarray(model.encode(texts, normalize_embeddings=True, batch_size=4, show_progress_bar=False), dtype="float32")
    infer_seconds = time.perf_counter() - infer_start
    key = hashlib.sha256("\n".join(texts).encode("utf-8")).hexdigest()[:20]
    stem = model_path.parent.name + "_" + model_path.name
    stem = stem.replace("-", "_")
    npz_path = output_dir / f"{stem}_{key}.npz"
    index_path = output_dir / f"{stem}_{key}.index.json"
    np.savez_compressed(npz_path, vectors=vectors)
    index_path.write_text(json.dumps({"texts": texts, "sha256": hashlib.sha256(npz_path.read_bytes()).hexdigest()}, indent=2) + "\n", encoding="utf-8")
    result = {
        "status": "passed",
        "model_path": str(model_path.relative_to(ROOT)).replace("\\", "/"),
        "artifact_bytes": sum(item.stat().st_size for item in model_path.rglob("*") if item.is_file()),
        "records": len(texts),
        "embedding_dimension": int(vectors.shape[1]),
        "load_seconds": round(load_seconds, 4),
        "inference_seconds": round(infer_seconds, 4),
        "rss_delta_bytes": PROCESS.memory_info().rss - before,
        "cache_path": str(npz_path.relative_to(ROOT)).replace("\\", "/"),
        "index_path": str(index_path.relative_to(ROOT)).replace("\\", "/"),
        "cache_sha256": hashlib.sha256(npz_path.read_bytes()).hexdigest(),
        "local_files_only": True,
        "cpu_only": True,
    }
    del model, vectors
    gc.collect()
    return result


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--clean", type=Path, default=ROOT / "evaluation/phase14d2/data/screening_relevance_v2_clean_candidate_split_v1.jsonl")
    parser.add_argument("--challenge", type=Path, default=ROOT / "evaluation/phase14f3/data/screening_final_challenge_v1.jsonl")
    parser.add_argument("--fairness", type=Path, default=ROOT / "evaluation/phase14f3/data/screening_fairness_counterfactual_v1.jsonl")
    parser.add_argument("--e2e", type=Path, default=ROOT / "evaluation/phase14f3/data/screening_end_to_end_fictional_v1.jsonl")
    parser.add_argument("--output-dir", type=Path, default=ROOT / "evaluation/phase14f3/cache")
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    rows = read(args.clean) + read(args.challenge) + read(args.fairness) + read(args.e2e)
    texts = unique_texts(rows)
    args.output_dir.mkdir(parents=True, exist_ok=True)
    models = {
        "frozen_sbert": ROOT / "models/matching_sbert_v1/frozen_encoder",
        "finetuned_sbert": ROOT / "models/matching_sbert_v1/finetuned_encoder",
    }
    results = {}
    for name, path in models.items():
        results[name] = cache_model(path, texts, args.output_dir)
    report = {
        "schema_version": "screening_phase14f3_embedding_cache_v1",
        "text_records": len(texts),
        "text_set_sha256": hashlib.sha256("\n".join(texts).encode("utf-8")).hexdigest(),
        "models": results,
        "synthetic_only": True,
        "evaluation_eligible": False,
        "warnings": ["Embeddings are research features; no checkpoint was modified or registered.", "Cache does not contain labels or target-derived features."],
    }
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()
