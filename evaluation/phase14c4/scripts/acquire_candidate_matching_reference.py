"""Acquire bounded parquet tables from the published synthetic matching dataset."""

from __future__ import annotations

import argparse
import hashlib
import json
import time
import urllib.request
from datetime import date
from pathlib import Path


BASE = "https://huggingface.co/datasets/BrainResearchGroup/candidate-matching-synthetic/resolve/main"
FILES = {
    "resumes": "data/resumes-00000-of-00001.parquet",
    "jobs": "jobs/train-00000-of-00001.parquet",
    "matches": "matches/train-00000-of-00001.parquet",
}
MAX_FILE_BYTES = 2_000_000


def download(url: str, destination: Path, retries: int) -> None:
    for attempt in range(retries + 1):
        part = destination.with_suffix(destination.suffix + ".part")
        try:
            request = urllib.request.Request(url, headers={"User-Agent": "cv-analyzer-research/14c4"})
            with urllib.request.urlopen(request, timeout=60) as response, part.open("wb") as stream:
                total = 0
                while True:
                    chunk = response.read(1024 * 128)
                    if not chunk:
                        break
                    total += len(chunk)
                    if total > MAX_FILE_BYTES:
                        raise ValueError(f"{url} exceeded {MAX_FILE_BYTES} bytes")
                    stream.write(chunk)
            part.replace(destination)
            return
        except Exception:
            if part.exists():
                part.unlink()
            if attempt >= retries:
                raise
            time.sleep(2 ** attempt)


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--output-dir", type=Path, required=True)
    parser.add_argument("--retries", type=int, default=2)
    args = parser.parse_args()
    args.output_dir.mkdir(parents=True, exist_ok=True)
    tables = []
    for table_id, relative in FILES.items():
        destination = args.output_dir / f"{table_id}_{Path(relative).name}"
        url = f"{BASE}/{relative}?download=true"
        if not destination.exists():
            download(url, destination, args.retries)
        size = destination.stat().st_size
        if size > MAX_FILE_BYTES:
            raise ValueError(f"{destination} exceeds the bounded acquisition limit")
        digest = hashlib.sha256(destination.read_bytes()).hexdigest()
        tables.append({"table_id": table_id, "filename": destination.name, "source_url": url, "bytes": size, "sha256": digest})
    manifest = {
        "schema_version": "candidate_matching_reference_manifest_v1",
        "dataset": "BrainResearchGroup/candidate-matching-synthetic",
        "dataset_page": "https://huggingface.co/datasets/BrainResearchGroup/candidate-matching-synthetic",
        "license": "MIT",
        "acquired_at": date.today().isoformat(),
        "source_type": "synthetic_public",
        "contains_candidate_pii": False,
        "human_labels": False,
        "evaluation_eligible": False,
        "intended_use": "bounded synthetic screening development reference only",
        "tables": tables,
    }
    manifest["total_bytes"] = sum(table["bytes"] for table in tables)
    manifest_path = args.output_dir / "candidate_matching_reference_manifest_v1.json"
    manifest_path.write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(manifest, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
