from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]; sys.path.insert(0, str(ROOT / "evaluation" / "phase14e"))
from src.claims import extract_claims, generate_claim_pairs


def main() -> int:
    parser = argparse.ArgumentParser(); parser.add_argument("--dataset", type=Path, required=True); parser.add_argument("--output", type=Path, required=True); args = parser.parse_args(); rows = [json.loads(line) for line in args.dataset.read_text(encoding="utf-8").splitlines() if line.strip()]
    claim_records = 0; matched_claims = 0; gold_pair_records = 0; retrieved_pair_records = 0; offsets_valid = 0; extracted_total = 0
    for row in rows:
        gold = row.get("source_claims", []); extracted = extract_claims(row["premise"]); extracted_total += len(extracted); claim_records += len(gold); matched_claims += sum(any(claim["text"].lower() in candidate.text.lower() or candidate.text.lower() in claim["text"].lower() for candidate in extracted) for claim in gold); offsets_valid += sum(row["premise"][candidate.start:candidate.end] == candidate.text for candidate in extracted); pairs = generate_claim_pairs(extracted); gold_pair_records += int(len(gold) >= 2); retrieved_pair_records += int(bool(pairs)) if len(gold) >= 2 else 0
    report = {"schema_version": "integrity_claim_pipeline_diagnostics_v2", "dataset": str(args.dataset), "records": len(rows), "gold_claims_from_synthetic_source": claim_records, "extracted_claims": extracted_total, "claim_text_match_recall": matched_claims / max(claim_records, 1), "offset_accuracy": offsets_valid / max(extracted_total, 1), "records_with_gold_pairs": gold_pair_records, "records_with_retrieved_pairs": retrieved_pair_records, "relevant_pair_retrieval_recall": retrieved_pair_records / max(gold_pair_records, 1), "synthetic_only": True, "evaluation_eligible": False, "interpretation": ["Source claims are synthetic reference fields, not human annotations.", "Claim-pair metrics do not equal complete-resume integrity performance."]}; args.output.parent.mkdir(parents=True, exist_ok=True); args.output.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8"); print(json.dumps(report, indent=2)); return 0


if __name__ == "__main__": raise SystemExit(main())
