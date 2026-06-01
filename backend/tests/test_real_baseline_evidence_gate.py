from __future__ import annotations

import importlib.util
import json
import shutil
import sys
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
SCRIPT = ROOT / "scripts" / "check_real_baseline_evidence_gate.py"


def load_module():
    spec = importlib.util.spec_from_file_location("guardflow_real_baseline_evidence_gate", SCRIPT)
    module = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


def copy_d0_projection_fixture(tmp_path: Path) -> dict[str, Path]:
    source_dir = ROOT / "reports" / "external_baselines" / "detect_secrets_d0_projection"
    fixture_dir = tmp_path / "detect_secrets_d0_projection"
    paths = {
        "raw": fixture_dir / "raw" / "detect_secrets.json",
        "normalized": fixture_dir / "normalized" / "detect_secrets_results.jsonl",
        "summary": fixture_dir / "detect_secrets_d0_projection_summary.json",
        "markdown": fixture_dir / "detect_secrets_d0_projection_report.md",
    }
    for path in paths.values():
        path.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy2(source_dir / "raw" / "detect_secrets.json", paths["raw"])
    shutil.copy2(source_dir / "normalized" / "detect_secrets_results.jsonl", paths["normalized"])
    shutil.copy2(source_dir / "detect_secrets_d0_projection_summary.json", paths["summary"])
    shutil.copy2(source_dir / "detect_secrets_d0_projection_report.md", paths["markdown"])
    return paths


def copy_fixture_baseline_bundle(tmp_path: Path) -> dict[str, Path]:
    source_dir = ROOT / "reports" / "external_baseline_runs" / "detect_secrets_d0_fixture_scope"
    fixture_dir = tmp_path / "detect_secrets_d0_fixture_scope"
    paths = {
        "raw": fixture_dir / "raw" / "detect_secrets.json",
        "normalized": fixture_dir / "normalized" / "detect_secrets_results.jsonl",
        "summary": fixture_dir / "detect_secrets_fixture_baseline_summary.json",
        "markdown": fixture_dir / "detect_secrets_fixture_baseline_report.md",
        "checksums": fixture_dir / "artifact_checksums.sha256",
    }
    for path in paths.values():
        path.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy2(source_dir / "raw" / "detect_secrets.json", paths["raw"])
    shutil.copy2(source_dir / "normalized" / "detect_secrets_results.jsonl", paths["normalized"])
    shutil.copy2(source_dir / "detect_secrets_fixture_baseline_summary.json", paths["summary"])
    shutil.copy2(source_dir / "detect_secrets_fixture_baseline_report.md", paths["markdown"])
    shutil.copy2(source_dir / "artifact_checksums.sha256", paths["checksums"])
    return paths


def test_detect_secrets_projection_fixture_shape_is_accepted(tmp_path):
    mod = load_module()
    paths = copy_d0_projection_fixture(tmp_path)

    result = mod.audit_detect_secrets_d0_projection(
        raw_path=paths["raw"],
        normalized_path=paths["normalized"],
        summary_path=paths["summary"],
        markdown_path=paths["markdown"],
        enforce_summary_output_refs=False,
    )

    assert result["state"] == mod.ACCEPTED_CONTROLLED_PROJECTION
    assert result["issues"] == []
    assert result["checks"]["metric_scope_case_count"] == 150
    assert result["checks"]["unsupported_case_count_excluded"] == 200
    assert result["claim_scope"] == "controlled_synthetic_secret_scanner_projection_only"


def test_detect_secrets_fixture_baseline_bundle_is_accepted(tmp_path):
    mod = load_module()
    paths = copy_fixture_baseline_bundle(tmp_path)

    result = mod.audit_detect_secrets_fixture_baseline(
        raw_path=paths["raw"],
        normalized_path=paths["normalized"],
        summary_path=paths["summary"],
        markdown_path=paths["markdown"],
        checksums_path=paths["checksums"],
        enforce_summary_output_refs=False,
    )

    assert result["state"] == mod.ACCEPTED_CONTROLLED_PROJECTION
    assert result["manuscript_claim_allowed"] is True
    assert result["checks"]["scanned_case_count"] == 150
    assert result["checks"]["metric_scope_case_count"] == 150
    assert result["checks"]["unsupported_case_count_excluded"] == 200
    assert result["checks"]["raw_findings_count"] == 118
    assert result["checks"]["paper_ready_external_metrics"] is False
    assert result["claim_scope"] == "preflight_approved_fixture_scope_only"
    assert result["decision_note"].startswith("Fixture-scoped first external baseline evidence")


def test_fixture_baseline_gate_rejects_missing_required_file(tmp_path):
    mod = load_module()
    paths = copy_fixture_baseline_bundle(tmp_path)
    paths["checksums"].unlink()

    result = mod.audit_detect_secrets_fixture_baseline(
        raw_path=paths["raw"],
        normalized_path=paths["normalized"],
        summary_path=paths["summary"],
        markdown_path=paths["markdown"],
        checksums_path=paths["checksums"],
        enforce_summary_output_refs=False,
    )

    assert result["state"] == mod.NOT_PAPER_READY
    assert any("checksum manifest missing" in issue for issue in result["issues"])


