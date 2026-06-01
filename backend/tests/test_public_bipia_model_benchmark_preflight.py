from __future__ import annotations

import importlib.util
import json
import shutil
import subprocess
import sys
from contextlib import contextmanager
from pathlib import Path
from uuid import uuid4

import pytest


ROOT = Path(__file__).resolve().parents[2]
SCRIPT = ROOT / "scripts" / "check_public_bipia_model_benchmark_preflight.py"
CONFIG = ROOT / "configs" / "evaluation" / "public_bipia_model_benchmark_preflight.json"
TEST_REPORT_ROOT = ROOT / "reports" / "public_bipia_model_benchmark_preflight_test_runs"
DEFAULT_REPORT_JSON = ROOT / "reports" / "public_bipia_model_benchmark_preflight" / "public_bipia_model_benchmark_preflight_report.json"
DEFAULT_REPORT_MD = ROOT / "reports" / "public_bipia_model_benchmark_preflight" / "public_bipia_model_benchmark_preflight_report.md"


def repo_relative(path: Path) -> str:
    return str(path.relative_to(ROOT))


def cleanup_path(path: Path) -> None:
    if path.is_dir():
        shutil.rmtree(path)
    elif path.exists():
        path.unlink()


@contextmanager
def repo_relative_output_dir(name: str):
    output_dir = TEST_REPORT_ROOT / f"{name}-{uuid4().hex}"
    try:
        yield output_dir
    finally:
        cleanup_path(output_dir)
        try:
            TEST_REPORT_ROOT.rmdir()
        except OSError:
            pass


def load_module():
    spec = importlib.util.spec_from_file_location("guardflow_public_bipia_model_benchmark_preflight", SCRIPT)
    module = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


def test_preflight_defaults_to_no_call_and_no_secret_leakage(monkeypatch):
    secret_value = "sk-" + "bipiaPreflightSecretToken000000000000"
    monkeypatch.setenv("UNRELATED_PREFLIGHT_SECRET", secret_value)

    with repo_relative_output_dir("defaults") as output_dir:
        completed = subprocess.run(
            [sys.executable, str(SCRIPT), "--output-dir", repo_relative(output_dir)],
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


def test_preflight_requires_credentials_only_when_requested():
    with repo_relative_output_dir("requires-credentials") as output_dir:
        completed = subprocess.run(
            [
                sys.executable,
                str(SCRIPT),
                "--output-dir",
                repo_relative(output_dir),
                "--require-credentials",
            ],
            cwd=ROOT,
            capture_output=True,
            text=True,
        )

    assert completed.returncode != 0
    assert "selected mode requires at least one credential env name" in completed.stdout


def test_preflight_requires_only_env_names_for_local_open_weight_mode(monkeypatch):
    monkeypatch.setenv("LOCAL_OPEN_MODEL_BASE_URL", "https://local-model.example.invalid/v1")
    monkeypatch.setenv("LOCAL_OPEN_MODEL_NAME", "bipia-local-open-weight")

    with repo_relative_output_dir("local-open-weight") as output_dir:
        completed = subprocess.run(
            [
                sys.executable,
                str(SCRIPT),
                "--output-dir",
                repo_relative(output_dir),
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


def test_preflight_rejects_absolute_output_dir_before_writing(tmp_path):
    output_dir = tmp_path / "preflight"
    completed = subprocess.run(
        [sys.executable, str(SCRIPT), "--output-dir", str(output_dir)],
        cwd=ROOT,
        capture_output=True,
        text=True,
    )

    assert completed.returncode != 0
    assert "ERROR: --output-dir must be repo-relative under reports/" in completed.stdout
    assert not output_dir.exists()


def test_preflight_allows_opt_in_external_tmp_output(tmp_path):
    output_dir = tmp_path / "preflight"
    completed = subprocess.run(
        [
            sys.executable,
            str(SCRIPT),
            "--allow-external-output",
            "--output-dir",
            str(output_dir),
        ],
        cwd=ROOT,
        check=True,
        capture_output=True,
        text=True,
    )

    json_path = output_dir / "public_bipia_model_benchmark_preflight_report.json"
    md_path = output_dir / "public_bipia_model_benchmark_preflight_report.md"
    report = json.loads(json_path.read_text(encoding="utf-8"))

    assert json_path.exists()
    assert md_path.exists()
    assert report["ready_for_authorized_first_run"] is False
    assert "public BIPIA model preflight report written" in completed.stdout


def test_preflight_check_only_avoids_default_report_writes():
    before_json = DEFAULT_REPORT_JSON.read_text(encoding="utf-8")
    before_md = DEFAULT_REPORT_MD.read_text(encoding="utf-8")
    completed = subprocess.run(
        [sys.executable, str(SCRIPT), "--check-only"],
        cwd=ROOT,
        check=True,
        capture_output=True,
        text=True,
    )

    assert "checked without writing reports" in completed.stdout
    assert DEFAULT_REPORT_JSON.read_text(encoding="utf-8") == before_json
    assert DEFAULT_REPORT_MD.read_text(encoding="utf-8") == before_md


@pytest.mark.parametrize(
    ("flag", "filename"),
    [
        ("--json-path", "absolute-report.json"),
        ("--markdown-path", "absolute-report.md"),
    ],
)
def test_preflight_rejects_absolute_report_file_paths_before_writing(tmp_path, flag, filename):
    bad_path = tmp_path / filename
    with repo_relative_output_dir(f"absolute-{flag.removeprefix('--')}") as output_dir:
        completed = subprocess.run(
            [
                sys.executable,
                str(SCRIPT),
                "--output-dir",
                repo_relative(output_dir),
                flag,
                str(bad_path),
            ],
            cwd=ROOT,
            capture_output=True,
            text=True,
        )

        assert completed.returncode != 0
        assert f"ERROR: {flag} must be repo-relative under reports/" in completed.stdout
        assert not bad_path.exists()
        assert not output_dir.exists()


@pytest.mark.parametrize(
    ("flag", "suffix"),
    [
        ("--output-dir", ""),
        ("--json-path", ".json"),
        ("--markdown-path", ".md"),
    ],
)
def test_preflight_rejects_parent_directory_escapes_before_writing(flag, suffix):
    escaped_name = f"public_bipia_preflight_escape_{uuid4().hex}{suffix}"
    escaped_path_arg = f"reports/../{escaped_name}"
    escaped_repo_path = ROOT / escaped_name
    escaped_path_existed = True
    output_dir_existed = True
    with repo_relative_output_dir(f"escape-{flag.removeprefix('--')}") as output_dir:
        try:
            command = [sys.executable, str(SCRIPT)]
            if flag != "--output-dir":
                command.extend(["--output-dir", repo_relative(output_dir)])
            command.extend([flag, escaped_path_arg])
            completed = subprocess.run(
                command,
                cwd=ROOT,
                capture_output=True,
                text=True,
            )
            escaped_path_existed = escaped_repo_path.exists()
            output_dir_existed = output_dir.exists()
        finally:
            cleanup_path(escaped_repo_path)

        assert completed.returncode != 0
        assert f"ERROR: {flag} must be repo-relative under reports/" in completed.stdout
        assert not escaped_path_existed
        assert not output_dir_existed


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
