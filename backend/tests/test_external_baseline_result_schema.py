from __future__ import annotations

import importlib.util
import json
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
SCRIPT = ROOT / "scripts" / "validate_external_baseline_results.py"
SCHEMA = ROOT / "configs" / "evaluation" / "external_baseline_result_schema.json"


def load_module():
    spec = importlib.util.spec_from_file_location("guardflow_external_baseline_result_validator", SCRIPT)
    module = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    spec.loader.exec_module(module)
    return module


def write_jsonl(path: Path, rows: list[dict]) -> None:
    path.write_text("".join(json.dumps(row) + "\n" for row in rows), encoding="utf-8")


def test_valid_synthetic_example_passes(tmp_path):
    mod = load_module()
    path = tmp_path / "external_baseline_results.example.jsonl"
    mod.write_jsonl(path, mod.build_example_records())

    assert mod.validate_results(path, SCHEMA, example_mode=True) == []


def test_missing_required_fields_fail(tmp_path):
    mod = load_module()
    row = mod.build_example_records()[0]
    row.pop("raw_output_ref")
    path = tmp_path / "missing_required.jsonl"
    write_jsonl(path, [row])

    errors = mod.validate_results(path, SCHEMA)

    assert any("missing required fields" in error and "raw_output_ref" in error for error in errors)


def test_unsupported_and_skipped_records_cannot_be_zero_score_predictions(tmp_path):
    mod = load_module()
    rows = mod.build_example_records()
    unsupported = rows[1]
    skipped = rows[2]
    unsupported["score"] = 0
    skipped["score"] = 0
    path = tmp_path / "bad_zero_scores.jsonl"
    write_jsonl(path, [unsupported, skipped])

    errors = mod.validate_results(path, SCHEMA, example_mode=True)

    assert any("unsupported records must use score=null" in error for error in errors)
    assert any("skipped records must use score=null" in error for error in errors)


def test_generated_example_has_no_secret_or_absolute_local_path_leaks(tmp_path):
    mod = load_module()
    path = tmp_path / "generated_example.jsonl"
    mod.write_jsonl(path, mod.build_example_records())
    text = path.read_text(encoding="utf-8")

    assert "".join(["/", "home", "/"]) not in text
    assert "C:\\Users\\" not in text
    assert "sk-" not in text
    assert "AKIA" not in text
    assert mod.validate_results(path, SCHEMA, example_mode=True) == []


def test_example_mode_rejects_aggregate_benchmark_metric_claims(tmp_path):
    mod = load_module()
    row = mod.build_example_records()[0]
    row["prediction"]["details"]["precision"] = 1.0
    path = tmp_path / "bad_metric_claim.jsonl"
    write_jsonl(path, [row])

    errors = mod.validate_results(path, SCHEMA, example_mode=True)

    assert any("benchmark metric claim field" in error for error in errors)
