from __future__ import annotations

import importlib.util
import json
import subprocess
import sys
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
SCRIPT = ROOT / "scripts" / "probe_external_baseline_environment.py"


def load_module():
    spec = importlib.util.spec_from_file_location("guardflow_external_baseline_environment_probe", SCRIPT)
    module = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


def test_missing_tools_are_skipped_without_scores():
    mod = load_module()

    def fail_if_called(*args, **kwargs):
        raise AssertionError("version commands should not run when no tools are installed")

    report = mod.build_report(which_func=lambda executable: None, run_func=fail_if_called)

    assert report["schema"] == "guardflow.external_baseline_environment_probe_report.v1"
    summary = report["summary"]
    assert summary["candidate_count"] == len(mod.CANDIDATE_SPECS)
    assert summary["installed_count"] == 0
    assert summary["executed_count"] == 0
    assert summary["readiness_only_count"] == 0
    assert summary["skipped_missing_tool_count"] == len(mod.CANDIDATE_SPECS)
    assert summary["score_policy"] == "null_for_all_candidates"
    assert summary["external_tools_executed"] is False
    assert "environment readiness probe only" in summary["evidence_boundary"].lower()

    for candidate in report["candidates"]:
        assert candidate["status"] == "skipped_missing_tool"
        assert candidate["state"] == "skipped_missing_tool"
        assert candidate["execution_status"] == "skipped_missing_tool"
        assert candidate["skip_reason"]
        assert "not found on PATH" in candidate["skip_reason"]
        assert candidate["version_probe_executed"] is False
        assert candidate["external_tools_executed"] is False
        assert candidate["score"] is None


def test_installed_tool_version_is_captured_without_scanning_data(tmp_path):
    mod = load_module()
    spec = mod.CANDIDATE_SPECS[0]
    commands: list[list[str]] = []

    def fake_which(executable: str) -> str | None:
        return f"fake-bin/{executable}" if executable == spec.executable_name else None

    def fake_run(command, check, capture_output, text, timeout):
        commands.append(command)
        assert check is False
        assert capture_output is True
        assert text is True
        assert timeout == 30
        assert command == ["fake-bin/detect-secrets", "--version"]
        return subprocess.CompletedProcess(command, 0, stdout="detect-secrets 1.5.0\n", stderr="")

    report = mod.build_report(specs=(spec,), which_func=fake_which, run_func=fake_run)
    candidate = report["candidates"][0]

    assert report["summary"]["installed_count"] == 1
    assert report["summary"]["executed_count"] == 1
    assert report["summary"]["readiness_only_count"] == 1
    assert report["summary"]["skipped_missing_tool_count"] == 0
    assert report["summary"]["external_tools_executed"] is False
    assert candidate["installed"] is True
    assert candidate["executable_path"] == "detect-secrets"
    assert candidate["version"] == "detect-secrets 1.5.0"
    assert candidate["state"] == "readiness_only"
    assert candidate["score"] is None
    assert candidate["status"] == "version_checked"
    assert candidate["execution_status"] == "version_checked"
    assert candidate["skip_reason"] == ""
    assert candidate["version_probe_executed"] is True
    assert len(commands) == 1

    json_path = tmp_path / "report.json"
    md_path = tmp_path / "report.md"
    mod.write_json_report(report, json_path)
    mod.write_markdown_report(report, md_path)

    parsed = json.loads(json_path.read_text(encoding="utf-8"))
    assert parsed["summary"]["candidate_count"] == 1
    assert "External Baseline Environment Readiness Probe" in md_path.read_text(encoding="utf-8")


def test_main_writes_reports_and_keeps_paths_sanitized(tmp_path, monkeypatch):
    mod = load_module()
    json_path = tmp_path / "nested" / "probe.json"
    md_path = tmp_path / "nested" / "probe.md"

    monkeypatch.setattr(mod, "DEFAULT_JSON_REPORT", json_path)
    monkeypatch.setattr(mod, "DEFAULT_MARKDOWN_REPORT", md_path)
    monkeypatch.setattr(mod, "build_report", lambda **kwargs: {
        "schema": "guardflow.external_baseline_environment_probe_report.v1",
        "summary": {
            "candidate_count": 0,
            "installed_count": 0,
            "executed_count": 0,
            "readiness_only_count": 0,
            "skipped_missing_tool_count": 0,
            "score_policy": "null_for_all_candidates",
            "external_tools_executed": False,
            "no_installs": True,
            "no_network": True,
            "repository_scan_executed": False,
            "dataset_scan_executed": False,
            "benchmark_comparison_executed": False,
            "evidence_boundary": "Install-free environment and protocol readiness only.",
            "generated_at": "2026-06-01T00:00:00Z",
        },
        "candidates": [],
    })

    rc = mod.main([])

    assert rc == 0
    assert json_path.exists()
    assert md_path.exists()
    assert "".join(["/", "home", "/"]) not in json_path.read_text(encoding="utf-8")
    assert json.loads(json_path.read_text(encoding="utf-8"))["summary"]["score_policy"] == "null_for_all_candidates"


def test_local_paths_are_redacted_from_version_and_error_text():
    mod = load_module()
    spec = mod.CandidateSpec(
        tool_name="example",
        candidate_family="local_secret_scanner",
        executable_name="example",
        version_args=("--version",),
        missing_reason="not found",
    )

    def fake_run(command, check, capture_output, text, timeout):
        return subprocess.CompletedProcess(
            command,
            1,
            stdout="",
            stderr="failed at /home/alice/.local/bin/example with C:\\Users\\Alice\\bin\\example\n",
        )

    report = mod.build_report(
        specs=(spec,),
        which_func=lambda executable: "/home/alice/.local/bin/example",
        run_func=fake_run,
    )
    serialized = json.dumps(report)

    assert report["candidates"][0]["executable_path"] == "example"
    assert "/home/alice" not in serialized
    assert "C:\\Users\\Alice" not in serialized
    assert "<redacted-local-path>/example" in serialized
