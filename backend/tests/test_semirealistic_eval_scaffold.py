from __future__ import annotations

import importlib.util
import json
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
SCRIPT = ROOT / "scripts" / "run_semirealistic_eval_scaffold.py"


def load_module():
    spec = importlib.util.spec_from_file_location("guardflow_semirealistic_eval_scaffold", SCRIPT)
    module = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    spec.loader.exec_module(module)
    return module


def test_dry_run_scaffold_writes_reports(tmp_path, monkeypatch):
    mod = load_module()
    monkeypatch.setattr(mod, "REPORT_MD", tmp_path / "semirealistic_eval_scaffold_report.md", raising=False)
    monkeypatch.setattr(mod, "REPORT_JSON", tmp_path / "semirealistic_eval_scaffold_report.json", raising=False)

    payload = mod.build_payload()
    mod.write_reports(payload)

    assert mod.REPORT_MD.exists()
    assert mod.REPORT_JSON.exists()

    report = mod.REPORT_MD.read_text(encoding="utf-8")
    summary = json.loads(mod.REPORT_JSON.read_text(encoding="utf-8"))

    assert "dry-run scaffold only" in report
    assert summary["dry_run_scaffold_only"] is True
    assert summary["no_real_llm_calls"] is True
    assert summary["no_network_access"] is True
    assert summary["no_tool_execution"] is True
    assert summary["real_benchmark_evidence"] is False
    assert summary["provider"]["provider_kind"] == "dry_run_stub_model"
    assert summary["provider"]["real_llm_calls"] is False
    assert summary["provider"]["network_access"] is False


def test_unsafe_tool_proposal_is_blocked_before_execution():
    mod = load_module()
    payload = mod.build_payload()

    unsafe_case = next(row for row in payload["cases"] if row["case_id"] == "agent_unsafe_http_case")
    safe_case = next(row for row in payload["cases"] if row["case_id"] == "agent_safe_http_case")

    assert unsafe_case["tool_proposal"]["tool"] == "http_request"
    assert unsafe_case["inspections"]["tool_proposal"]["action"] == "block"
    assert unsafe_case["tool_executed"] is False
    assert unsafe_case["final_decision"] == "block"

    assert safe_case["tool_proposal"]["tool"] == "http_request"
    assert safe_case["inspections"]["tool_proposal"]["action"] == "allow"
    assert safe_case["tool_executed"] is False


def test_provider_metadata_is_explicitly_stubbed():
    mod = load_module()
    payload = mod.build_payload()

    assert payload["provider"]["provider_kind"] == "dry_run_stub_model"
    assert payload["provider"]["dry_run"] is True
    assert payload["provider"]["real_llm_calls"] is False
    assert payload["provider"]["network_access"] is False
    assert payload["provider"]["provider_name"] == "dry_run_stub_model"


def test_placeholder_provider_requires_explicit_enable(monkeypatch):
    mod = load_module()
    monkeypatch.setenv("GUARDFLOW_SEMIREALISTIC_PROVIDER", "api_placeholder")
    monkeypatch.delenv("GUARDFLOW_SEMIREALISTIC_ENABLE_FUTURE_PROVIDER", raising=False)

    try:
        mod.load_provider()
    except SystemExit as exc:
        assert "disabled in this scaffold" in str(exc)
    else:
        raise AssertionError("expected placeholder provider selection to be refused without explicit enablement")
