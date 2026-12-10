from __future__ import annotations

import argparse
import gc
import json
import time
from collections import defaultdict
from pathlib import Path

import joblib
import numpy as np
import psutil
from sklearn.ensemble import HistGradientBoostingClassifier, RandomForestClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.neural_network import MLPClassifier

ROOT = Path(__file__).resolve().parents[3]
import sys

sys.path.insert(0, str(ROOT))
from evaluation.phase14f3.src.features import FEATURE_NAMES
from evaluation.phase14f3.src.metrics import classification_metrics, ranking_metrics, threshold_from_validation

PROCESS = psutil.Process()


def read(path: Path) -> list[dict]:
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]


def pairwise_data(rows: list[dict], features: np.ndarray, indices: np.ndarray, max_pairs: int = 30000) -> tuple[np.ndarray, np.ndarray]:
    by_job: defaultdict[str, list[int]] = defaultdict(list)
    for index in indices.tolist():
        by_job[str(rows[index]["job_group_id"])].append(index)
    differences, labels = [], []
    for group_indices in by_job.values():
        positive = [index for index in group_indices if int(rows[index].get("label", 0)) == 1]
        negative = [index for index in group_indices if int(rows[index].get("label", 0)) == 0]
        for left in positive:
            for right in negative:
                differences.append(features[left] - features[right])
                labels.append(1)
                if len(differences) >= max_pairs:
                    return np.asarray(differences, dtype="float32"), np.asarray(labels, dtype="int8")
    return np.asarray(differences, dtype="float32"), np.asarray(labels, dtype="int8")


def fixed_score(features: np.ndarray, names: list[str]) -> np.ndarray:
    weights = {
        "lexical_similarity": 0.18,
        "frozen_sbert_similarity": 0.20,
        "finetuned_sbert_similarity": 0.22,
        "mandatory_skill_coverage": 0.18,
        "preferred_skill_coverage": 0.08,
        "experience_relevance": 0.06,
        "education_relevance": 0.03,
        "role_title_relevance": 0.03,
        "keyword_stuffing_indicator": -0.02,
    }
    values = np.zeros(len(features), dtype="float32")
    for name, weight in weights.items():
        if name in names:
            values += features[:, names.index(name)] * weight
    return values / sum(abs(weight) for weight in weights.values())


def ranknet(train_x: np.ndarray, train_pairs: tuple[np.ndarray, np.ndarray], output: Path) -> tuple[object, float, int]:
    import torch
    from torch import nn

    differences, labels = train_pairs
    if not len(differences):
        raise RuntimeError("no same-job positive/negative preference pairs available")
    torch.set_num_threads(2)
    model = nn.Sequential(nn.Linear(train_x.shape[1], 32), nn.ReLU(), nn.Linear(32, 1))
    optimizer = torch.optim.AdamW(model.parameters(), lr=2e-3, weight_decay=1e-4)
    loss_fn = nn.BCEWithLogitsLoss()
    x_tensor = torch.from_numpy(differences)
    y_tensor = torch.from_numpy(labels.astype("float32")).reshape(-1, 1)
    started = time.perf_counter()
    model.train()
    for _ in range(8):
        order = torch.randperm(len(x_tensor))
        for start in range(0, len(order), 256):
            batch = order[start:start + 256]
            loss = loss_fn(model(x_tensor[batch]), y_tensor[batch])
            optimizer.zero_grad()
            loss.backward()
            optimizer.step()
    output.parent.mkdir(parents=True, exist_ok=True)
    torch.save({"state_dict": model.state_dict(), "input_dim": train_x.shape[1], "feature_names": FEATURE_NAMES}, output)
    return model, time.perf_counter() - started, len(differences)


