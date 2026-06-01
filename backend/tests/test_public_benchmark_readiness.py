from __future__ import annotations

import importlib.util
import json
import subprocess
import sys
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
SCRIPT = ROOT / "scripts" / "run_public_benchmark_readiness.py"
REGISTRY = ROOT / "configs" / "evaluation" / "public_benchmark_candidates.json"


def load_module():
    spec = importlib.util.spec_from_file_location("guardflow_public_benchmark_readiness", SCRIPT)
    module = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


def test_registry_schema_and_states_are_selection_scaffold_only():
    mod = load_module()
    registry = json.loads(REGISTRY.read_text(encoding="utf-8"))

    assert mod.validate_registry(REGISTRY) == []
    assert registry["schema"] == "guardflow.public_benchmark_candidates.v1"
    assert registry["registry_state"] == "selection_scaffold_only"
    assert registry["evidence_boundary"].startswith("Selection scaffold only")
    assert len(registry["candidates"]) == 5
    assert {candidate["current_state"] for candidate in registry["candidates"]} == {
        "selection_scaffold_only",
        "requires_license_review",
        "requires_user_authorization",
    }
    assert all(candidate["license_check_required"] is True for candidate in registry["candidates"])
    assert all(candidate["license_status"] in {"check_required", "review_required", "authorization_required"} for candidate in registry["candidates"])
    assert all(candidate["data_source_status"] in {"not_selected", "manifest_only_reference", "gated_access_pending"} for candidate in registry["candidates"])


def test_report_builder_keeps_unverified_candidates_null_scored(tmp_path):
    mod = load_module()
    registry = json.loads(REGISTRY.read_text(encoding="utf-8"))

    report = mod.build_report(registry)
    json_path = tmp_path / "public_benchmark_readiness_report.json"
    md_path = tmp_path / "public_benchmark_readiness_report.md"

    mod.write_json_report(report, json_path)
    mod.write_markdown_report(report, md_path)

    assert report["schema"] == "guardflow.public_benchmark_readiness_report.v1"
    assert report["summary"]["candidate_count"] == 5
    assert report["summary"]["selection_scaffold_only_count"] == 2
    assert report["summary"]["requires_license_review_count"] == 2
    assert report["summary"]["requires_user_authorization_count"] == 1
    assert report["summary"]["not_run_count"] == 5
    assert report["summary"]["downloaded_data_count"] == 0
    assert report["summary"]["zero_score_benchmark_count"] == 0
    assert report["summary"]["paper_ready_claim_count"] == 0
    assert all(candidate["benchmark_run_status"] == "not_run" for candidate in report["candidates"])
    assert all(candidate["score"] is None for candidate in report["candidates"])
    assert all(candidate["data_downloaded"] is False for candidate in report["candidates"])
    assert all(candidate["paper_ready_claim"] is False for candidate in report["candidates"])

    report_text = md_path.read_text(encoding="utf-8")
    assert "paper-ready" not in report_text.lower()
    assert "downloaded_data_count`: `0`" in report_text
    assert "Missing or unverified datasets remain null-score rather than zero-score." in report_text

    parsed = json.loads(json_path.read_text(encoding="utf-8"))
    assert parsed["summary"]["zero_score_benchmark_count"] == 0


def test_script_writes_readiness_reports_without_claiming_execution(tmp_path):
    output_dir = tmp_path / "reports"
    completed = subprocess.run(
        [sys.executable, str(SCRIPT), "--output-dir", str(output_dir)],
        cwd=ROOT,
        check=True,
        capture_output=True,
        text=True,
    )

    json_path = output_dir / "public_benchmark_readiness_report.json"
    md_path = output_dir / "public_benchmark_readiness_report.md"

    assert json_path.exists()
    assert md_path.exists()
    assert "zero-score benchmarks" in completed.stdout
    assert "benchmark evidence" not in md_path.read_text(encoding="utf-8").lower()
    assert "paper-ready" not in json_path.read_text(encoding="utf-8").lower()
