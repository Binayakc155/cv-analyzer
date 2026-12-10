"""Acquire and sample the official SNLI 1.0 archive for NLI transfer only."""

from __future__ import annotations

import argparse
import hashlib
import json
import urllib.request
import zipfile
from collections import Counter
from datetime import date
from pathlib import Path


SOURCE_URL = "https://nlp.stanford.edu/projects/snli/snli_1.0.zip"
SOURCE_PAGE = "https://nlp.stanford.edu/projects/snli/"
LICENSE = "CC BY-SA 4.0"
LICENSE_URL = "https://creativecommons.org/licenses/by-sa/4.0/"
LABELS = ("entailment", "contradiction", "neutral")


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def download(url: str, destination: Path, max_bytes: int) -> int:
    temporary = destination.with_suffix(destination.suffix + ".part")
    destination.parent.mkdir(parents=True, exist_ok=True)
    with urllib.request.urlopen(url, timeout=90) as response, temporary.open("wb") as out:
        total = 0
        while True:
            chunk = response.read(128 * 1024)
            if not chunk:
                break
            total += len(chunk)
            if total > max_bytes:
                raise RuntimeError(f"archive exceeded {max_bytes} bytes")
            out.write(chunk)
    temporary.replace(destination)
    return total


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--output-dir", type=Path, required=True)
    parser.add_argument("--sample-per-label", type=int, default=300)
    parser.add_argument("--max-archive-bytes", type=int, default=120_000_000)
    args = parser.parse_args()
    if args.sample_per_label < 1 or args.sample_per_label > 1000:
        parser.error("--sample-per-label must be between 1 and 1000")

    raw = args.output_dir / "raw" / "snli_1.0.zip"
    if not raw.exists() or raw.stat().st_size == 0:
        download(SOURCE_URL, raw, args.max_archive_bytes)
    if raw.stat().st_size > args.max_archive_bytes:
        raise RuntimeError("existing archive exceeds configured limit")

    selected = {label: [] for label in LABELS}
    with zipfile.ZipFile(raw) as archive:
        member = "snli_1.0/snli_1.0_train.jsonl"
        info = archive.getinfo(member)
        if info.file_size > 500_000_000:
            raise RuntimeError("unexpectedly large SNLI member")
        with archive.open(info) as handle:
            for line in handle:
                record = json.loads(line)
                label = record.get("gold_label")
                if label in selected and len(selected[label]) < args.sample_per_label:
                    selected[label].append({
                        "pair_id": record.get("pairID"),
                        "premise": record.get("sentence1"),
                        "hypothesis": record.get("sentence2"),
                        "label": label,
                        "annotator_labels": record.get("annotator_labels", []),
                    })
                if all(len(values) >= args.sample_per_label for values in selected.values()):
                    break

    rows = [row for label in LABELS for row in selected[label]]
    prepared = args.output_dir / "prepared" / "snli_transfer_sample_v1.jsonl"
    prepared.parent.mkdir(parents=True, exist_ok=True)
    with prepared.open("w", encoding="utf-8", newline="\n") as out:
        for index, row in enumerate(rows, 1):
            output = {
                "schema_version": "nli_transfer_dataset_v1",
                "record_id": f"snli1:{index:04d}",
                "source_type": "licensed_public",
                "label_status": "original_public_label",
                "human_label": True,
                "evaluation_eligible": False,
                "provenance_ref": "snli_1_0_official_train",
                "premise": row["premise"],
                "hypothesis": row["hypothesis"],
                "label": row["label"],
                "pair_id": row["pair_id"],
                "annotator_labels": row["annotator_labels"],
                "domain": "general_nli_out_of_domain",
                "review_required": True,
            }
            out.write(json.dumps(output, ensure_ascii=False, sort_keys=True) + "\n")

    manifest = {
        "schema_version": "nli_transfer_manifest_v1",
        "source_id": "snli_1_0",
        "source_url": SOURCE_URL,
        "source_page": SOURCE_PAGE,
        "release": "SNLI 1.0",
        "license": LICENSE,
        "license_url": LICENSE_URL,
        "acquired_at": date.today().isoformat(),
        "raw_path": str(raw).replace("\\", "/"),
        "raw_bytes": raw.stat().st_size,
        "raw_sha256": sha256(raw),
        "prepared_path": str(prepared).replace("\\", "/"),
        "prepared_bytes": prepared.stat().st_size,
        "prepared_sha256": sha256(prepared),
        "records": len(rows),
        "label_counts": dict(Counter(row["label"] for row in rows)),
        "human_labels": len(rows),
        "evaluation_eligible": 0,
        "intended_use": "general NLI transfer and contradiction-method development",
        "not_suitable_for": ["CV integrity ground truth", "resume contradiction evaluation", "hiring decisions"],
    }
    manifest_path = args.output_dir / "manifests" / "snli_transfer_sample_v1.json"
    manifest_path.parent.mkdir(parents=True, exist_ok=True)
    manifest_path.write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(manifest, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
