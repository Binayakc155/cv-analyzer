from __future__ import annotations

import os
import time
from pathlib import Path
from typing import Any


CANONICAL = {"contradiction", "entailment", "neutral"}


class LocalNLIAdapter:
    """Offline, CPU-only adapter for a locally acquired NLI checkpoint."""

    def __init__(self, model_dir: Path, batch_size: int = 4, model_name: str = "cross-encoder/nli-MiniLM2-L6-H768", verified_pretrained: bool = True):
        self.model_dir = Path(model_dir)
        self.batch_size = max(1, int(batch_size))
        self.model_name = model_name
        self.verified_pretrained = verified_pretrained
        self._tokenizer = None
        self._model = None
        self.id_to_label: dict[int, str] = {}
        self.load_seconds: float | None = None

    def _load(self) -> None:
        if self._model is not None:
            return
        os.environ.setdefault("HF_HUB_OFFLINE", "1")
        os.environ.setdefault("TRANSFORMERS_OFFLINE", "1")
        import torch
        from transformers import AutoConfig, AutoModelForSequenceClassification, AutoTokenizer

        started = time.perf_counter()
        config = AutoConfig.from_pretrained(self.model_dir, local_files_only=True)
        raw = {int(key): str(value).lower() for key, value in config.id2label.items()}
        if set(raw.values()) != CANONICAL:
            raise ValueError(f"NLI checkpoint must expose exactly {sorted(CANONICAL)}; found {sorted(raw.values())}")
        self.id_to_label = raw
        self._tokenizer = AutoTokenizer.from_pretrained(self.model_dir, local_files_only=True, use_fast=True)
        self._model = AutoModelForSequenceClassification.from_pretrained(
            self.model_dir, local_files_only=True, dtype=torch.float32
        ).to("cpu")
        self._model.eval()
        self.load_seconds = time.perf_counter() - started

    @property
    def ready(self) -> bool:
        return self._model is not None

    def predict(self, pairs: list[tuple[str, str]]) -> list[dict[str, Any]]:
        self._load()
        if not pairs:
            return []
        import torch

        started = time.perf_counter()
        outputs: list[dict[str, Any]] = []
        for start in range(0, len(pairs), self.batch_size):
            batch = pairs[start : start + self.batch_size]
            premises = [item[0] for item in batch]
            hypotheses = [item[1] for item in batch]
            encoded = self._tokenizer(premises, hypotheses, return_tensors="pt", padding=True, truncation=True, max_length=512)
            with torch.inference_mode():
                logits = self._model(**encoded).logits
                scores = torch.softmax(logits, dim=-1).cpu().tolist()
            for row in scores:
                values = {self.id_to_label[index]: float(row[index]) for index in range(len(row))}
                label = max(values, key=values.get)
                outputs.append({"label": label, "scores": values, "model": self.model_name, "verified_pretrained": self.verified_pretrained})
        elapsed = time.perf_counter() - started
        for output in outputs:
            output["inference_seconds_per_pair"] = elapsed / len(outputs)
        return outputs

    def predict_one(self, premise: str, hypothesis: str) -> dict[str, Any]:
        return self.predict([(premise, hypothesis)])[0]

    def release(self) -> None:
        self._model = None
        self._tokenizer = None
        self.id_to_label = {}
        self.load_seconds = None
