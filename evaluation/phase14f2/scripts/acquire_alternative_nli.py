from __future__ import annotations

import argparse
import hashlib
import json
import platform
import time
from pathlib import Path


ALLOW = {"config.json", "model.safetensors", "tokenizer.json", "tokenizer_config.json", "special_tokens_map.json", "vocab.json", "merges.txt", "spm.model", "sentencepiece.bpe.model", "spiece.model", "README.md"}


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for block in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def main() -> int:
    parser = argparse.ArgumentParser(); parser.add_argument("--repo", required=True); parser.add_argument("--revision", required=True); parser.add_argument("--output", type=Path, required=True); parser.add_argument("--manifest", type=Path, required=True); args = parser.parse_args()
    from huggingface_hub import HfApi, hf_hub_download
    from transformers import AutoConfig
    started = time.perf_counter(); args.output.mkdir(parents=True, exist_ok=True); payload = {"schema_version": "nli_advanced_model_acquisition_v1", "repository": args.repo, "requested_revision": args.revision, "offline_inference": True, "trust_remote_code": False}
    try:
        info = HfApi().model_info(args.repo, revision=args.revision, files_metadata=True); remote = {item.rfilename for item in info.siblings}; files = sorted(ALLOW & remote)
        downloaded = []
        for filename in files:
            target = args.output / filename
            if not target.is_file() or target.stat().st_size == 0:
                hf_hub_download(repo_id=args.repo, filename=filename, revision=args.revision, local_dir=str(args.output), local_dir_use_symlinks=False)
            downloaded.append(filename)
        config = AutoConfig.from_pretrained(args.output, local_files_only=True); required = {"config.json", "model.safetensors"}; tokenizer_candidates = {"tokenizer.json", "tokenizer_config.json", "special_tokens_map.json"} & set(downloaded); required |= tokenizer_candidates; missing = sorted(item for item in required if not (args.output / item).is_file())
        entries = [{"path": filename, "size_bytes": (args.output / filename).stat().st_size, "sha256": sha256(args.output / filename)} for filename in downloaded if (args.output / filename).is_file()]
        labels = {str(key): str(value) for key, value in config.id2label.items()}; payload.update({"status": "acquired" if not missing else "incomplete", "resolved_revision": info.sha, "source_url": f"https://huggingface.co/{args.repo}", "license": (info.card_data or {}).get("license") if info.card_data else None, "files": entries, "total_size_bytes": sum(entry["size_bytes"] for entry in entries), "missing_required_files": missing, "architecture": getattr(config, "architectures", None), "model_type": config.model_type, "num_labels": config.num_labels, "id2label": labels, "label_mapping_verified": {str(value).lower() for value in labels.values()} == {"contradiction", "entailment", "neutral"}, "elapsed_seconds": round(time.perf_counter() - started, 3), "python": platform.python_version(), "download_policy": "bounded model/tokenizer allowlist; no datasets; no custom code"})
    except Exception as exc:
        payload.update({"status": "failed", "error_type": type(exc).__name__, "error": str(exc), "elapsed_seconds": round(time.perf_counter() - started, 3)})
    args.manifest.parent.mkdir(parents=True, exist_ok=True); args.manifest.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8"); print(json.dumps(payload, indent=2)); return 0 if payload.get("status") == "acquired" else 1


if __name__ == "__main__": raise SystemExit(main())
