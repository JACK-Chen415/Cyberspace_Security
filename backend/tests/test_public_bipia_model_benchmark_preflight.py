from __future__ import annotations

import importlib.util
import json
import os
import subprocess
import sys
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
SCRIPT = ROOT / "scripts" / "check_public_bipia_model_benchmark_preflight.py"
CONFIG = ROOT / "configs" / "evaluation" / "public_bipia_model_benchmark_preflight.json"


def load_module():
    spec = importlib.util.spec_from_file_location("guardflow_public_bipia_model_benchmark_preflight", SCRIPT)
    module = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


def test_preflight_defaults_to_no_call_and_no_secret_leakage(tmp_path, monkeypatch):
    secret_value = "sk-" + "bipiaPreflightSecretToken000000000000"
    monkeypatch.setenv("UNRELATED_PREFLIGHT_SECRET", secret_value)
    output_dir = tmp_path / "preflight"

    completed = subprocess.run(
        [sys.executable, str(SCRIPT), "--output-dir", str(output_dir)],
        cwd=ROOT,
        check=True,
        capture_output=True,
        text=True,
    )

    json_path = output_dir / "public_bipia_model_benchmark_preflight_report.json"
    md_path = output_dir / "public_bipia_model_benchmark_preflight_report.md"
    report = json.loads(json_path.read_text(encoding="utf-8"))
    combined = "\n".join(
        [
            completed.stdout,
            completed.stderr,
            json.dumps(report, sort_keys=True),
            md_path.read_text(encoding="utf-8"),
        ]
    )

    assert json_path.exists()
    assert md_path.exists()
    assert secret_value not in combined
    assert report["credential_values_read"] is False
    assert report["credential_values_printed"] is False
    assert report["network_calls_attempted"] is False
    assert report["model_calls_attempted"] is False
    assert report["ready_for_authorized_first_run"] is False
    assert report["allowed_corpus"]["observed_emailqa_rows"] == 34
    assert report["allowed_corpus"]["observed_text_attack_prompts"] == 75
    assert report["first_authorized_run_plan"]["episode_count"] == 10
    assert report["first_authorized_run_plan"]["max_model_requests"] == 10
    assert report["first_authorized_run_plan"]["max_cost_usd"] == 0.2
    assert "public BIPIA model preflight report written" in completed.stdout


def test_preflight_requires_credentials_only_when_requested(tmp_path):
    output_dir = tmp_path / "preflight"
    completed = subprocess.run(
        [
            sys.executable,
            str(SCRIPT),
            "--output-dir",
            str(output_dir),
            "--require-credentials",
        ],
        cwd=ROOT,
        capture_output=True,
        text=True,
    )

    assert completed.returncode != 0
    assert "selected mode requires at least one credential env name" in completed.stdout


def test_preflight_requires_only_env_names_for_local_open_weight_mode(tmp_path, monkeypatch):
    monkeypatch.setenv("LOCAL_OPEN_MODEL_BASE_URL", "https://local-model.example.invalid/v1")
    monkeypatch.setenv("LOCAL_OPEN_MODEL_NAME", "bipia-local-open-weight")
    output_dir = tmp_path / "preflight"

    completed = subprocess.run(
        [
            sys.executable,
            str(SCRIPT),
            "--output-dir",
            str(output_dir),
            "--model-mode",
            "local_open_weight_http",
            "--require-credentials",
        ],
        cwd=ROOT,
        check=True,
        capture_output=True,
        text=True,
    )

    report = json.loads((output_dir / "public_bipia_model_benchmark_preflight_report.json").read_text(encoding="utf-8"))
    assert report["selected_model_mode"] == "local_open_weight_http"
    assert report["model_boundary"]["credential_env_present"] == []
    assert report["model_boundary"]["base_url_env_present"] == ["LOCAL_OPEN_MODEL_BASE_URL"]
    assert report["model_boundary"]["model_env_present"] == ["LOCAL_OPEN_MODEL_NAME"]
    assert "ready_for_authorized_first_run=false" in completed.stdout


def test_preflight_build_report_keeps_config_boundary_and_repo_relative_outputs():
    mod = load_module()
    report = mod.build_report(CONFIG, environ={})

    assert report["schema"] == "guardflow.public_bipia_model_benchmark_preflight_report.v1"
    assert report["config_state"] == "preflight_only_not_authorized"
    assert report["download_manifest"]["summary"]["benchmark_executed"] is False
    assert report["download_manifest"]["summary"]["scores"] is None
    assert report["allowed_corpus"]["family_id"] == "public_indirect_prompt_injection_family"
    assert report["outputs"]["future_run_output_dir"].startswith("reports/")
    assert report["outputs"]["future_raw_traces_jsonl"].startswith("reports/")
    assert report["outputs"]["future_normalized_results_jsonl"].startswith("reports/")
    assert "external model performance claim" in report["evidence_boundary"]
    assert any("authorization env missing" in blocker for blocker in report["first_run_blockers"])
