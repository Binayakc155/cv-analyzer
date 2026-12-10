"""Acquire a bounded set of official O*NET 31.0 CSV reference tables."""

from __future__ import annotations

import argparse
import hashlib
import json
import urllib.request
from datetime import date
from pathlib import Path


BASE = "https://www.onetcenter.org/dl_files/database/db_31_0_csv/"
TABLES = {
    "software_skills": "software_skills.csv",
    "transferable_skills": "transferable_skills.csv",
    "essential_skills": "essential_skills.csv",
    "knowledge": "knowledge.csv",
    "work_activities": "work_activities.csv",
    "education": "education.csv",
    "related_occupations": "related_occupations.csv",
    "content_model_reference": "content_model_reference.csv",
}
EXPECTED_SIZES = {
    "software_skills.csv": 3557545,
    "transferable_skills.csv": 6081245,
    "essential_skills.csv": 2328135,
    "knowledge.csv": 8013560,
    "work_activities.csv": 11829015,
    "education.csv": 1985398,
    "related_occupations.csv": 2051148,
    "content_model_reference.csv": 235856,
}


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def download(url: str, destination: Path, max_bytes: int) -> int:
    destination.parent.mkdir(parents=True, exist_ok=True)
    temporary = destination.with_suffix(destination.suffix + ".part")
    with urllib.request.urlopen(url, timeout=60) as response, temporary.open("wb") as out:
        total = 0
        while True:
            chunk = response.read(64 * 1024)
            if not chunk:
                break
            total += len(chunk)
            if total > max_bytes:
                raise RuntimeError(f"{url} exceeded per-file limit {max_bytes} bytes")
            out.write(chunk)
    temporary.replace(destination)
    return total


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--output-dir", type=Path, required=True)
    parser.add_argument("--max-file-bytes", type=int, default=25_000_000)
    parser.add_argument("--max-total-bytes", type=int, default=100_000_000)
    args = parser.parse_args()

    raw_dir = args.output_dir / "raw"
    entries = []
    total = 0
    for table_id, filename in TABLES.items():
        url = BASE + filename
        destination = raw_dir / filename
        expected_size = EXPECTED_SIZES.get(filename)
        if expected_size and destination.exists() and destination.stat().st_size == expected_size:
            size = expected_size
        else:
            size = download(url, destination, args.max_file_bytes)
        total += size
        if total > args.max_total_bytes:
            raise RuntimeError(f"bundle exceeded total limit {args.max_total_bytes} bytes")
        entries.append({
            "table_id": table_id,
            "filename": filename,
            "source_url": url,
            "bytes": size,
            "sha256": sha256(destination),
        })

    manifest = {
        "schema_version": "onet_reference_manifest_v1",
        "source": "O*NET 31.0",
        "source_page": "https://www.onetcenter.org/database.html",
        "license": "CC BY 4.0",
        "license_url": "https://creativecommons.org/licenses/by/4.0/",
        "acquired_at": date.today().isoformat(),
        "total_bytes": total,
        "tables": entries,
        "contains_candidate_pii": False,
        "human_labels": False,
        "evaluation_eligible": False,
        "intended_use": "occupational skill, technology, qualification and related-occupation reference",
    }
    manifest_path = args.output_dir / "manifests" / "onet_reference_bundle_v1.json"
    manifest_path.parent.mkdir(parents=True, exist_ok=True)
    manifest_path.write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(manifest, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
