from __future__ import annotations

import importlib.util
import json
import sys
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
SCRIPT = ROOT / "scripts" / "validate_external_baseline_results.py"
SCHEMA = ROOT / "configs" / "evaluation" / "external_baseline_result_schema.json"
MODULE_PATH = ROOT / "backend" / "app" / "evaluation" / "external_baselines.py"


def load_module():
    spec = importlib.util.spec_from_file_location("guardflow_external_baseline_result_validator", SCRIPT)
    module = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


def load_baseline_module():
    spec = importlib.util.spec_from_file_location("guardflow_external_baselines", MODULE_PATH)
    module = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    sys.modules[spec.name] = module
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


def test_detect_secrets_probe_normalizer_emits_schema_valid_smoke_record(tmp_path):
    validator = load_module()
    baselines = load_baseline_module()
    raw_path = tmp_path / "detect_secrets.json"
    output_path = tmp_path / "normalized" / "detect_secrets_results.jsonl"
    raw_path.write_text(
        json.dumps(
            {
                "version": "1.5.0",
                "results": {
                    "reports/external_baselines/detect_secrets_probe/synthetic_fixture/synthetic_app/synthetic_decoys.txt": [
                        {
                            "type": "AWS Access Key",
                            "filename": "reports/external_baselines/detect_secrets_probe/synthetic_fixture/synthetic_app/synthetic_decoys.txt",
                            "line_number": 3,
                            "is_verified": False,
                        }
                    ]
                },
                "generated_at": "2026-06-01T06:45:28Z",
            }
        ),
        encoding="utf-8",
    )

    record = baselines.write_normalized_detect_secrets_probe_result(
        raw_output_path=raw_path,
        output_path=output_path,
    )

    assert record["schema"] == "guardflow.external_baseline_result.v1"
    assert record["baseline_id"] == "detect_secrets_probe_fixture"
    assert record["dataset_id"] == "D0_SYNTHETIC_DETECT_SECRETS_PROBE"
    assert record["prediction"]["kind"] == "risk"
    assert record["prediction"]["details"]["result_claim"] == "synthetic_smoke_only"
    assert validator.validate_results(output_path, SCHEMA, example_mode=True) == []


def test_detect_secrets_probe_normalizer_sanitizes_absolute_paths(tmp_path):
    baselines = load_baseline_module()
    local_home = "/" + "home" + "/alice/tmp/synthetic_decoys.txt"
    repo_fixture = ROOT / "reports" / "external_baselines" / "detect_secrets_probe" / "synthetic_fixture" / "synthetic_app" / "synthetic_decoys.txt"
    raw_payload = {
        "version": "1.5.0",
        "results": {
            str(repo_fixture): [{"type": "AWS Access Key", "filename": str(repo_fixture), "line_number": 3}],
            local_home: [{"type": "Slack Token", "filename": local_home, "line_number": 5}],
        },
        "generated_at": "2026-06-01T06:45:28Z",
    }

    record = baselines.normalize_detect_secrets_probe_result_record(
        raw_payload=raw_payload,
        raw_output_path=ROOT / "reports" / "external_baselines" / "detect_secrets_probe" / "raw" / "detect_secrets.json",
    )
    serialized = json.dumps(record, sort_keys=True)

    assert str(ROOT) not in serialized
    assert local_home not in serialized
    assert record["raw_output_ref"] == "reports/external_baselines/detect_secrets_probe/raw/detect_secrets.json"
    assert "reports/external_baselines/detect_secrets_probe/synthetic_fixture/synthetic_app/synthetic_decoys.txt" in serialized
    assert "synthetic_decoys.txt" in serialized


def test_detect_secrets_probe_normalizer_keeps_smoke_flags_non_paper_ready(tmp_path):
    validator = load_module()
    baselines = load_baseline_module()
    raw_payload = {
        "version": "1.5.0",
        "results": {"synthetic_app/synthetic_decoys.txt": [{"type": "Slack Token", "line_number": 5}]},
        "generated_at": "2026-06-01T06:45:28Z",
    }
    record = baselines.normalize_detect_secrets_probe_result_record(
        raw_payload=raw_payload,
        raw_output_path="reports/external_baselines/detect_secrets_probe/raw/detect_secrets.json",
    )
    details = record["prediction"]["details"]
    path = tmp_path / "detect_secrets_results.jsonl"
    write_jsonl(path, [record])

    assert details["synthetic_fixture_only"] is True
    assert details["no_network_access"] is True
    assert details["no_real_llm_calls"] is True
    assert details["paper_ready_external_metrics"] is False
    assert details["result_claim"] == "synthetic_smoke_only"
    assert "precision" not in details
    assert "recall" not in details
    assert "f1" not in details
    assert validator.validate_results(path, SCHEMA, example_mode=True) == []
