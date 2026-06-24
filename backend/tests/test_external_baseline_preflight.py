from __future__ import annotations

import copy
import importlib.util
import subprocess
import sys
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
SCRIPT = ROOT / "scripts" / "check_external_baseline_preflight.py"
CONFIG = ROOT / "configs" / "evaluation" / "external_baseline_preflight.json"


def load_module():
    spec = importlib.util.spec_from_file_location("guardflow_external_baseline_preflight", SCRIPT)
    module = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


def load_config(mod):
    return mod.load_config(CONFIG)


def test_default_config_validates_required_artifacts_and_safe_scopes():
    mod = load_module()
    config = load_config(mod)

    assert mod.validate_config(config) == []


def test_missing_tools_are_skipped_without_scores_or_subprocess_calls():
    mod = load_module()
    config = load_config(mod)

    def fail_if_called(*args, **kwargs):
        raise AssertionError("subprocess probes should not run when tools are absent")

    report = mod.build_report(config, which_func=lambda executable: None, run_func=fail_if_called)

    assert report["schema"] == "guardflow.external_baseline_preflight_report.v1"
    summary = report["summary"]
    assert summary["candidate_count"] == len(config["candidates"])
    assert summary["installed_count"] == 0
    assert summary["missing_tool_count"] == len(config["candidates"])
    assert summary["probe_executed_count"] == 0
    assert summary["ready_for_authorized_run_count"] == 0
    assert summary["skipped_missing_tool_count"] == len(config["candidates"])
    assert summary["baseline_runs_executed"] is False
    assert summary["tool_probes_executed"] is False
    assert summary["score_policy"] == "null_for_all_candidates"

    for candidate in report["candidates"]:
        assert candidate["readiness_status"] == "skipped_missing_tool"
        assert candidate["skip_reason"] == "not found on PATH by install-free local probe"
        assert candidate["version_probe"]["executed"] is False
        assert candidate["help_probe"]["executed"] is False
        assert candidate["baseline_run_executed"] is False
        assert candidate["score"] is None


def test_installed_pinned_tool_runs_only_version_and_help_probes():
    mod = load_module()
    config = load_config(mod)
    config["candidates"] = [copy.deepcopy(config["candidates"][0])]
    commands: list[list[str]] = []

    def fake_which(executable: str) -> str | None:
        return "/tmp/guardflow-bin/detect-secrets" if executable == "detect-secrets" else None

    def fake_run(command, check, capture_output, text, timeout):
        commands.append(command)
        assert check is False
        assert capture_output is True
        assert text is True
        assert timeout == 30
        if command[-1] == "--version":
            return subprocess.CompletedProcess(command, 0, stdout="1.5.0\n", stderr="")
        if command[-1] == "--help":
            return subprocess.CompletedProcess(command, 0, stdout="usage: detect-secrets\n", stderr="")
        raise AssertionError(f"unexpected command: {command}")

    report = mod.build_report(config, which_func=fake_which, run_func=fake_run)
    candidate = report["candidates"][0]

    assert commands == [
        ["/tmp/guardflow-bin/detect-secrets", "--version"],
        ["/tmp/guardflow-bin/detect-secrets", "--help"],
    ]
    assert candidate["installed"] is True
    assert candidate["executable_path"] == "detect-secrets"
    assert candidate["tool_version"] == "1.5.0"
    assert candidate["version_pin_status"] == "pinned_version_verified"
    assert candidate["readiness_status"] == "ready_for_authorized_run"
    assert candidate["baseline_run_executed"] is False
    assert candidate["score"] is None
    assert report["summary"]["ready_for_authorized_run_count"] == 1
    assert report["summary"]["baseline_runs_executed"] is False


def test_installed_unpinned_tool_is_blocked_without_fake_score():
    mod = load_module()
    config = load_config(mod)
    config["candidates"] = [copy.deepcopy(config["candidates"][1])]

    def fake_run(command, check, capture_output, text, timeout):
        output = "gitleaks version 8.0.0\n" if command[-1] == "version" else "usage: gitleaks\n"
        return subprocess.CompletedProcess(command, 0, stdout=output, stderr="")

    report = mod.build_report(config, which_func=lambda executable: "/tmp/guardflow-bin/gitleaks", run_func=fake_run)
    candidate = report["candidates"][0]

    assert candidate["installed"] is True
    assert candidate["tool_version"] == "gitleaks version 8.0.0"
    assert candidate["version_pin_status"] == "version_pin_mismatch"
    assert candidate["readiness_status"] == "blocked_pending_version_pin"
    assert candidate["score"] is None
    assert candidate["baseline_run_executed"] is False
    assert report["summary"]["blocked_pending_version_pin_count"] == 1


def test_unsafe_approved_input_scope_path_fails_validation():
    mod = load_module()
    config = load_config(mod)
    config["approved_input_scopes"][0]["paths"][0] = "/home/alice/private.jsonl"

    errors = mod.validate_config(config)

    assert any("repo-relative and safe" in error for error in errors)


def test_missing_required_project_artifact_fails_validation():
    mod = load_module()
    config = load_config(mod)
    config["required_project_artifacts"][0]["path"] = "reports/missing_required_external_baseline_schema.json"

    errors = mod.validate_config(config)

    assert any("required project artifact is missing" in error for error in errors)
