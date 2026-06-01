from __future__ import annotations

import json
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
REGISTRY = ROOT / "configs" / "evaluation" / "public_benchmark_candidates.json"
REPORT = ROOT / "reports" / "public_benchmark_selection" / "public_benchmark_selection_report.json"
PLAN = ROOT / "docs" / "PUBLIC_EXTERNAL_BENCHMARK_SELECTION_PLAN.md"


def test_selection_registry_marks_one_family_selected_not_run():
    registry = json.loads(REGISTRY.read_text(encoding="utf-8"))
    selected = [candidate for candidate in registry["candidates"] if candidate.get("selection_state") == "selected_not_run"]

    assert registry["schema"] == "guardflow.public_benchmark_candidates.v1"
    assert registry["registry_state"] == "selection_scaffold_only"
    assert len(selected) == 1
    assert selected[0]["candidate_id"] == "public_indirect_prompt_injection_family"
    assert selected[0]["selection_state"] == "selected_not_run"
    assert all(candidate.get("selection_state") in {"selected_not_run", "not_selected"} for candidate in registry["candidates"])


def test_selection_report_keeps_scores_null_and_documents_boundaries():
    report = json.loads(REPORT.read_text(encoding="utf-8"))
    plan = PLAN.read_text(encoding="utf-8")

    assert report["schema"] == "guardflow.public_benchmark_selection_report.v1"
    assert report["current_state"] == "planning"
    assert report["selection_state"] == "selected_not_run"
    assert report["selected_candidate_id"] == "public_indirect_prompt_injection_family"
    assert report["score"] is None
    assert report["benchmark_run_status"] == "not_run"
    assert report["paper_ready_claim"] is False
    assert report["selected_candidate_snapshot"]["score"] is None
    assert report["selected_candidate_snapshot"]["benchmark_run_status"] == "not_run"
    assert report["selected_candidate_snapshot"]["paper_ready_claim"] is False
    assert len(report["license_provenance_checklist"]) == 6
    assert len(report["download_install_boundary"]) == 4
    assert len(report["data_manifest_requirements"]) == 6
    assert len(report["acceptance_tests"]) == 5
    assert "planning artifact only" in plan.lower()
    assert "do not download any dataset or corpus until license and provenance review are complete." in plan.lower()
    assert "selected_not_run" in plan
    assert "dataset download" in plan.lower()
