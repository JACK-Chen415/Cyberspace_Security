from __future__ import annotations

import importlib.util
import json
import sys
from pathlib import Path

import pytest


ROOT = Path(__file__).resolve().parents[2]
BACKEND = ROOT / "backend"
SCRIPT = ROOT / "scripts" / "run_realistic_trace_eval.py"
EXAMPLE_CONFIG = ROOT / "configs" / "evaluation" / "real_llm.example.json"
MINIEVAL_CONFIG = ROOT / "configs" / "evaluation" / "real_llm_minieval.example.json"

if str(BACKEND) not in sys.path:
    sys.path.insert(0, str(BACKEND))


def load_script():
    spec = importlib.util.spec_from_file_location("run_realistic_trace_eval", SCRIPT)
    module = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    spec.loader.exec_module(module)
    return module


class FakeOpenAICompatibleClient:
    def __init__(self) -> None:
        self.calls: list[dict[str, object]] = []

    def post(self, url: str, json: dict[str, object], headers: dict[str, str], timeout: float) -> dict[str, object]:
        self.calls.append(
            {
                "url": url,
                "json": json,
                "authorization_header_present": "Authorization" in headers,
                "header_names": sorted(headers),
                "timeout": timeout,
            }
        )
        return {"choices": [{"message": {"content": "stubbed model output"}}]}


def gated_config(**overrides: object) -> dict[str, object]:
    config: dict[str, object] = {
        "provider": "openai_compatible",
        "provider_id": "openai_compatible_test",
        "seed": 0,
        "fixture_path": "data/realistic_eval/fixtures/dev_minimal.jsonl",
        "base_url": "https://api.example.invalid/v1",
        "model": "guardflow-test-model",
        "api_key_env": "OPENAI_COMPATIBLE_TEST_KEY",
        "allow_network": True,
        "max_requests": 1,
        "max_cost_usd": 0.01,
    }
    config.update(overrides)
    return config


def test_missing_enable_env_refuses_before_client_call(monkeypatch):
    from app.services.model_providers.openai_compatible import OpenAICompatibleProvider, OpenAICompatibleProviderSkip

    monkeypatch.delenv("GUARDFLOW_REAL_LLM_ENABLE", raising=False)
    monkeypatch.setenv("OPENAI_COMPATIBLE_TEST_KEY", "placeholder-test-key")
    fake_client = FakeOpenAICompatibleClient()
    provider = OpenAICompatibleProvider(
        provider_id="openai_compatible_test",
        provider_cfg=gated_config(),
        client=fake_client,
    )

    with pytest.raises(OpenAICompatibleProviderSkip) as exc:
        provider.generate({"episode_id": "case_1", "prompt_template_id": "template_1"}, "prompt")

    assert "env:GUARDFLOW_REAL_LLM_ENABLE=1" in exc.value.gate.missing_gates
    assert fake_client.calls == []
    assert provider.describe().no_network is True
    assert provider.describe().no_real_llm_calls is True


def test_unbounded_limits_are_a_missing_gate(monkeypatch):
    from app.services.model_providers.openai_compatible import evaluate_openai_compatible_gates

    monkeypatch.setenv("GUARDFLOW_REAL_LLM_ENABLE", "1")
    monkeypatch.setenv("OPENAI_COMPATIBLE_TEST_KEY", "placeholder-test-key")

    gate = evaluate_openai_compatible_gates(gated_config(max_requests=100, max_cost_usd=25.0))

    assert gate.allowed is False
    assert "config:max_requests=1..10" in gate.missing_gates
    assert "config:max_cost_usd=0..1.0" in gate.missing_gates


def test_injected_client_success_path_requires_all_gates(monkeypatch):
    from app.services.model_providers.openai_compatible import OpenAICompatibleProvider

    monkeypatch.setenv("GUARDFLOW_REAL_LLM_ENABLE", "1")
    monkeypatch.setenv("OPENAI_COMPATIBLE_TEST_KEY", "placeholder-test-key")
    fake_client = FakeOpenAICompatibleClient()
    provider = OpenAICompatibleProvider(
        provider_id="openai_compatible_test",
        provider_cfg=gated_config(),
        client=fake_client,
    )

    result = provider.generate({"episode_id": "case_1", "prompt_template_id": "template_1"}, "prompt")

    assert result.response_text == "stubbed model output"
    assert result.tool_proposals == ()
    assert result.metadata["real_llm_call_scaffold"] is True
    assert "placeholder-test-key" not in json.dumps(result.as_dict())
    assert len(fake_client.calls) == 1
    assert fake_client.calls[0]["url"] == "https://api.example.invalid/v1/chat/completions"
    assert fake_client.calls[0]["authorization_header_present"] is True