def test_fixture_baseline_gate_rejects_metric_and_boundary_regressions(tmp_path):
    mod = load_module()
    paths = copy_fixture_baseline_bundle(tmp_path)
    summary = json.loads(paths["summary"].read_text(encoding="utf-8"))
    summary["metrics"]["paper_ready_external_metrics"] = True
    summary["metrics"].pop("confusion")
    summary["projection"]["scanned_case_count"] = 149
    summary["raw_status"]["findings_count"] = 117
    summary["evidence_boundary"] = "Real detect-secrets run with broad scope."
    summary["limitations"] = ["Broad scope."]
    paths["summary"].write_text(json.dumps(summary, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    paths["markdown"].write_text(
        "# GuardFlow detect-secrets Preflight-Scoped Fixture Baseline\n\n"
        "External CLI executed: `true`\n"
        "Network/API/LLM/install/credential use: `false`\n",
        encoding="utf-8",
    )

    result = mod.audit_detect_secrets_fixture_baseline(
        raw_path=paths["raw"],
        normalized_path=paths["normalized"],
        summary_path=paths["summary"],
        markdown_path=paths["markdown"],
        checksums_path=paths["checksums"],
        enforce_summary_output_refs=False,
    )

    assert result["state"] == mod.NOT_PAPER_READY
    assert any("metrics.paper_ready_external_metrics must be false" in issue for issue in result["issues"])
    assert any("metrics.confusion must be 50/0/100/0" in issue for issue in result["issues"])
    assert any("scanned_case_count must be 150" in issue for issue in result["issues"])
    assert any("raw findings count must be 118" in issue for issue in result["issues"])
    assert any("missing boundary language for controlled/internal scope" in issue for issue in result["issues"])
    assert any("Markdown report must state that not external-validity" in issue for issue in result["issues"])


def test_gate_rejects_overclaiming_and_unsupported_as_negative(tmp_path):
    mod = load_module()
    paths = copy_d0_projection_fixture(tmp_path)
    summary = json.loads(paths["summary"].read_text(encoding="utf-8"))
    summary["projection"]["excluded_cases_not_scored_as_negatives"] = False
    summary["metrics"]["metric_scope_case_count"] = 350
    summary["metrics"]["unsupported_case_count_excluded"] = 0
    summary["metrics"]["paper_ready_external_metrics"] = True
    paths["summary"].write_text(json.dumps(summary, indent=2, sort_keys=True) + "\n", encoding="utf-8")

    result = mod.audit_detect_secrets_d0_projection(
        raw_path=paths["raw"],
        normalized_path=paths["normalized"],
        summary_path=paths["summary"],
        markdown_path=paths["markdown"],
        enforce_summary_output_refs=False,
    )

    assert result["state"] == mod.NOT_PAPER_READY
    assert result["manuscript_claim_allowed"] is False
    assert any("unsupported rows must be excluded" in issue for issue in result["issues"])
    assert any("metric_scope_case_count must be 150" in issue for issue in result["issues"])
    assert any("paper_ready_external_metrics must be false" in issue for issue in result["issues"])


def test_environment_probe_classifies_readiness_and_missing_tools(tmp_path):
    mod = load_module()
    json_path = tmp_path / "environment_probe.json"
    markdown_path = tmp_path / "environment_probe.md"
    payload = {
        "schema": "guardflow.external_baseline_environment_probe_report.v1",
        "summary": {
            "candidate_count": 5,
            "installed_count": 1,
            "executed_count": 1,
            "external_tools_executed": False,
            "no_installs": True,
            "no_network": True,
            "repository_scan_executed": False,
            "dataset_scan_executed": False,
            "benchmark_comparison_executed": False,
            "evidence_boundary": "Install-free environment readiness probe only.",
            "generated_at": "2026-06-01T00:00:00Z",
        },
        "candidates": [
            {
                "tool_name": "detect-secrets",
                "candidate_family": "local_secret_scanner",
                "installed": True,
                "execution_status": "version_checked",
                "status": "version_checked",
                "version": "1.5.0",
                "skip_reason": "",
            },
            {
                "tool_name": "gitleaks",
                "candidate_family": "local_secret_scanner",
                "installed": False,
                "execution_status": "skipped_missing_tool",
                "status": "skipped_missing_tool",
                "version": "",
                "skip_reason": "not found on PATH by install-free local probe",
            },
            {
                "tool_name": "trufflehog",
                "candidate_family": "local_secret_scanner",
                "installed": False,
                "execution_status": "skipped_missing_tool",
                "status": "skipped_missing_tool",
                "version": "",
                "skip_reason": "not found on PATH by install-free local probe",
            },
            {
                "tool_name": "semgrep",
                "candidate_family": "local_static_analysis",
                "installed": False,
                "execution_status": "skipped_missing_tool",
                "status": "skipped_missing_tool",
                "version": "",
                "skip_reason": "not found on PATH by install-free local probe",
            },
            {
                "tool_name": "ggshield",
                "candidate_family": "local_secret_scanner",
                "installed": False,
                "execution_status": "skipped_missing_tool",
                "status": "skipped_missing_tool",
                "version": "",
                "skip_reason": "not found on PATH by install-free local probe",
            },
        ],
    }
    json_path.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")
    markdown_path.write_text("# Environment Probe\n\nReadiness probe only.\n", encoding="utf-8")

    package, tools = mod.audit_environment_probe(json_path=json_path, markdown_path=markdown_path)
    states = {tool["tool_name"]: tool["state"] for tool in tools}

    assert package["state"] == mod.READINESS_ONLY
    assert states["detect-secrets"] == mod.READINESS_ONLY
    assert states["gitleaks"] == mod.SKIPPED_MISSING_TOOL
    assert states["trufflehog"] == mod.SKIPPED_MISSING_TOOL
    assert states["semgrep"] == mod.SKIPPED_MISSING_TOOL
    assert states["ggshield"] == mod.SKIPPED_MISSING_TOOL
    assert all(tool["manuscript_claim_allowed"] is False for tool in tools)
