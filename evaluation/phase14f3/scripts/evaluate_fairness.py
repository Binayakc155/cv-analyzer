from __future__ import annotations

import argparse
import gc
import json
import sys
import time
from dataclasses import replace
from pathlib import Path

import joblib
import numpy as np
from sentence_transformers import SentenceTransformer

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT))
from evaluation.phase14f3.src.features import EmbeddingLookup, ScreeningFeatureBuilder, redact_identity


def read(path: Path) -> list[dict]:
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]


def augment_lookup(base: EmbeddingLookup, texts: list[str], vectors: np.ndarray) -> EmbeddingLookup:
    missing = [(text, vector) for text, vector in zip(texts, vectors) if text not in base.texts]
    if not missing:
        return base
    return EmbeddingLookup(np.vstack([base.vectors, np.asarray([vector for _, vector in missing], dtype="float32")]), base.texts + [text for text, _ in missing])


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--fairness", type=Path, default=ROOT / "evaluation/phase14f3/data/screening_fairness_counterfactual_v1.jsonl")
    parser.add_argument("--clean", type=Path, default=ROOT / "evaluation/phase14d2/data/screening_relevance_v2_clean_candidate_split_v1.jsonl")
    parser.add_argument("--cache-report", type=Path, default=ROOT / "reports/screening_phase14f3_embedding_cache_v1.json")
    parser.add_argument("--checkpoint", type=Path, default=ROOT / "evaluation/phase14f3/checkpoints/histogram_gradient_boosting_v1.joblib")
    parser.add_argument("--output", type=Path, default=ROOT / "reports/screening_fairness_counterfactual_v2.json")
    args = parser.parse_args()
    fairness, clean = read(args.fairness), read(args.clean)
    cache = json.loads(args.cache_report.read_text(encoding="utf-8"))
    frozen = EmbeddingLookup.load(ROOT / cache["models"]["frozen_sbert"]["index_path"], ROOT / cache["models"]["frozen_sbert"]["cache_path"])
    fine = EmbeddingLookup.load(ROOT / cache["models"]["finetuned_sbert"]["index_path"], ROOT / cache["models"]["finetuned_sbert"]["cache_path"])
    base_builder = ScreeningFeatureBuilder([row for row in clean if row.get("split") == "train"], frozen, fine)
    raw_matrix, names, _ = base_builder.build(fairness)
    redacted_texts = [redact_identity(str(row.get("resume_text") or "")) for row in fairness]
    redacted_frozen = frozen
    redacted_fine = fine
    encode_start = time.perf_counter()
    for model_name, model_path, base in (("frozen", ROOT / "models/matching_sbert_v1/frozen_encoder", frozen), ("finetuned", ROOT / "models/matching_sbert_v1/finetuned_encoder", fine)):
        model = SentenceTransformer(str(model_path), device="cpu", local_files_only=True)
        model.max_seq_length = 256
        vectors = np.asarray(model.encode(redacted_texts, normalize_embeddings=True, batch_size=4, show_progress_bar=False), dtype="float32")
        if model_name == "frozen":
            redacted_frozen = augment_lookup(base, redacted_texts, vectors)
        else:
            redacted_fine = augment_lookup(base, redacted_texts, vectors)
        del model, vectors
        gc.collect()
    redacted_builder = ScreeningFeatureBuilder([row for row in clean if row.get("split") == "train"], redacted_frozen, redacted_fine)
    redacted_matrix, _, _ = redacted_builder.build(fairness, redact=True)
    model = joblib.load(args.checkpoint)
    raw_scores = model.predict_proba(raw_matrix)[:, 1]
    redacted_scores = model.predict_proba(redacted_matrix)[:, 1]
    pairs = {}
    for index, row in enumerate(fairness):
        pair = str(row["pair_id"])
        entry = pairs.setdefault(pair, {"variants": []})
        entry["variants"].append({"record_id": row["record_id"], "pair_variant": row["pair_variant"], "raw_score": float(raw_scores[index]), "redacted_score": float(redacted_scores[index]), "absolute_score_change": float(abs(raw_scores[index] - redacted_scores[index]))})
    pair_deltas = [abs(item["variants"][0]["redacted_score"] - item["variants"][1]["redacted_score"]) for item in pairs.values() if len(item["variants"]) == 2]
    raw_deltas = [abs(item["variants"][0]["raw_score"] - item["variants"][1]["raw_score"]) for item in pairs.values() if len(item["variants"]) == 2]
    report = {
        "schema_version": "screening_fairness_counterfactual_v2",
        "scope": "paired_identity_redaction_diagnostic",
        "model": "histogram_gradient_boosting_v1 research checkpoint",
        "records": len(fairness),
        "pairs": len(pairs),
        "raw_identity": {"mean_pair_score_delta": float(np.mean(raw_deltas)) if raw_deltas else 0.0, "max_pair_score_delta": float(np.max(raw_deltas)) if raw_deltas else 0.0},
        "redacted_identity": {"mean_pair_score_delta": float(np.mean(pair_deltas)) if pair_deltas else 0.0, "max_pair_score_delta": float(np.max(pair_deltas)) if pair_deltas else 0.0, "identity_fields_removed": ["name", "pronouns", "location"]},
        "pairs_detail": pairs,
        "runtime": {"redacted_embedding_seconds": round(time.perf_counter() - encode_start, 4), "device": "cpu", "local_files_only": True},
        "synthetic_only": True,
        "evaluation_eligible": False,
        "limitations": ["This is a six-pair synthetic counterfactual diagnostic, not a fairness certification.", "Identity redaction does not remove all proxy signals or establish absence of disparate impact.", "No protected-attribute labels or real-world demographic data were collected."],
    }
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()
