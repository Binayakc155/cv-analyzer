"""Join O*NET reference tables for the bounded occupation sample."""

from __future__ import annotations

import argparse
import csv
import hashlib
import json
from pathlib import Path


OCCUPATION_TABLES = (
    "software_skills.csv", "transferable_skills.csv", "essential_skills.csv",
    "knowledge.csv", "work_activities.csv", "education.csv",
    "related_occupations.csv",
)
GLOBAL_TABLES = ("content_model_reference.csv",)


def normalize(value: str) -> str:
    return " ".join(value.replace("\ufeff", "").split())


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def load_rows(path: Path) -> list[dict[str, str]]:
    with path.open("r", encoding="utf-8-sig", newline="") as handle:
        reader = csv.DictReader(handle)
        if not reader.fieldnames or "O*NET-SOC Code" not in reader.fieldnames:
            raise ValueError(f"{path} lacks O*NET-SOC Code column")
        return [
            {key: normalize(value or "") for key, value in row.items()}
            for row in reader
            if (row.get("O*NET-SOC Code") or "").strip()
        ]


def load_global_rows(path: Path) -> list[dict[str, str]]:
    with path.open("r", encoding="utf-8-sig", newline="") as handle:
        reader = csv.DictReader(handle)
        if not reader.fieldnames:
            raise ValueError(f"{path} has no header")
        return [
            {key: normalize(value or "") for key, value in row.items()}
            for row in reader
        ]


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--input-dir", type=Path, required=True)
    parser.add_argument("--occupation-sample", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()

    occupation_rows = load_rows(args.occupation_sample)
    occupation_codes = [row["O*NET-SOC Code"] for row in occupation_rows]
    by_code: dict[str, dict[str, list[dict[str, str]]]] = {
        code: {} for code in occupation_codes
    }
    counts = {}
    for filename in OCCUPATION_TABLES:
        rows = load_rows(args.input_dir / filename)
        grouped: dict[str, list[dict[str, str]]] = {code: [] for code in occupation_codes}
        for row in rows:
            code = row["O*NET-SOC Code"]
            if code in grouped:
                grouped[code].append(row)
        table_name = filename.removesuffix(".csv")
        counts[table_name] = sum(len(values) for values in grouped.values())
        for code in occupation_codes:
            by_code[code][table_name] = grouped[code]

    global_counts = {}
    for filename in GLOBAL_TABLES:
        global_counts[filename.removesuffix(".csv")] = len(
            load_global_rows(args.input_dir / filename)
        )

    args.output.parent.mkdir(parents=True, exist_ok=True)
    with args.output.open("w", encoding="utf-8", newline="\n") as handle:
        for occupation in occupation_rows:
            code = occupation["O*NET-SOC Code"]
            record = {
                "schema_version": "occupational_reference_v2",
                "record_id": f"onet31:{code}",
                "source_type": "licensed_public",
                "label_status": "unlabeled_reference",
                "evaluation_eligible": False,
                "review_required": True,
                "provenance_ref": "onet_31_0_reference_bundle",
                "global_reference_row_counts": global_counts,
                "occupation": occupation,
                "related_tables": by_code[code],
            }
            handle.write(json.dumps(record, ensure_ascii=False, sort_keys=True) + "\n")

    result = {
        "schema_version": "onet_reference_preparation_v1",
        "source": "O*NET 31.0",
        "occupation_records": len(occupation_rows),
        "table_row_counts_for_sample": counts,
        "global_reference_row_counts": global_counts,
        "prepared_records": len(occupation_rows),
        "prepared_path": str(args.output).replace("\\", "/"),
        "prepared_sha256": sha256(args.output),
        "human_labels": 0,
        "evaluation_eligible_records": 0,
        "status": "passed",
    }
    report = args.output.with_suffix(".report.json")
    report.write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(result, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
