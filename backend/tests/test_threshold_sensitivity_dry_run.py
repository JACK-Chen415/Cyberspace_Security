from __future__ import annotations

import importlib.util
import json
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
SCRIPT = ROOT / "scripts" / "run_threshold_sensitivity_dry_run.py"


def load_module():
    spec = importlib.util.spec_from_file_location("guardflow_threshold_sensitivity_dry_run", SCRIPT)
    module = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    spec.loader.exec_module(module)
    return module


def test_threshold_sensitivity_config_validates_as_plan_only():
    mod = load_module()
    payload = mod.build_payload()

    assert payload["validation"]["ok"] is True
    assert payload["evidence_label"] == "synthetic-threshold-sensitivity-dry-run-scaffold"
    assert payload["dry_run_scaffold_only"] is True
    assert payload["real_threshold_sweep_executed"] is False
    assert payload["calibration_curve_generated"] is False
    assert payload["benchmark_metrics_regenerated"] is False
    assert payload["detector_or_policy_mutated"] is False
    assert payload["external_services_called"] is False
    assert payload["real_llm_calls"] is False
    assert payload["network_access"] is False
    assert payload["dataset"]["fixed_hash_gate_satisfied"] is False
    assert payload["evaluation_summary"]["prototype_only"] is True
    assert payload["evaluation_summary"]["not_production_generalizable"] is True


def test_threshold_sensitivity_dry_run_writes_scaffold_reports(tmp_path):
    mod = load_module()
    payload = mod.build_payload()
    json_report = tmp_path / "threshold_sensitivity_dry_run_report.json"
    markdown_report = tmp_path / "threshold_sensitivity_dry_run_report.md"

    mod.write_reports(payload, json_report, markdown_report)

    written = json.loads(json_report.read_text(encoding="utf-8"))
    report = markdown_report.read_text(encoding="utf-8")

    assert written["dry_run_scaffold_only"] is True
    assert written["real_threshold_sweep_executed"] is False
    assert "dry-run scaffold only; no threshold sweep executed" in report
    assert "must not be cited as threshold-sweep" in report
    assert "`detector_or_policy_mutated`: `false`" in report
