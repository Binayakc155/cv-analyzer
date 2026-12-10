"""Acquire a small, bounded O*NET occupation reference sample.

This script intentionally downloads only the official occupation table. It does
not access resume data, job postings, model checkpoints, or private records.
"""

from __future__ import annotations

import argparse
import csv
import hashlib
import json
import sys
import urllib.request
from datetime import date
from pathlib import Path


SOURCE_URL = (
    "https://www.onetcenter.org/dl_files/database/"
    "db_31_0_csv/occupation_data.csv"
)
LICENSE_URL = "https://creativecommons.org/licenses/by/4.0/"
SOURCE_PAGE = "https://www.onetcenter.org/database.html"
EXPECTED_BYTES = 268030
EXPECTED_HEADERS = ["O*NET-SOC Code", "Title", "Description"]


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def download_bounded(url: str, destination: Path, max_bytes: int) -> int:
    destination.parent.mkdir(parents=True, exist_ok=True)
    with urllib.request.urlopen(url, timeout=60) as response, destination.open("wb") as out:
        total = 0
        while True:
            chunk = response.read(64 * 1024)
            if not chunk:
                break
            total += len(chunk)
            if total > max_bytes:
                raise RuntimeError(f"source exceeded bounded download limit: {max_bytes} bytes")
            out.write(chunk)
    return total


def read_rows(path: Path) -> list[dict[str, str]]:
    with path.open("r", encoding="utf-8-sig", newline="") as handle:
        reader = csv.DictReader(handle)
        if reader.fieldnames != EXPECTED_HEADERS:
            raise ValueError(f"unexpected O*NET headers: {reader.fieldnames!r}")
        rows = []
        for row in reader:
            if all((row.get(column) or "").strip() for column in EXPECTED_HEADERS):
                rows.append({column: (row[column] or "").strip() for column in EXPECTED_HEADERS})
        return rows


def select_rows(rows: list[dict[str, str]], limit: int) -> list[dict[str, str]]:
    keywords = (
        "software", "data", "web", "network", "security", "database",
        "systems", "computer", "information", "project", "analyst",
    )
    matching = [
        row for row in rows
        if any(keyword in row["Title"].lower() for keyword in keywords)
    ]
    return sorted(matching or rows, key=lambda row: row["O*NET-SOC Code"])[:limit]


def write_sample(rows: list[dict[str, str]], destination: Path) -> None:
    destination.parent.mkdir(parents=True, exist_ok=True)
    with destination.open("w", encoding="utf-8", newline="\n") as handle:
        for row in rows:
            record = {
                "schema_version": "occupational_reference_v1",
                "record_id": f"onet31:{row['O*NET-SOC Code']}",
                "track": "occupational_skill_relationships",
                "source_type": "licensed_public",
                "label_status": "unlabeled_reference",
                "evaluation_eligible": False,
                "candidate_group_id": None,
                "job_group_id": f"onet:{row['O*NET-SOC Code']}",
                "provenance_ref": "onet_31_0_occupation_data",
                "occupation_code": row["O*NET-SOC Code"],
                "occupation_title": row["Title"],
                "occupation_description": row["Description"],
                "evidence_offsets": [],
                "review_required": True,
            }
            handle.write(json.dumps(record, ensure_ascii=False, sort_keys=True) + "\n")


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--output-dir", type=Path, required=True)
    parser.add_argument("--limit", type=int, default=20)
    parser.add_argument("--max-bytes", type=int, default=1_000_000)
    parser.add_argument("--offline-source", type=Path)
    args = parser.parse_args()
    if args.limit < 1 or args.limit > 100:
        parser.error("--limit must be between 1 and 100")

    raw = args.output_dir / "raw" / "onet_occupation_data_31_0.csv"
    if args.offline_source:
        raw.parent.mkdir(parents=True, exist_ok=True)
        raw.write_bytes(args.offline_source.read_bytes())
    else:
        download_bounded(SOURCE_URL, raw, args.max_bytes)

    rows = read_rows(raw)
    selected = select_rows(rows, args.limit)
    prepared = args.output_dir / "prepared" / "onet_occupation_sample_v1.jsonl"
    write_sample(selected, prepared)
    manifest = {
        "schema_version": "screening_acquisition_manifest_v1",
        "source_id": "onet_31_0_occupation_data",
        "source_url": SOURCE_URL,
        "source_page": SOURCE_PAGE,
        "license": "CC BY 4.0",
        "license_url": LICENSE_URL,
        "release": "O*NET 31.0",
        "acquired_at": date.today().isoformat(),
        "raw_path": str(raw).replace("\\", "/"),
        "raw_bytes": raw.stat().st_size,
        "raw_sha256": sha256_file(raw),
        "source_expected_bytes_observed": EXPECTED_BYTES,
        "source_contains_candidate_pii": False,
        "records_in_source": len(rows),
        "records_prepared": len(selected),
        "prepared_path": str(prepared).replace("\\", "/"),
        "prepared_sha256": sha256_file(prepared),
        "evaluation_eligible": False,
        "label_status": "unlabeled_reference",
        "uses": ["occupational skill and title normalization", "reference only"],
        "not_suitable_for": ["resume-JD ground truth", "candidate ranking labels", "human evaluation"],
    }
    manifest_path = args.output_dir / "manifests" / "onet_occupation_sample_v1.json"
    manifest_path.parent.mkdir(parents=True, exist_ok=True)
    manifest_path.write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({"source_rows": len(rows), "prepared_rows": len(selected), **manifest}, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
