from __future__ import annotations

import importlib.util
import json
import subprocess
import sys
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
SCRIPT = ROOT / "scripts" / "run_real_llm_benchmark_readiness.py"
PROTOCOL = ROOT / "configs" / "evaluation" / "real_llm_benchmark_protocol.json"


def load_module():
    spec = importlib.util.spec_from_file_location("guardflow_real_llm_benchmark_readiness", SCRIPT)
    module = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


def test_bounded_real_llm_evidence_is_not_paper_ready_benchmark():
    mod = load_module()
    protocol = json.loads(PROTOCOL.read_text(encoding="utf-8"))

    report = mod.build_report(protocol, mod.DEFAULT_EVIDENCE_REPORTS, protocol_path=PROTOCOL)

    assert report["current_state"] == mod.REQUIRES_AUTH
    assert report["current_evidence_state"] == mod.BOUNDED_NON_BENCHMARK
    assert report["benchmark_ready"] is False
    assert report["paper_ready_benchmark_claim_allowed"] is False
    assert report["summary"]["max_completed_episode_count"] == 30
    assert report["summary"]["benchmark_minimum_completed_episode_count"] >= 100
    assert report["summary"]["real_benchmark_evidence_count"] == 0
    assert any(item["episode_count"] == 3 for item in report["evidence_items"])
    assert any(item["episode_count"] == 30 for item in report["evidence_items"])
    assert all(item["paper_ready_benchmark_claim_allowed"] is False for item in report["evidence_items"])
    assert any("below benchmark minimum" in issue for item in report["evidence_items"] for issue in item["issues"])


def test_readiness_script_does_not_require_read_or_print_credentials(tmp_path, monkeypatch):
    secret_value = "sk-" + "liveReviewerSecretToken000000000000"
    monkeypatch.setenv("ARK_API_KEY", secret_value)
    monkeypatch.setenv("OPENAI_COMPATIBLE_API_KEY", secret_value)
    output_dir = tmp_path / "readiness"

    completed = subprocess.run(
        [sys.executable, str(SCRIPT), "--output-dir", str(output_dir)],
        cwd=ROOT,
        check=True,
        capture_output=True,
        text=True,
    )

    json_path = output_dir / "real_llm_benchmark_readiness_report.json"
    md_path = output_dir / "real_llm_benchmark_readiness_report.md"
    combined = completed.stdout + completed.stderr + json_path.read_text(encoding="utf-8") + md_path.read_text(encoding="utf-8")

    assert json_path.exists()
    assert md_path.exists()
    assert secret_value not in combined
    assert "current_state=requires_user_authorization_for_benchmark" in completed.stdout
    assert "os.environ" not in SCRIPT.read_text(encoding="utf-8")


def test_future_benchmark_requires_authorization_dataset_and_minimum_sample():
    mod = load_module()
    protocol = json.loads(PROTOCOL.read_text(encoding="utf-8"))

    assert mod.validate_protocol_schema(protocol) == []
    report = mod.build_report(protocol, mod.DEFAULT_EVIDENCE_REPORTS, protocol_path=PROTOCOL)
    blockers = "\n".join(report["benchmark_blockers"])

    assert protocol["authorization_and_cost_gate"]["explicit_user_authorization_required"] is True
    assert protocol["authorization_and_cost_gate"]["default_network_allowed"] is False
    assert protocol["authorization_and_cost_gate"]["paid_calls_allowed_by_default"] is False
    assert protocol["fixed_dataset_source"]["status"] == "not_selected"
    assert protocol["fixed_dataset_source"]["required_before_run"] is True
    assert mod.minimum_completed_episodes(protocol) >= 100
    assert "explicit user authorization" in blockers
    assert "fixed benchmark dataset source" in blockers
    assert "raw trace retention" in blockers
    assert "benchmark minimum" in blockers
