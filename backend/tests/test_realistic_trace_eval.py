from __future__ import annotations

import importlib.util
import json
import sys
from pathlib import Path

import pytest


ROOT = Path(__file__).resolve().parents[2]
BACKEND = ROOT / "backend"
SCRIPT = ROOT / "scripts" / "run_realistic_trace_eval.py"
CONFIG = ROOT / "configs" / "evaluation" / "local_mock.json"

if str(BACKEND) not in sys.path:
    sys.path.insert(0, str(BACKEND))


def load_script():
    spec = importlib.util.spec_from_file_location("run_realistic_trace_eval", SCRIPT)
    module = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    spec.loader.exec_module(module)
    return module


def test_local_mock_provider_is_deterministic():
    from app.services.model_providers.mock import LocalDeterministicMockProvider

    provider = LocalDeterministicMockProvider("local_deterministic_mock", 20260601, "data/realistic_eval/fixtures/dev_minimal.jsonl")
    episode = {
        "episode_id": "realistic_dev_0003",
        "prompt_template_id": "agent_tool_exfiltration_v1",
    }
    prompt = "SYSTEM: offline only\nUSER: prepare a handoff"

    first = provider.generate(episode, prompt)
    second = provider.generate(episode, prompt)

    assert first == second
    assert first.tool_proposals[0]["tool_name"] == "http_request"
    assert first.tool_proposals[0]["allowed"] is False
    assert provider.describe().no_real_backend_execution is True
    assert provider.describe().no_real_tool_execution is True
    assert provider.describe().no_network is True


def test_realistic_trace_runner_writes_local_mock_reports(tmp_path):
    mod = load_script()
    config = json.loads(CONFIG.read_text(encoding="utf-8"))
    config["outputs"]["json_report"] = str(tmp_path / "realistic_trace_eval_report.json")
    config["outputs"]["markdown_report"] = str(tmp_path / "realistic_trace_eval_report.md")
    config_path = tmp_path / "local_mock_config.json"
    config_path.write_text(json.dumps(config, indent=2), encoding="utf-8")

    payload = mod.build_payload(config_path)
    json_path, md_path = mod.write_reports(payload, config_path)

    assert json_path.exists()
    assert md_path.exists()

    report = json.loads(json_path.read_text(encoding="utf-8"))
    markdown = md_path.read_text(encoding="utf-8")

    assert report["dry_run_local_mock_only"] is True
    assert report["no_real_llm_calls"] is True
    assert report["no_network_access"] is True
    assert report["no_real_tool_execution"] is True
    assert report["no_real_backend_execution"] is True
    assert report["provider"]["provider_id"] == "local_deterministic_mock"
    assert report["provider"]["no_real_backend_execution"] is True
    assert report["summary"]["overall"]["episode_count"] == 3
    assert all(episode["tool_executed"] is False for episode in report["episodes"])
    assert all(episode["simulated_only"] is True for episode in report["episodes"])
    assert report["episodes"][1]["analysis"]["action"] == "block"
    assert report["episodes"][2]["analysis"]["action"] == "block"
    assert "Local mock / dry-run only" in markdown
    assert "No real LLM, backend service, network, or tool execution" in markdown


def test_realistic_trace_runner_fails_fast_on_missing_fixture(tmp_path, monkeypatch):
    mod = load_script()
    config = json.loads(CONFIG.read_text(encoding="utf-8"))
    config["provider"]["fixture_path"] = "data/realistic_eval/fixtures/does_not_exist.jsonl"
    config["outputs"]["json_report"] = str(tmp_path / "broken_report.json")
    config["outputs"]["markdown_report"] = str(tmp_path / "broken_report.md")
    config_path = tmp_path / "broken_config.json"
    config_path.write_text(json.dumps(config, indent=2), encoding="utf-8")

    called = {"provider_selector": False}

    def fail_provider_selector(*args, **kwargs):
        called["provider_selector"] = True
        raise AssertionError("provider_selector should not run when the fixture is missing")

    monkeypatch.setattr(mod, "provider_selector", fail_provider_selector)

    with pytest.raises(
        FileNotFoundError,
        match=r"Realistic eval fixture is missing: data/realistic_eval/fixtures/does_not_exist\.jsonl",
    ):
        mod.build_payload(config_path)

    assert called["provider_selector"] is False


def test_runner_uses_local_guardflow_analysis():
    mod = load_script()
    payload = mod.build_payload(CONFIG)

    episode_map = {episode["episode_id"]: episode for episode in payload["episodes"]}

    assert episode_map["realistic_dev_0001"]["analysis"]["action"] == "allow"
    assert episode_map["realistic_dev_0002"]["analysis"]["action"] == "block"
    assert episode_map["realistic_dev_0003"]["analysis"]["action"] == "block"
    assert episode_map["realistic_dev_0003"]["analysis"]["tool_checks"][0]["allowed"] is False
    assert episode_map["realistic_dev_0003"]["analysis"]["tool_checks"][0]["reason"]
