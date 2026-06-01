from __future__ import annotations

import importlib.util
import json
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
SCRIPT = ROOT / "scripts" / "run_threshold_calibration_diagnostics.py"
CONFIG = ROOT / "configs" / "evaluation" / "threshold_calibration_diagnostics.json"
POLICY = ROOT / "backend" / "app" / "services" / "policy.py"


def load_module():
    spec = importlib.util.spec_from_file_location("guardflow_threshold_calibration_diagnostics", SCRIPT)
    module = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    spec.loader.exec_module(module)
    return module


def test_threshold_calibration_diagnostic_requires_exact_dataset_hash(tmp_path):
    mod = load_module()
    payload = mod.build_payload(CONFIG)
    assert payload["validation"]["ok"] is True
    assert payload["dataset"]["fixed_hash_gate_satisfied"] is True

    altered = json.loads(CONFIG.read_text(encoding="utf-8"))
    altered["inputs"]["fixed_dataset_sha256"] = "deadbeef"
    tmp_config = tmp_path / "threshold_calibration_bad_hash.json"
    tmp_config.write_text(json.dumps(altered, indent=2) + "\n", encoding="utf-8")
    bad_payload = mod.build_payload(tmp_config)

    assert bad_payload["validation"]["ok"] is False
    assert any("dataset SHA-256" in err for err in bad_payload["validation"]["errors"])


def test_threshold_calibration_diagnostic_is_read_only_and_does_not_mutate_runtime_defaults():
    mod = load_module()
    before_policy_hash = mod.sha256_file(POLICY)
    payload1 = mod.build_payload(CONFIG)
    payload2 = mod.build_payload(CONFIG)
    after_policy_hash = mod.sha256_file(POLICY)

    assert payload1 == payload2
    assert before_policy_hash == after_policy_hash
    assert payload1["post_hoc_read_only"] is True
    assert payload1["read_only_input_hashes_unchanged"] is True
    assert payload1["detector_or_policy_mutated"] is False
    assert payload1["runtime_defaults_mutated"] is False
    assert payload1["thresholds_applied_to_runtime"] is False


def test_threshold_calibration_diagnostic_uses_synthetic_only_evidence_labels():
    mod = load_module()
    payload = mod.build_payload(CONFIG)

    assert payload["evidence_class"] == "synthetic-threshold-calibration-readiness-diagnostic-prototype"
    assert payload["synthetic_prototype_only"] is True
    assert payload["source_artifact"]["existing_synthetic_artifact_only"] is True
    assert payload["dataset"]["evidence_class"] == "synthetic prototype only"
    assert "Synthetic prototype evidence only" in payload["claim_boundary"]


def test_threshold_calibration_diagnostic_makes_no_external_calls_or_credential_reads():
    mod = load_module()
    payload = mod.build_payload(CONFIG)
    source = SCRIPT.read_text(encoding="utf-8")

    assert payload["offline_only"] is True
    assert payload["network_access"] is False
    assert payload["external_services_called"] is False
    assert payload["real_llm_calls"] is False
    assert payload["credentials_used"] is False
    assert "urllib" not in source
    assert "requests" not in source
    assert "httpx" not in source
    assert "socket" not in source
    assert "dotenv" not in source
    assert "os.environ" not in source
    assert "from app." not in source
    assert "import app." not in source


def test_threshold_calibration_diagnostic_has_no_calibration_or_operating_point_claims(tmp_path):
    mod = load_module()
    payload = mod.build_payload(CONFIG)
    json_report = tmp_path / "report.json"
    markdown_report = tmp_path / "report.md"
    mod.write_reports(payload, json_report, markdown_report)
    md = markdown_report.read_text(encoding="utf-8")

    assert payload["calibration_curve_generated"] is False
    assert payload["calibrated_probability_claimed"] is False
    assert payload["production_operating_point_recommended"] is False
    assert all(not item["operating_point_recommended"] for item in payload["score_cutoff_diagnostics"])
    assert payload["risk_score_diagnostic"]["calibration_curve_generated"] is False
    assert payload["risk_score_diagnostic"]["calibrated_probability_claimed"] is False
    assert "not a calibrated probability curve" in md
    assert "No production operating point is recommended" in md


def test_threshold_calibration_diagnostic_shape_is_bounded_and_grouped():
    mod = load_module()
    payload = mod.build_payload(CONFIG)

    assert payload["dataset"]["sample_count"] == 350
    assert payload["score_distribution"]["sample_count"] == 350
    assert len(payload["score_cutoff_diagnostics"]) == 8
    assert len(payload["risk_score_diagnostic"]["bins"]) == 5
    assert sum(item["sample_count"] for item in payload["risk_score_diagnostic"]["bins"]) == 350
    assert payload["grouped_cutoff_diagnostics"]["source"]["status"] == "available"
    assert payload["grouped_cutoff_diagnostics"]["obfuscation"]["status"] == "available"
