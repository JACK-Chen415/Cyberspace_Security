from __future__ import annotations

import importlib.util
import json
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
SCRIPT = ROOT / "scripts" / "check_annotation_agreement_evidence_gate.py"
TEMPLATE = ROOT / "data" / "heldout_eval" / "annotation_package" / "annotation_template.jsonl"
HELDOUT_SEED = ROOT / "data" / "heldout_eval" / "heldout_seed.jsonl"


def load_module():
    spec = importlib.util.spec_from_file_location("guardflow_annotation_agreement_evidence_gate", SCRIPT)
    module = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    spec.loader.exec_module(module)
    return module


def test_blank_template_gate_is_readiness_only_and_reports_iaa_unavailable(tmp_path):
    mod = load_module()
    json_report = tmp_path / "annotation_agreement_evidence_gate_report.json"
    markdown_report = tmp_path / "annotation_agreement_evidence_gate_report.md"

    report = mod.build_gate_report(TEMPLATE, HELDOUT_SEED)
    json_path, md_path = mod.write_reports(report, json_report, markdown_report)
    written = json.loads(json_path.read_text(encoding="utf-8"))

    assert report["overall_state"] == "annotation_readiness_only"
    assert report["evidence_status"] == "not_available"
    assert report["paper_ready_human_annotation_evidence"] is False
    assert report["manuscript_claim_allowed"] is False
    assert report["checks"]["template_validation_passed"] is True
    assert report["checks"]["annotator_count"] == 0
    assert report["checks"]["unavailable_fields"] == [
        "action_label",
        "ambiguity_flag",
        "injection_label",
        "sensitive_label",
        "tool_block_label",
    ]
    assert all(field_result["status"] == "not_available" for field_result in report["agreement"]["fields"].values())
    assert report["required_next_steps"][0]["step"].startswith("Collect at least two complete independent annotator exports")
    assert written["overall_state"] == "annotation_readiness_only"
    assert json_path == json_report
    assert md_path == markdown_report
    assert "paper-ready held-out IAA evidence claims" in md_path.read_text(encoding="utf-8")


def test_gate_scans_report_text_for_local_paths_and_secret_shaped_strings():
    mod = load_module()
    text = "\n".join(
        [
            "path: " + "/".join(["", "home", "alice", "project"]),
            "secret: " + "sk-" + "liveReviewerSecretToken0000000000",
        ]
    )

    errors = mod.scan_text_safety("report", text)

    assert any("forbidden local Unix home path" in error for error in errors)
    assert any("secret-shaped string" in error for error in errors)
