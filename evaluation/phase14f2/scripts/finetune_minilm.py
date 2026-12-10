from __future__ import annotations

import argparse
import json
import os
import random
import time
from pathlib import Path

import numpy as np
import psutil
import torch
from sklearn.metrics import confusion_matrix, f1_score, precision_score, recall_score
from torch.utils.data import DataLoader, Dataset
from transformers import AutoConfig, AutoModelForSequenceClassification, AutoTokenizer

LABELS = ["entailment", "contradiction", "neutral"]
PROCESS = psutil.Process()


def load(path: Path) -> list[dict]:
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]


class PairDataset(Dataset):
    def __init__(self, rows: list[dict], label_to_id: dict[str, int]):
        self.rows = rows; self.label_to_id = label_to_id
    def __len__(self) -> int: return len(self.rows)
    def __getitem__(self, index: int) -> dict: return {"premise": self.rows[index]["premise"], "hypothesis": self.rows[index]["hypothesis"], "label": self.label_to_id[self.rows[index]["label"]]}


def metric(actual: list[int], predicted: list[int]) -> dict:
    return {"macro_f1": float(f1_score(actual, predicted, labels=list(range(3)), average="macro", zero_division=0)), "contradiction_precision": float(precision_score(actual, predicted, labels=list(range(3)), average=None, zero_division=0)[1]), "contradiction_recall": float(recall_score(actual, predicted, labels=list(range(3)), average=None, zero_division=0)[1]), "neutral_precision": float(precision_score(actual, predicted, labels=list(range(3)), average=None, zero_division=0)[2]), "neutral_recall": float(recall_score(actual, predicted, labels=list(range(3)), average=None, zero_division=0)[2]), "confusion_matrix": confusion_matrix(actual, predicted, labels=list(range(3))).tolist()}


def main() -> int:
    parser = argparse.ArgumentParser(); parser.add_argument("--model-dir", type=Path, required=True); parser.add_argument("--base", type=Path, required=True); parser.add_argument("--augmented", type=Path, required=True); parser.add_argument("--output", type=Path, required=True); parser.add_argument("--epochs", type=int, default=2); parser.add_argument("--batch-size", type=int, default=4); parser.add_argument("--gradient-accumulation", type=int, default=4); parser.add_argument("--learning-rate", type=float, default=2e-5); parser.add_argument("--max-length", type=int, default=128); parser.add_argument("--patience", type=int, default=1); parser.add_argument("--max-train-records", type=int, default=0); args = parser.parse_args()
    os.environ["HF_HUB_OFFLINE"] = "1"; os.environ["TRANSFORMERS_OFFLINE"] = "1"; random.seed(142); np.random.seed(142); torch.manual_seed(142); torch.set_num_threads(min(8, os.cpu_count() or 1))
    base = load(args.base); augmented = load(args.augmented); train_rows = [row for row in base if row["split"] == "train"] + [row for row in augmented if row["split"] == "train"]; val_rows = [row for row in base if row["split"] == "validation"] + [row for row in augmented if row["split"] == "validation"]
    if args.max_train_records and len(train_rows) > args.max_train_records: train_rows = train_rows[: args.max_train_records]
    config = AutoConfig.from_pretrained(args.model_dir, local_files_only=True); id_to_label = {int(k): str(v).lower() for k, v in config.id2label.items()}; label_to_id = {value: key for key, value in id_to_label.items()}
    if set(label_to_id) != set(LABELS): raise ValueError(f"unexpected label map: {label_to_id}")
    tokenizer = AutoTokenizer.from_pretrained(args.model_dir, local_files_only=True, use_fast=True); model = AutoModelForSequenceClassification.from_pretrained(args.model_dir, local_files_only=True, dtype=torch.float32).to("cpu"); model.config.label2id = {key.upper(): value for key, value in label_to_id.items()}; model.config.id2label = {key: value.upper() for key, value in id_to_label.items()}
    def collate(batch: list[dict]) -> dict:
        encoded = tokenizer([item["premise"] for item in batch], [item["hypothesis"] for item in batch], padding=True, truncation=True, max_length=args.max_length, return_tensors="pt"); encoded["labels"] = torch.tensor([item["label"] for item in batch], dtype=torch.long); return encoded
    train_loader = DataLoader(PairDataset(train_rows, label_to_id), batch_size=args.batch_size, shuffle=True, collate_fn=collate); val_loader = DataLoader(PairDataset(val_rows, label_to_id), batch_size=args.batch_size, shuffle=False, collate_fn=collate)
    optimizer = torch.optim.AdamW(model.parameters(), lr=args.learning_rate, weight_decay=0.01); args.output.mkdir(parents=True, exist_ok=True); best_dir = args.output / "best"; latest_dir = args.output / "latest"; started = time.perf_counter(); best_f1 = -1.0; stale = 0; history = []; rss_before = PROCESS.memory_info().rss; global_step = 0
    for epoch in range(args.epochs):
        model.train(); optimizer.zero_grad(set_to_none=True); epoch_loss = 0.0; steps = 0
        for step, batch in enumerate(train_loader):
            outputs = model(**batch); loss = outputs.loss / args.gradient_accumulation; loss.backward(); epoch_loss += float(loss.item()); steps += 1
            if (step + 1) % args.gradient_accumulation == 0 or step + 1 == len(train_loader):
                torch.nn.utils.clip_grad_norm_(model.parameters(), 1.0); optimizer.step(); optimizer.zero_grad(set_to_none=True); global_step += 1
        model.eval(); actual = []; predicted = []
        with torch.inference_mode():
            for batch in val_loader:
                labels = batch.pop("labels"); logits = model(**batch).logits; actual.extend(labels.tolist()); predicted.extend(logits.argmax(dim=-1).tolist())
        validation = metric(actual, predicted); history.append({"epoch": epoch + 1, "mean_loss": epoch_loss / max(steps, 1), "validation": validation, "global_step": global_step});
        model.save_pretrained(latest_dir, safe_serialization=True); tokenizer.save_pretrained(latest_dir)
        if validation["macro_f1"] > best_f1:
            best_f1 = validation["macro_f1"]; stale = 0; model.save_pretrained(best_dir, safe_serialization=True); tokenizer.save_pretrained(best_dir)
        else:
            stale += 1
            if stale > args.patience: break
    result = {"schema_version": "nli_finetuning_run_v1", "status": "completed", "base_model": str(args.model_dir), "label_mapping": id_to_label, "training_records": len(train_rows), "validation_records": len(val_rows), "epochs_requested": args.epochs, "epochs_completed": len(history), "batch_size": args.batch_size, "gradient_accumulation": args.gradient_accumulation, "learning_rate": args.learning_rate, "max_length": args.max_length, "best_validation_macro_f1": best_f1, "history": history, "elapsed_seconds": round(time.perf_counter() - started, 6), "resource_observation": {"rss_before_bytes": rss_before, "rss_after_bytes": PROCESS.memory_info().rss, "rss_delta_bytes": PROCESS.memory_info().rss - rss_before, "cpu_only": True, "cuda_available": torch.cuda.is_available()}, "checkpoint": str(best_dir), "synthetic_only": True, "human_labels": False, "evaluation_eligible": False, "test_split_used_for_selection": False}
    (args.output / "training_report.json").write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8"); print(json.dumps(result, indent=2)); return 0


if __name__ == "__main__": raise SystemExit(main())
