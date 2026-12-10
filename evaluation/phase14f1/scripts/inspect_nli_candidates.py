from __future__ import annotations

import argparse
import json
from pathlib import Path


def main() -> int:
    parser = argparse.ArgumentParser(); parser.add_argument("--output", type=Path, required=True); args = parser.parse_args()
    from huggingface_hub import HfApi
    api = HfApi(); candidates = ["cross-encoder/nli-MiniLM2-L6-H768", "cross-encoder/nli-deberta-v3-small", "MoritzLaurer/DeBERTa-v3-base-mnli-fever-anli"]
    rows = []
    for repo in candidates:
        try:
            info = api.model_info(repo, revision="main", files_metadata=True)
            rows.append({"repository": repo, "status": "available", "revision": info.sha, "license": (info.card_data or {}).get("license") if info.card_data else None, "pipeline_tag": info.pipeline_tag, "library": info.library_name, "safetensors": any(getattr(file, "rfilename", "").endswith(".safetensors") for file in (info.siblings or [])), "file_count": len(info.siblings or []), "source_url": f"https://huggingface.co/{repo}"})
        except Exception as exc:
            rows.append({"repository": repo, "status": "unavailable", "error_type": type(exc).__name__, "error": str(exc), "source_url": f"https://huggingface.co/{repo}"})
    payload = {"schema_version": "nli_candidate_inventory_v1", "candidates": rows, "selection": "cross-encoder/nli-MiniLM2-L6-H768", "selection_reason": "Smallest first CPU candidate with explicit three-label NLI output and Apache-2.0 model card metadata."}; args.output.parent.mkdir(parents=True, exist_ok=True); args.output.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8"); print(json.dumps(payload, indent=2)); return 0


if __name__ == "__main__": raise SystemExit(main())