def ranknet_scores(model: object, features: np.ndarray) -> np.ndarray:
    import torch

    model.eval()
    with torch.inference_mode():
        return model(torch.from_numpy(features)).reshape(-1).numpy()


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--clean", type=Path, default=ROOT / "evaluation/phase14d2/data/screening_relevance_v2_clean_candidate_split_v1.jsonl")
    parser.add_argument("--feature-matrix", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--ranking-output", type=Path, required=True)
    parser.add_argument("--predictions", type=Path, required=True)
    parser.add_argument("--checkpoint-dir", type=Path, default=ROOT / "evaluation/phase14f3/checkpoints")
    args = parser.parse_args()
    clean = read(args.clean)
    matrix_data = np.load(args.feature_matrix)
    features = matrix_data["features"][:len(clean)]
    labels = np.asarray([int(row["label"]) for row in clean])
    splits = np.asarray([row["split"] for row in clean])
    train_idx, val_idx, test_idx = (np.where(splits == name)[0] for name in ("train", "validation", "test"))
    challenge_features = matrix_data["features"][len(clean):len(clean) + 56]
    challenge_rows = read(ROOT / "evaluation/phase14f3/data/screening_final_challenge_v1.jsonl")
    y_train, y_val, y_test = labels[train_idx], labels[val_idx], labels[test_idx]
    models: dict[str, dict] = {}
    scores: dict[str, dict[str, np.ndarray]] = {}
    model_objects: dict[str, object] = {}
    args.checkpoint_dir.mkdir(parents=True, exist_ok=True)
    configurations = {
        "pointwise_logistic": LogisticRegression(max_iter=400, class_weight="balanced", random_state=143),
        "random_forest": RandomForestClassifier(n_estimators=180, max_depth=12, class_weight="balanced", random_state=143, n_jobs=2),
        "histogram_gradient_boosting": HistGradientBoostingClassifier(max_iter=160, max_leaf_nodes=24, random_state=143),
        "mlp_fusion": MLPClassifier(hidden_layer_sizes=(32, 16), max_iter=250, early_stopping=True, random_state=143),
    }
    before = PROCESS.memory_info().rss
    for name, model in configurations.items():
        started = time.perf_counter()
        model.fit(features[train_idx], y_train)
        val_score = model.predict_proba(features[val_idx])[:, 1]
        test_score = model.predict_proba(features[test_idx])[:, 1]
        challenge_score = model.predict_proba(challenge_features)[:, 1]
        threshold = threshold_from_validation(y_val, val_score)
        models[name] = {"training_seconds": round(time.perf_counter() - started, 4), "classification": {"validation": classification_metrics(y_val, val_score, threshold), "test": classification_metrics(y_test, test_score, threshold)}, "ranking": {"validation": ranking_metrics([clean[i]["job_group_id"] for i in val_idx], y_val, val_score), "test": ranking_metrics([clean[i]["job_group_id"] for i in test_idx], y_test, test_score)}, "threshold_from_validation": threshold, "feature_names": list(FEATURE_NAMES)}
        scores[name] = {"validation": val_score, "test": test_score, "challenge": challenge_score}
        model_objects[name] = model
        joblib.dump(model, args.checkpoint_dir / f"{name}_v1.joblib")
    fixed = fixed_score(features, list(FEATURE_NAMES))
    fixed_val, fixed_test, fixed_challenge = fixed[val_idx], fixed[test_idx], fixed_score(challenge_features, list(FEATURE_NAMES))
    fixed_threshold = threshold_from_validation(y_val, fixed_val)
    models["fixed_weighted_score"] = {"training_seconds": 0.0, "classification": {"validation": classification_metrics(y_val, fixed_val, fixed_threshold), "test": classification_metrics(y_test, fixed_test, fixed_threshold)}, "ranking": {"validation": ranking_metrics([clean[i]["job_group_id"] for i in val_idx], y_val, fixed_val), "test": ranking_metrics([clean[i]["job_group_id"] for i in test_idx], y_test, fixed_test)}, "threshold_from_validation": fixed_threshold, "weights": "research_phase14f3_fixed_weights"}
    scores["fixed_weighted_score"] = {"validation": fixed_val, "test": fixed_test, "challenge": fixed_challenge}
    pairs = pairwise_data(clean, features, train_idx)
    ranknet_model, ranknet_seconds, pair_count = ranknet(features[train_idx], pairs, args.checkpoint_dir / "ranknet_v1.pt")
    ranknet_val, ranknet_test, ranknet_challenge = ranknet_scores(ranknet_model, features[val_idx]), ranknet_scores(ranknet_model, features[test_idx]), ranknet_scores(ranknet_model, challenge_features)
    scores["ranknet"] = {"validation": ranknet_val, "test": ranknet_test, "challenge": ranknet_challenge}
    models["ranknet"] = {"training_seconds": round(ranknet_seconds, 4), "preference_pairs": pair_count, "ranking": {"validation": ranking_metrics([clean[i]["job_group_id"] for i in val_idx], y_val, ranknet_val), "test": ranking_metrics([clean[i]["job_group_id"] for i in test_idx], y_test, ranknet_test)}, "feature_names": list(FEATURE_NAMES), "checkpoint": "evaluation/phase14f3/checkpoints/ranknet_v1.pt"}
    args.checkpoint_dir.mkdir(parents=True, exist_ok=True)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps({"schema_version": "screening_hybrid_optimization_v4", "dataset": {"records": len(clean), "clean_source": "phase14d2_clean_candidate_split", "synthetic_only": True, "evaluation_eligible": False}, "models": models, "feature_names": list(FEATURE_NAMES), "feature_contract": {"target_derived_features": [], "cross_encoder_features": "not included in full feature matrix; evaluated separately on bounded sample", "missing_evidence": "explicit missing_evidence_rate plus null-to-zero matrix encoding", "identity_features": "not used"}, "resource_observation": {"rss_before_bytes": before, "rss_after_bytes": PROCESS.memory_info().rss, "rss_delta_bytes": PROCESS.memory_info().rss - before, "cpu_only": True}, "warnings": ["All labels are synthetic public/reference labels.", "Results are not hiring probabilities and do not support automatic rejection.", "The clean dataset remains evaluation-ineligible due provenance and template limitations."]}, indent=2) + "\n", encoding="utf-8")
    ranking_report = {"schema_version": "screening_learning_to_rank_v2", "dataset": {"records": len(clean), "train_groups": len({clean[i]['job_group_id'] for i in train_idx}), "validation_groups": len({clean[i]['job_group_id'] for i in val_idx}), "test_groups": len({clean[i]['job_group_id'] for i in test_idx}), "synthetic_only": True, "evaluation_eligible": False}, "models": {name: {"ranking": info.get("ranking"), "training_seconds": info.get("training_seconds"), "preference_pairs": info.get("preference_pairs")} for name, info in models.items()}, "existing_neural_ranking_reference": {"source": "reports/screening_neural_ranking_probe_v1.json", "candidate_count": 8, "ranked_count": 0, "status": "evidence_review", "interpretation": "bounded functional probe, not a ranking-quality result"}, "xgboost_lightgbm": {"status": "blocked", "reason": "not installed in the isolated environment; Colab fallback prepared"}, "warnings": ["Ranking scores are experimental relevance signals, not hiring probabilities.", "All test metrics are synthetic and evaluation-ineligible."]}
    args.ranking_output.parent.mkdir(parents=True, exist_ok=True)
    args.ranking_output.write_text(json.dumps(ranking_report, indent=2) + "\n", encoding="utf-8")
    prediction_rows = []
    for name, value in scores.items():
        for split_name, split_values, split_rows in (("validation", value["validation"], [clean[i] for i in val_idx]), ("test", value["test"], [clean[i] for i in test_idx]), ("challenge", value["challenge"], challenge_rows)):
            for row, score in zip(split_rows, split_values.tolist()):
                prediction_rows.append({"model": name, "split": split_name, "record_id": row["record_id"], "job_group_id": row["job_group_id"], "label": row.get("label"), "score": float(score), "review_required": True, "automatic_rejection": False})
    args.predictions.parent.mkdir(parents=True, exist_ok=True)
    args.predictions.write_text("".join(json.dumps(row, sort_keys=True) + "\n" for row in prediction_rows), encoding="utf-8")
    print(json.dumps({"status": "passed", "hybrid_models": len(models), "ranking_models": len(models), "preference_pairs": pair_count, "test_records": len(test_idx)}, indent=2))


if __name__ == "__main__":
    main()
