import importlib.util
import json
import tempfile
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
SPEC = importlib.util.spec_from_file_location("prepare_screening_dataset", ROOT / "scripts" / "prepare_screening_dataset.py")
MODULE = importlib.util.module_from_spec(SPEC)
assert SPEC and SPEC.loader
SPEC.loader.exec_module(MODULE)


class ScreeningPreparationTests(unittest.TestCase):
    def test_fictional_pilot_is_valid_and_non_gold(self):
        result = MODULE.prepare(ROOT)
        self.assertTrue(result["valid"], result)
        self.assertEqual(result["combined"]["records"], 21)
        self.assertGreater(result["combined"]["hard_negative_records"], 0)
        self.assertEqual(result["combined"]["group_split_conflicts"], {})

    def test_skill_offsets_are_checked(self):
        record = {
            "schema_version": "screening_dataset_v2", "track": "skill_possession", "record_id": "bad",
            "candidate_group_id": "c", "document_group_id": "d", "job_group_id": "j", "split": "development",
            "source_type": "fictional", "label_status": "synthetic_development", "human_label": False,
            "evaluation_eligible": False, "provenance_ref": "test", "review_required": True,
            "text": "Used Python", "skill_id": "python", "canonical_name": "Python", "mention": "Python",
            "start": 0, "end": 6, "status": "applied", "evidence_quality": "direct", "negated": False,
            "aspirational": False,
        }
        errors = MODULE.validate_record(record, "test")
        self.assertTrue(any("offsets" in error for error in errors))

    def test_synthetic_human_label_is_rejected(self):
        record = {
            "schema_version": "screening_dataset_v2", "track": "requirements", "record_id": "bad",
            "candidate_group_id": "c", "document_group_id": "d", "job_group_id": "j", "split": "development",
            "source_type": "fictional", "label_status": "synthetic_development", "human_label": True,
            "evaluation_eligible": False, "provenance_ref": "test", "review_required": True,
            "requirement_id": "r", "skill_id": "python", "evidence_text": "Python", "priority": "mandatory",
        }
        errors = MODULE.validate_record(record, "test")
        self.assertTrue(any("synthetic development" in error for error in errors))


if __name__ == "__main__":
    unittest.main()