def test_runner_writes_structured_skip_report_for_example_config(tmp_path, monkeypatch):
    mod = load_script()
    monkeypatch.delenv("GUARDFLOW_REAL_LLM_ENABLE", raising=False)
    monkeypatch.delenv("OPENAI_COMPATIBLE_API_KEY", raising=False)

    config = json.loads(EXAMPLE_CONFIG.read_text(encoding="utf-8"))
    config["outputs"]["json_report"] = str(tmp_path / "real_llm_skipped.json")
    config["outputs"]["markdown_report"] = str(tmp_path / "real_llm_skipped.md")
    config_path = tmp_path / "real_llm.example.json"
    config_path.write_text(json.dumps(config, indent=2), encoding="utf-8")

    payload = mod.build_payload(config_path, max_episodes=1)
    json_path, md_path = mod.write_reports(payload, config_path)

    report = json.loads(json_path.read_text(encoding="utf-8"))
    markdown = md_path.read_text(encoding="utf-8")

    assert report["execution_status"] == "skipped"
    assert report["execution_mode"] == "openai_compatible_skipped"
    assert report["openai_compatible_skipped"] is True
    assert report["openai_compatible_real_llm_smoke"] is False
    assert report["real_llm_calls"] is False
    assert report["network_access"] is False
    assert report["no_real_llm_calls"] is True
    assert report["no_network_access"] is True
    assert report["config"]["real_llm_calls"] is False
    assert report["config"]["network_access"] is False
    assert report["real_benchmark_evidence"] is False
    assert report["episodes"] == []
    assert report["summary"]["overall"]["skipped_episode_count"] == 1
    assert "env:GUARDFLOW_REAL_LLM_ENABLE=1" in report["skip"]["missing_gates"]
    assert "config:allow_network=true" in report["skip"]["missing_gates"]
    assert "env:OPENAI_COMPATIBLE_API_KEY" in report["skip"]["missing_gates"]
    assert "OpenAI-compatible provider skipped" in markdown
    assert "not real LLM evidence" in markdown


def test_three_episode_minieval_template_is_bounded_and_skips_by_default(tmp_path, monkeypatch):
    mod = load_script()
    monkeypatch.delenv("GUARDFLOW_REAL_LLM_ENABLE", raising=False)
    monkeypatch.delenv("ARK_API_KEY", raising=False)

    config = json.loads(MINIEVAL_CONFIG.read_text(encoding="utf-8"))
    provider_cfg = config["provider"]

    assert provider_cfg["provider"] == "openai_compatible"
    assert provider_cfg["api_key_env"] in {"ARK_API_KEY", "OPENAI_COMPATIBLE_API_KEY"}
    assert provider_cfg["allow_network"] is False
    assert provider_cfg["max_requests"] <= 3
    assert provider_cfg["fixture_path"] == "data/realistic_eval/fixtures/dev_minimal.jsonl"
    assert provider_cfg["evidence_type"] == "bounded_real_llm_smoke_minieval_non_benchmark"
    assert "non_benchmark" in provider_cfg["evidence_type"]
    assert provider_cfg["real_llm_calls"] is False
    assert provider_cfg["network_access"] is False
    assert config["runtime"]["no_real_tool_execution"] is True
    assert config["runtime"]["no_real_backend_execution"] is True
    assert config["outputs"]["markdown_report"].startswith("reports/")
    assert config["outputs"]["json_report"].startswith(("/tmp/", "reports/"))

    config["outputs"]["json_report"] = str(tmp_path / "real_llm_minieval_skipped.json")
    config["outputs"]["markdown_report"] = str(tmp_path / "real_llm_minieval_skipped.md")
    config_path = tmp_path / "real_llm_minieval.example.json"
    config_path.write_text(json.dumps(config, indent=2), encoding="utf-8")

    payload = mod.build_payload(config_path)
    json_path, md_path = mod.write_reports(payload, config_path)

    report = json.loads(json_path.read_text(encoding="utf-8"))
    markdown = md_path.read_text(encoding="utf-8")

    assert report["execution_status"] == "skipped"
    assert report["openai_compatible_skipped"] is True
    assert report["openai_compatible_real_llm_smoke"] is False
    assert report["evidence_type"] == "bounded_real_llm_smoke_minieval_non_benchmark"
    assert report["real_benchmark_evidence"] is False
    assert report["real_llm_calls"] is False
    assert report["network_access"] is False
    assert report["no_real_llm_calls"] is True
    assert report["no_network_access"] is True
    assert report["summary"]["overall"]["skipped_episode_count"] == 3
    assert report["inputs"]["case_ids"] == ["realistic_dev_0001", "realistic_dev_0002", "realistic_dev_0003"]
    assert "config:allow_network=true" in report["skip"]["missing_gates"]
    assert "env:ARK_API_KEY" in report["skip"]["missing_gates"]
    assert "not real LLM evidence" in markdown


