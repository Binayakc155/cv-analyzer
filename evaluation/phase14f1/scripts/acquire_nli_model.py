from __future__ import annotations

import argparse
import hashlib
import json
import os
import platform
import time
from pathlib import Path


ALLOW_PATTERNS = [
    "config.json", "model.safetensors", "tokenizer.json",
    "tokenizer_config.json", "special_tokens_map.json", "vocab.json", "merges.txt",
    "sentencepiece.bpe.model", "spiece.model", "README.md", "modules.json",
    "1_Pooling/*", "sentence_bert_config.json", "config_sentence_transformers.json",
]


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for block in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def main() -> int:
    parser = argparse.ArgumentParser(); parser.add_argument("--repo", default="cross-encoder/nli-MiniLM2-L6-H768"); parser.add_argument("--revision", default="main"); parser.add_argument("--output", type=Path, required=True); parser.add_argument("--manifest", type=Path, required=True); args = parser.parse_args()
    from huggingface_hub import HfApi, hf_hub_download
    from transformers import AutoConfig
    started = time.perf_counter(); root = args.output
    payload = {"schema_version": "nli_model_acquisition_v1", "repository": args.repo, "requested_revision": args.revision, "status": "started", "offline_inference": True, "trust_remote_code": False}
    try:
        api = HfApi()
        info = api.model_info(args.repo, revision=args.revision, files_metadata=True)
        payload.update({"resolved_revision": info.sha, "source_url": f"https://huggingface.co/{args.repo}", "license": (info.card_data or {}).get("license") if info.card_data else None, "pipeline_tag": info.pipeline_tag, "library_name": info.library_name, "tags": info.tags[:20]})
        root.mkdir(parents=True, exist_ok=True)
        # Download the small allow-listed files independently. This keeps a
        # resumed transfer bounded and avoids pulling an unused PyTorch binary
        # or evaluation assets into the research workspace.
        remote_files = {item.rfilename for item in info.siblings}
        missing = []
        for filename in ALLOW_PATTERNS:
            if filename.endswith("/*"):
                continue
            if filename not in remote_files:
                continue
            target = root / filename
            if target.is_file() and target.stat().st_size > 0:
                continue
            try:
                hf_hub_download(repo_id=args.repo, filename=filename, revision=args.revision, local_dir=str(root), local_dir_use_symlinks=False)
            except Exception as exc:
                missing.append({"file": filename, "error_type": type(exc).__name__, "error": str(exc)})
        if missing:
            payload["missing_files"] = missing
        config = AutoConfig.from_pretrained(root, local_files_only=True)
        files = []
        for path in sorted(root.rglob("*")):
            if path.is_file() and path.name != "acquisition_manifest.json" and ".cache" not in path.parts:
                files.append({"path": str(path.relative_to(root)).replace("\\", "/"), "size_bytes": path.stat().st_size, "sha256": sha256(path)})
        required = {"config.json", "model.safetensors", "tokenizer.json", "tokenizer_config.json", "special_tokens_map.json", "vocab.json"}
        present = {item["path"] for item in files}
        complete = required.issubset(present)
        labels = {str(k): v for k, v in config.id2label.items()}
        label_values = {str(value).upper() for value in labels.values()}
        payload.update({"status": "acquired" if complete else "incomplete", "files": files, "total_size_bytes": sum(item["size_bytes"] for item in files), "required_files": sorted(required), "missing_required_files": sorted(required - present), "architecture": getattr(config, "architectures", None), "model_type": config.model_type, "num_labels": config.num_labels, "id2label": labels, "label_mapping_verified": {"CONTRADICTION", "ENTAILMENT", "NEUTRAL"}.issubset(label_values), "elapsed_seconds": round(time.perf_counter() - started, 3), "python": platform.python_version(), "download_policy": "bounded allowlist; no custom code; no dataset download"})
    except Exception as exc:
        payload.update({"status": "failed", "error_type": type(exc).__name__, "error": str(exc), "elapsed_seconds": round(time.perf_counter() - started, 3)})
        args.output.mkdir(parents=True, exist_ok=True); args.manifest.parent.mkdir(parents=True, exist_ok=True); args.manifest.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8"); print(json.dumps(payload, indent=2)); return 1
    args.output.mkdir(parents=True, exist_ok=True); args.manifest.parent.mkdir(parents=True, exist_ok=True); args.manifest.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8"); print(json.dumps(payload, indent=2)); return 0 if payload.get("status") == "acquired" else 1


if __name__ == "__main__": raise SystemExit(main())
