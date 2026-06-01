from __future__ import annotations

import importlib.util
import json
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
SCRIPT = ROOT / "scripts" / "run_robustness_calibration_diagnostics.py"
CONFIG = ROOT / "configs" / "evaluation" / "robustness_calibration_diagnostics.json"


def load_module():
    spec = importlib.util.spec_from_file_location("guardflow_robustness_calibration_diagnostics", SCRIPT)
    module = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    spec.loader.exec_module(module)
    return module


def test_robustness_diagnostic_requires_exact_dataset_hash(tmp_path):
    mod = load_module()
    payload = mod.build_payload(CONFIG)
    assert payload["validation"]["ok"] is True
    assert payload["dataset"]["fixed_hash_gate_satisfied"] is True

    altered = json.loads(CONFIG.read_text(encoding="utf-8"))
    altered["inputs"]["fixed_dataset_sha256"] = "deadbeef"
    tmp_config = tmp_path / "robustness_calibration_diagnostics_bad_hash.json"
    tmp_config.write_text(json.dumps(altered, indent=2) + "\n", encoding="utf-8")
    bad_payload = mod.build_payload(tmp_config)

    assert bad_payload["validation"]["ok"] is False
    assert any("dataset SHA-256" in err for err in bad_payload["validation"]["errors"])


def test_robustness_diagnostic_is_deterministic_and_default_policy_only():
    mod = load_module()
    before = mod.parse_policy_constants(ROOT / "backend" / "app" / "services" / "policy.py")
    payload1 = mod.build_payload(CONFIG)
    payload2 = mod.build_payload(CONFIG)
    after = mod.parse_policy_constants(ROOT / "backend" / "app" / "services" / "policy.py")

    assert payload1 == payload2
    assert before == after
    assert payload1["default_policy_only"] is True
    assert payload1["runtime_defaults_unchanged"] is True
    assert payload1["threshold_diagnostics"]["operating_point_recommended"] is False
    assert payload1["policy_defaults_before"]["action_thresholds"] == {"confirm": 25, "mask": 55, "block": 80}


def test_robustness_diagnostic_is_offline_only_without_network_or_credentials():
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
    assert ".env" not in source


def test_robustness_diagnostic_grouping_and_risk_bin_shape():
    mod = load_module()
    payload = mod.build_payload(CONFIG)

    assert payload["dataset"]["sample_count"] == 350
    assert payload["global_metrics"]["sample_count"] == 350
    assert payload["grouped_metrics"]["source"]["status"] == "available"
    assert payload["grouped_metrics"]["expected_action"]["status"] == "available"
    assert payload["grouped_metrics"]["obfuscation"]["status"] == "available"
    assert payload["grouped_metrics"]["adversarial_family"]["status"] == "unavailable"
    assert payload["unavailable_grouping_dimensions"] == ["adversarial_family"]
    assert sum(item["sample_count"] for item in payload["risk_score_diagnostic"]["bins"]) == 350
    assert payload["risk_score_diagnostic"]["calibration_curve_generated"] is False
    assert payload["risk_score_diagnostic"]["calibrated_probability_claimed"] is False


def test_robustness_diagnostic_conservative_claim_boundaries_and_report(tmp_path):
    mod = load_module()
    payload = mod.build_payload(CONFIG)
    json_report = tmp_path / "report.json"
    markdown_report = tmp_path / "report.md"
    mod.write_reports(payload, json_report, markdown_report)
    md = markdown_report.read_text(encoding="utf-8")

    assert payload["synthetic_prototype_only"] is True
    assert payload["calibration_curve_generated"] is False
    assert payload["calibrated_probability_claimed"] is False
    assert payload["production_operating_point_recommended"] is False
    assert "Synthetic prototype evidence only" in payload["claim_boundary"]
    assert "## Non-Claims" in md
    assert "not a calibrated probability curve" in md
    assert json.loads(json_report.read_text(encoding="utf-8"))["schema"] == (
        "guardflow.robustness_calibration_diagnostics_report.v1"
    )