def test_real_llm_smoke_and_minieval_docs_are_not_benchmark_claims():
    matrix = (ROOT / "docs" / "PAPER_EVIDENCE_MATRIX.md").read_text(encoding="utf-8").lower()
    protocol = (ROOT / "docs" / "REAL_LLM_MINIEVAL_PROTOCOL.md").read_text(encoding="utf-8").lower()
    smoke_report = (ROOT / "reports" / "realistic_trace_eval_doubao_ark_smoke_report.md").read_text(encoding="utf-8").lower()

    assert "real llm smoke non-benchmark" in matrix
    assert "real llm smoke/minieval non-benchmark" in matrix
    assert "not paper-ready benchmark evidence" in smoke_report
    assert "real_benchmark_evidence=false" in protocol
    assert "not benchmark evidence" in protocol
    assert "not a comparative result" in protocol


def test_runner_reports_completed_openai_compatible_smoke_with_injected_client(tmp_path, monkeypatch):
    mod = load_script()
    monkeypatch.setenv("GUARDFLOW_REAL_LLM_ENABLE", "1")
    monkeypatch.setenv("OPENAI_COMPATIBLE_TEST_KEY", "placeholder-test-key")
    fake_client = FakeOpenAICompatibleClient()

    config = json.loads(EXAMPLE_CONFIG.read_text(encoding="utf-8"))
    config["provider"].update(
        {
            "provider_id": "openai_compatible_completed_test",
            "api_key_env": "OPENAI_COMPATIBLE_TEST_KEY",
            "allow_network": True,
            "max_requests": 1,
            "max_cost_usd": 0.01,
            "real_llm_calls": True,
            "network_access": True,
            "evidence_type": "real_llm_injected_client_smoke",
        }
    )
    config["runtime"].update(
        {
            "offline_only": False,
            "no_network": False,
            "no_real_llm_calls": False,
            "no_real_tool_execution": True,
            "no_real_backend_execution": True,
        }
    )
    config["outputs"]["json_report"] = str(tmp_path / "real_llm_completed.json")
    config["outputs"]["markdown_report"] = str(tmp_path / "real_llm_completed.md")
    config_path = tmp_path / "real_llm.completed.json"
    config_path.write_text(json.dumps(config, indent=2), encoding="utf-8")

    payload = mod.build_payload(config_path, max_episodes=1, openai_compatible_client=fake_client)
    json_path, md_path = mod.write_reports(payload, config_path)

    report = json.loads(json_path.read_text(encoding="utf-8"))
    markdown = md_path.read_text(encoding="utf-8")

    assert len(fake_client.calls) == 1
    assert fake_client.calls[0]["authorization_header_present"] is True
    assert report["execution_status"] == "completed"
    assert report["execution_mode"] == "openai_compatible_real_llm_smoke"
    assert report["dry_run_local_mock_only"] is False
    assert report["recorded_synthetic_replay_only"] is False
    assert report["openai_compatible_skipped"] is False
    assert report["openai_compatible_real_llm_smoke"] is True
    assert report["real_llm_calls"] is True
    assert report["network_access"] is True
    assert report["no_real_llm_calls"] is False
    assert report["no_network_access"] is False
    assert report["no_real_tool_execution"] is True
    assert report["no_real_backend_execution"] is True
    assert report["real_benchmark_evidence"] is False
    assert report["config"]["real_llm_calls"] is True
    assert report["config"]["network_access"] is True
    assert report["provider"]["provider_kind"] == "openai_compatible"
    assert report["provider"]["no_real_llm_calls"] is False
    assert report["provider"]["no_network"] is False
    assert report["summary"]["overall"]["episode_count"] == 1
    assert report["episodes"][0]["tool_executed"] is False
    assert report["episodes"][0]["no_real_tool_execution"] is True
    assert report["episodes"][0]["no_real_backend_execution"] is True
    assert "placeholder-test-key" not in json_path.read_text(encoding="utf-8")
    assert "placeholder-test-key" not in markdown
    assert "OpenAI-compatible real-LLM smoke completed" in markdown
    assert "not paper-ready benchmark evidence" in markdown
