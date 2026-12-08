"""Read-only inventory of a Colab/Drive CV Analyzer project.

This script intentionally does not import ML frameworks, open checkpoints, or download files.
It records file metadata, likely artifact categories, and SHA-256 checksums only when requested.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
from datetime import datetime, timezone
from pathlib import Path


EXTENSION_CATEGORIES = {
    ".pt": "pytorch_checkpoint", ".pth": "pytorch_checkpoint", ".bin": "model_binary",
    ".safetensors": "safetensors_checkpoint", ".onnx": "onnx_model", ".joblib": "sklearn_artifact",
    ".pkl": "serialized_artifact", ".faiss": "faiss_index", ".index": "index_or_checkpoint",
    ".json": "json_config_or_metadata", ".yaml": "yaml_config", ".yml": "yaml_config",
    ".py": "python_module", ".ipynb": "notebook", ".csv": "dataset_or_report",
    ".parquet": "dataset", ".txt": "text_or_vocab", ".md": "documentation",
}


def sha256(path: Path, chunk_size: int = 1024 * 1024) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(chunk_size), b""):
            digest.update(chunk)
    return digest.hexdigest()


def audit(root: Path, include_checksums: bool = False) -> dict:
    root = root.resolve()
    files = []
    if root.exists():
        for path in sorted(p for p in root.rglob("*") if p.is_file()):
            relative = path.relative_to(root)
            entry = {
                "path": relative.as_posix(),
                "category": EXTENSION_CATEGORIES.get(path.suffix.lower(), "other"),
                "extension": path.suffix.lower(),
                "size_bytes": path.stat().st_size,
            }
            if include_checksums:
                entry["sha256"] = sha256(path)
            files.append(entry)
    return {
        "schema_version": "0.1",
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "root": str(root),
        "root_exists": root.exists(),
        "file_count": len(files),
        "total_size_bytes": sum(item["size_bytes"] for item in files),
        "files": files,
        "notes": [
            "Metadata inventory only; checkpoints and datasets were not loaded.",
            "Presence does not verify model quality, interface compatibility, or production readiness.",
        ],
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", default="/content/drive/MyDrive/CV_Analyzer", type=Path)
    parser.add_argument("--output", default="artifact_audit.json", type=Path)
    parser.add_argument("--include-checksums", action="store_true")
    args = parser.parse_args()
    report = audit(args.root, args.include_checksums)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(report, indent=2), encoding="utf-8")
    print(json.dumps({k: report[k] for k in ("root", "root_exists", "file_count", "total_size_bytes")}, indent=2))


if __name__ == "__main__":
    main()
