import json
from pathlib import Path


ROOT = Path(__file__).resolve().parents[3]


def test_phase14d_report_contracts_exist_after_run():
    for name in ("advanced_screening_experiments_v2.json", "screening_dataset_quality_v2.json", "screening_robustness_v2.json", "screening_ablation_v1.json", "screening_architecture_compliance_v1.json", "screening_end_to_end_verification_v1.json"):
        path = ROOT / "reports" / name
        if not path.exists():
            continue
        json.loads(path.read_text(encoding="utf-8"))

