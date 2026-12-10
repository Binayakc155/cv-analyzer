import importlib.util
import json
import tempfile
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
SPEC = importlib.util.spec_from_file_location("validate_benchmark", ROOT / "scripts" / "validate_benchmark.py")
MODULE = importlib.util.module_from_spec(SPEC)
assert SPEC and SPEC.loader
SPEC.loader.exec_module(MODULE)


class BenchmarkValidatorTests(unittest.TestCase):
    def test_foundation_templates_are_valid(self):
        result = MODULE.validate(ROOT)
        self.assertTrue(result["valid"], result["errors"])
        self.assertEqual(result["screening_template_records"], 2)
        self.assertEqual(result["consistency_template_records"], 2)
        self.assertEqual(result["human_gold_records"], 0)

    def test_invalid_consistency_label_is_rejected(self):
        with tempfile.TemporaryDirectory() as directory:
            temporary_root = Path(directory)
            for relative in ("schemas", "templates", "manifests"):
                (temporary_root / relative).mkdir()
            for relative in ("templates/screening_examples_v1.jsonl", "schemas/screening_annotation_schema_v1.json", "schemas/consistency_annotation_schema_v1.json", "schemas/data_dictionary_v1.json"):
                source = ROOT / relative
                (temporary_root / relative).write_text(source.read_text(encoding="utf-8"), encoding="utf-8")
            consistency = json.loads((ROOT / "templates/consistency_examples_v1.jsonl").read_text(encoding="utf-8").splitlines()[0])
            consistency["relation_label"] = "fraud"
            (temporary_root / "templates/consistency_examples_v1.jsonl").write_text(json.dumps(consistency) + "\n", encoding="utf-8")
            (temporary_root / "manifests/benchmark_manifest_v1.json").write_text(json.dumps({"status": "foundation_templates_only", "data_present": False, "human_gold_labels_present": False}), encoding="utf-8")
            result = MODULE.validate(temporary_root)
            self.assertFalse(result["valid"])
            self.assertTrue(any("invalid relation_label" in error for error in result["errors"]))


if __name__ == "__main__":
    unittest.main()
