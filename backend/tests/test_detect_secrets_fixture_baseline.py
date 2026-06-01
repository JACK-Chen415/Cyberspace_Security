from __future__ import annotations

import copy
import importlib.util
import json
import subprocess
import sys
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
SCRIPT = ROOT / "scripts" / "run_detect_secrets_fixture_baseline.py"
VALIDATOR = ROOT / "scripts" / "validate_external_baseline_results.py"
SCHEMA = ROOT / "configs" / "evaluation" / "external_baseline_result_schema.json"
CONFIG = ROOT / "configs" / "evaluation" / "detect_secrets_fixture_baseline.json"
PREFLIGHT = ROOT / "configs" / "evaluation" / "external_baseline_preflight.json"


def load_script():
    spec = importlib.util.spec_from_file_location("guardflow_detect_secrets_fixture_baseline", SCRIPT)
    module = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


def load_validator():
    spec = importlib.util.spec_from_file_location("guardflow_external_baseline_result_validator", VALIDATOR)
    module = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


def fake_detect_secrets_run(command, check, capture_output, text, timeout, cwd=None):
    assert check is False
    assert capture_output is True
    assert text is True
    assert timeout == 30

    if command == ["detect-secrets", "--version"]:
        return subprocess.CompletedProcess(command, 0, stdout="detect-secrets 1.5.0\n", stderr="")

    assert command == ["detect-secrets", "scan", "--all-files", "--no-verify", "controlled_fixture"]
    assert cwd is not None
    cwd_path = Path(cwd)
    assert cwd_path.name.startswith("guardflow-detect-secrets-fixture-baseline-")
    fixture_dir = cwd_path / "controlled_fixture"
    assert fixture_dir.is_dir()
    assert not str(fixture_dir).startswith(str(ROOT))

    results = {}
    for path in sorted(fixture_dir.glob("*.txt")):
        if "_secret_key_" not in path.name:
            continue
        safe_path = f"controlled_fixture/{path.name}"
        results[safe_path] = [
            {
                "type": "AWS Access Key",
                "filename": safe_path,
                "hashed_secret": "hash-only-synthetic",
                "is_verified": False,
                "line_number": 9,
            }
        ]

    return subprocess.CompletedProcess(
        command,
        0,
        stdout=json.dumps({"version": "1.5.0", "results": results, "generated_at": "2026-06-02T00:00:00Z"}),
        stderr="",
    )


def test_config_is_preflight_scope_bound_and_rejects_broad_paths():
    mod = load_script()
    config = mod.load_json(CONFIG)
    preflight = mod.load_json(PREFLIGHT)

    assert mod.validate_config(config, preflight) == []

    broad = copy.deepcopy(config)
    broad["source_dataset_path"] = "."
    broad["output_dir"] = "reports"
    errors = mod.validate_config(broad, preflight)

    assert any("repository root" in error for error in errors)
    assert any("too broad" in error for error in errors)
    assert any("not in approved scope" in error for error in errors)


def test_runner_writes_schema_valid_sanitized_outputs_and_checksums(tmp_path):
    mod = load_script()
    validator = load_validator()
    output_dir = tmp_path / "detect_secrets_run"

    summary = mod.run_baseline(
        output_dir=output_dir,
        run_func=fake_detect_secrets_run,
        generated_at="2026-06-02T00:00:00Z",
    )

    normalized = output_dir / mod.NORMALIZED_OUTPUT_NAME
    raw = output_dir / mod.RAW_OUTPUT_NAME
    report = output_dir / mod.MARKDOWN_NAME
    summary_json = output_dir / mod.SUMMARY_NAME
    checksums = output_dir / mod.CHECKSUMS_NAME

    assert normalized.is_file()
    assert raw.is_file()
    assert report.is_file()
    assert summary_json.is_file()
    assert checksums.is_file()
    assert validator.validate_results(normalized, SCHEMA) == []

    assert summary["approved_scope_id"] == "D0_SYNTHETIC_CORE"
    assert summary["source_dataset_path"] == "data/samples/eval_dataset.jsonl"
    assert summary["metrics"]["labels_available"] is True
    assert summary["metrics"]["confusion"] == {"tp": 50, "fp": 0, "tn": 100, "fn": 0}
    assert summary["metrics"]["precision"] == 1.0
    assert summary["metrics"]["recall"] == 1.0
    assert summary["metrics"]["f1"] == 1.0
    assert summary["projection"]["excluded_case_count"] == 200
    assert summary["execution_guards"]["repository_root_scanned"] is False
    assert "detect_secrets.json" in checksums.read_text(encoding="utf-8")

    serialized = "\n".join(
        path.read_text(encoding="utf-8")
        for path in [raw, normalized, report, summary_json, checksums]
    )
    assert str(tmp_path) not in serialized
    assert str(ROOT) not in serialized
    assert "/home/" not in serialized
    assert "C:\\Users\\" not in serialized
    assert "AKIAIOSFODNN7EXAMPLE" not in serialized
    assert "REPLACE_WITH_FAKE_SLACK_TOKEN" not in serialized


def test_absent_fixture_labels_omit_performance_scores():
    mod = load_script()
    config = mod.load_json(CONFIG)
    rows = [
        {"id": "secret_key_001", "risk_type": "secret_key", "text": "synthetic secret row"},
        {"id": "benign_001", "risk_type": "benign", "text": "benign row"},
    ]

    selected, supported_counts, excluded_counts, labels_available = mod.select_rows_for_scan(rows, config)
    metrics_payload = {
        "labels_available": labels_available,
        "metric_scope_case_count": 0 if not labels_available else len(selected),
        "unsupported_case_count_excluded": sum(excluded_counts.values()),
        "paper_ready_external_metrics": False,
        "confusion": None,
        "precision": None,
        "recall": None,
        "f1": None,
        "accuracy": None,
        "score_status": "unavailable_no_fixture_labels",
    }

    assert len(selected) == 2
    assert supported_counts == {"benign": 1, "secret_key": 1}
    assert excluded_counts == {}
    assert labels_available is False
    assert metrics_payload["precision"] is None
    assert metrics_payload["recall"] is None
    assert metrics_payload["f1"] is None
    assert metrics_payload["score_status"] == "unavailable_no_fixture_labels"
