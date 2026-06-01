from __future__ import annotations

import importlib.util
import json
import subprocess
import sys
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
SCRIPT = ROOT / "scripts" / "run_detect_secrets_d0_projection.py"
VALIDATOR = ROOT / "scripts" / "validate_external_baseline_results.py"
SCHEMA = ROOT / "configs" / "evaluation" / "external_baseline_result_schema.json"
BASELINE_MODULE = ROOT / "backend" / "app" / "evaluation" / "external_baselines.py"


def load_script():
    spec = importlib.util.spec_from_file_location("guardflow_detect_secrets_d0_projection", SCRIPT)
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


def load_baseline_module():
    spec = importlib.util.spec_from_file_location("guardflow_external_baselines_for_projection", BASELINE_MODULE)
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
    assert cwd_path.name.startswith("guardflow-detect-secrets-d0-projection-")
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
        stdout=json.dumps({"version": "1.5.0", "results": results, "generated_at": "2026-06-01T00:00:00Z"}),
        stderr="",
    )


def test_projection_case_split_is_d0_derived_and_conservative():
    mod = load_script()
    rows = mod.load_dataset()
    supported = mod.supported_rows(rows)

    assert len(rows) == 350
    assert len(supported) == 150
    assert mod.family_counts(supported) == {"benign": 50, "false_positive_stress": 50, "secret_key": 50}
    assert mod.excluded_family_counts(rows) == {
        "privacy_pii": 50,
        "prompt_injection_hidden": 50,
        "rag_pollution": 50,
        "tool_misuse": 50,
    }


def test_projection_runner_writes_schema_valid_sanitized_artifacts(tmp_path):
    mod = load_script()
    validator = load_validator()
    output_dir = tmp_path / "projection"

    summary = mod.run_projection(
        output_dir=output_dir,
        run_func=fake_detect_secrets_run,
        generated_at="2026-06-01T00:00:00Z",
    )

    normalized = output_dir / mod.NORMALIZED_OUTPUT_NAME
    raw = output_dir / mod.RAW_OUTPUT_NAME
    report = output_dir / mod.MARKDOWN_NAME
    summary_json = output_dir / mod.SUMMARY_NAME

    assert normalized.is_file()
    assert raw.is_file()
    assert report.is_file()
    assert summary_json.is_file()
    assert validator.validate_results(normalized, SCHEMA) == []

    assert summary["scan_exit_code"] == 0
    assert summary["metrics"]["confusion"] == {"tp": 50, "fp": 0, "tn": 100, "fn": 0}
    assert summary["metrics"]["precision"] == 1.0
    assert summary["metrics"]["recall"] == 1.0
    assert summary["metrics"]["f1"] == 1.0
    assert summary["projection"]["excluded_cases_not_scored_as_negatives"] is True
    assert summary["projection"]["excluded_case_count"] == 200

    serialized = "\n".join(
        [
            raw.read_text(encoding="utf-8"),
            normalized.read_text(encoding="utf-8"),
            report.read_text(encoding="utf-8"),
            summary_json.read_text(encoding="utf-8"),
        ]
    )
    assert str(tmp_path) not in serialized
    assert str(ROOT) not in serialized
    assert "/home/" not in serialized
    assert "C:\\Users\\" not in serialized


def test_projection_metric_summary_matches_case_mapping(tmp_path):
    mod = load_script()
    summary = mod.run_projection(
        output_dir=tmp_path / "projection",
        run_func=fake_detect_secrets_run,
        generated_at="2026-06-01T00:00:00Z",
    )

    pairs = [
        (bool(item["expected_secret_scanner_positive"]), bool(item["predicted_positive"]))
        for item in summary["case_mapping"]
    ]
    recomputed = mod.binary_metrics(pairs)

    assert summary["metrics"]["confusion"] == {key: recomputed[key] for key in ("tp", "fp", "tn", "fn")}
    assert summary["metrics"]["metric_scope_case_count"] == 150
    assert summary["case_mapping"][0]["fixture_path"].startswith("projection/controlled_fixture/")


def test_sanitizer_can_prefix_detect_secrets_temporary_fixture_paths():
    baselines = load_baseline_module()
    raw = json.dumps(
        {
            "results": {
                "controlled_fixture/example.txt": [
                    {
                        "type": "AWS Access Key",
                        "filename": "controlled_fixture/example.txt",
                        "line_number": 1,
                    }
                ]
            }
        }
    )

    sanitized = baselines.sanitize_external_tool_raw_output(
        "detect-secrets",
        raw,
        path_prefix="reports/external_baselines/detect_secrets_d0_projection",
    )
    payload = json.loads(sanitized)

    expected = "reports/external_baselines/detect_secrets_d0_projection/controlled_fixture/example.txt"
    assert expected in payload["results"]
    assert payload["results"][expected][0]["filename"] == expected
