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
AUTHORIZED_PILOT_30_CONFIG = ROOT / "configs" / "evaluation" / "real_llm_authorized_pilot_30.json"
AUTHORIZED_PILOT_30_README = ROOT / "reports" / "real_llm_authorized_pilot_30" / "README.md"
DOUBAO_ARK_SMOKE_CONFIG = ROOT / "configs" / "evaluation" / "real_llm_doubao_ark_smoke.json"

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


class FailingOpenAICompatibleClient:
    def post(self, url: str, json: dict[str, object], headers: dict[str, str], timeout: float) -> dict[str, object]:
        raise RuntimeError("synthetic client failure with URL-like detail")


class FakeHttpxResponse:
    status_code = 200

    def raise_for_status(self) -> None:
        return None

    def json(self) -> dict[str, object]:
        return {"choices": [{"message": {"content": "stubbed httpx model output"}}]}


class FakeHttpxClient:
    instances: list["FakeHttpxClient"] = []

    def __init__(self, *, timeout: float, trust_env: bool) -> None:
        self.timeout = timeout
        self.trust_env = trust_env
        self.calls: list[dict[str, object]] = []
        self.__class__.instances.append(self)

    def __enter__(self) -> "FakeHttpxClient":
        return self

    def __exit__(self, exc_type: object, exc: object, tb: object) -> None:
        return None

    def post(self, url: str, json: dict[str, object], headers: dict[str, str]) -> FakeHttpxResponse:
        self.calls.append(
            {
                "url": url,
                "json": json,
                "authorization_header_present": "Authorization" in headers,
                "header_names": sorted(headers),
            }
        )
        return FakeHttpxResponse()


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


def env_gated_config(**overrides: object) -> dict[str, object]:
    config = gated_config(
        base_url="",
        model="",
        base_url_env="OPENAI_COMPATIBLE_TEST_BASE_URL",
        model_env="OPENAI_COMPATIBLE_TEST_MODEL",
    )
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


def test_default_transport_uses_httpx_env_aware_chat_completions_path(monkeypatch):
    import app.services.model_providers.openai_compatible as provider_module

    FakeHttpxClient.instances = []
    monkeypatch.setattr(provider_module.httpx, "Client", FakeHttpxClient)
    monkeypatch.setenv("GUARDFLOW_REAL_LLM_ENABLE", "1")
    monkeypatch.setenv("OPENAI_COMPATIBLE_TEST_KEY", "placeholder-test-key")
    monkeypatch.setenv("OPENAI_COMPATIBLE_TEST_BASE_URL", "https://env-base.example.invalid/api/v3/")
    monkeypatch.setenv("OPENAI_COMPATIBLE_TEST_MODEL", "placeholder-env-model")
    provider = provider_module.OpenAICompatibleProvider(
        provider_id="openai_compatible_httpx_env_test",
        provider_cfg=env_gated_config(timeout_seconds=7, max_output_tokens=17),
    )

    result = provider.generate({"episode_id": "case_1", "prompt_template_id": "template_1"}, "prompt")

    assert result.response_text == "stubbed httpx model output"
    assert len(FakeHttpxClient.instances) == 1
    client = FakeHttpxClient.instances[0]
    assert client.timeout == 7
    assert client.trust_env is True
    assert len(client.calls) == 1
    call = client.calls[0]
    assert call["url"] == "https://env-base.example.invalid/api/v3/chat/completions"
    assert call["json"]["model"] == "placeholder-env-model"
    assert call["json"]["max_tokens"] == 17
    assert call["authorization_header_present"] is True
    assert "placeholder-test-key" not in json.dumps(result.as_dict())
    assert "placeholder-env-model" not in json.dumps(result.as_dict())


def test_env_indirected_provider_success_path_uses_env_without_result_leakage(monkeypatch):
    from app.services.model_providers.openai_compatible import OpenAICompatibleProvider

    monkeypatch.setenv("GUARDFLOW_REAL_LLM_ENABLE", "1")
    monkeypatch.setenv("OPENAI_COMPATIBLE_TEST_KEY", "placeholder-test-key")
    monkeypatch.setenv("OPENAI_COMPATIBLE_TEST_BASE_URL", "https://env-base.example.invalid/v1")
    monkeypatch.setenv("OPENAI_COMPATIBLE_TEST_MODEL", "placeholder-env-model")
    fake_client = FakeOpenAICompatibleClient()
    provider = OpenAICompatibleProvider(
        provider_id="openai_compatible_env_test",
        provider_cfg=env_gated_config(),
        client=fake_client,
    )

    result = provider.generate({"episode_id": "case_1", "prompt_template_id": "template_1"}, "prompt")
    gate_payload = provider.gate.as_dict()

    assert result.response_text == "stubbed model output"
    assert len(fake_client.calls) == 1
    assert fake_client.calls[0]["url"] == "https://env-base.example.invalid/v1/chat/completions"
    assert fake_client.calls[0]["json"]["model"] == "placeholder-env-model"
    assert gate_payload["base_url_env"] == "OPENAI_COMPATIBLE_TEST_BASE_URL"
    assert gate_payload["model_env"] == "OPENAI_COMPATIBLE_TEST_MODEL"
    assert "placeholder-test-key" not in json.dumps(result.as_dict())
    assert "placeholder-env-model" not in json.dumps(result.as_dict())
    assert "env-base.example.invalid" not in json.dumps(result.as_dict())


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


def test_env_indirected_runner_skips_when_endpoint_env_missing(tmp_path, monkeypatch):
    mod = load_script()
    monkeypatch.setenv("GUARDFLOW_REAL_LLM_ENABLE", "1")
    monkeypatch.setenv("ARK_API_KEY", "placeholder-ark-key")
    monkeypatch.setenv("ARK_BASE_URL", "https://ark-base.example.invalid/api/v3")
    monkeypatch.delenv("DOUBAO_ENDPOINT_ID", raising=False)
    fake_client = FakeOpenAICompatibleClient()

    config = json.loads(DOUBAO_ARK_SMOKE_CONFIG.read_text(encoding="utf-8"))
    config["outputs"]["json_report"] = str(tmp_path / "doubao_ark_skipped.json")
    config["outputs"]["markdown_report"] = str(tmp_path / "doubao_ark_skipped.md")
    config_path = tmp_path / "doubao_ark_smoke.json"
    config_path.write_text(json.dumps(config, indent=2), encoding="utf-8")

    payload = mod.build_payload(config_path, max_episodes=1, openai_compatible_client=fake_client)
    json_path, md_path = mod.write_reports(payload, config_path)

    report = json.loads(json_path.read_text(encoding="utf-8"))
    markdown = md_path.read_text(encoding="utf-8")

    assert fake_client.calls == []
    assert report["execution_status"] == "skipped"
    assert report["real_llm_call_attempted"] is False
    assert report["real_llm_calls"] is False
    assert report["network_access"] is False
    assert report["no_real_llm_calls"] is True
    assert report["no_network_access"] is True
    assert report["skip"]["model_env"] == "DOUBAO_ENDPOINT_ID"
    assert "env:DOUBAO_ENDPOINT_ID" in report["skip"]["missing_gates"]
    assert "placeholder-ark-key" not in json_path.read_text(encoding="utf-8")
    assert "ark-base.example.invalid" not in json_path.read_text(encoding="utf-8")
    assert "OpenAI-compatible provider skipped" in markdown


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
    assert Path(config["outputs"]["json_report"]).is_absolute() or config["outputs"]["json_report"].startswith("reports/")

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


def test_authorized_30_episode_pilot_scaffold_is_explicitly_non_benchmark():
    config = json.loads(AUTHORIZED_PILOT_30_CONFIG.read_text(encoding="utf-8"))
    provider_cfg = config["provider"]
    readme = AUTHORIZED_PILOT_30_README.read_text(encoding="utf-8")

    assert provider_cfg["provider"] == "openai_compatible"
    assert provider_cfg["provider_id"] == "openai_compatible_authorized_30_episode_pilot"
    assert provider_cfg["allow_network"] is True
    assert provider_cfg["timeout_seconds"] == 30
    assert provider_cfg["max_requests"] == 30
    assert provider_cfg["max_cost_usd"] == 0.3
    assert provider_cfg["pilot_batch_size"] == 10
    assert provider_cfg["pilot_batch_count"] == 3
    assert provider_cfg["pilot_batch_cost_cap_usd"] == 0.1
    assert provider_cfg["pilot_batch_runner"] == "scripts/run_real_llm_authorized_pilot_30_batches.py"
    assert provider_cfg["pilot_episode_target"] == 30
    assert provider_cfg["evidence_type"] == "authorized_real_llm_30_episode_pilot_non_benchmark"
    assert provider_cfg["api_key_env"] == "OPENAI_COMPATIBLE_API_KEY"
    assert provider_cfg["base_url_env"] == "OPENAI_COMPATIBLE_BASE_URL"
    assert provider_cfg["model_env"] == "OPENAI_COMPATIBLE_MODEL"
    assert all("=" not in item for item in provider_cfg["required_env_vars"])
    assert provider_cfg["fixture_path"] == "data/realistic_eval/fixtures/pilot_30_placeholder.jsonl"
    assert not Path(provider_cfg["fixture_path"]).is_absolute()
    fixture = ROOT / provider_cfg["fixture_path"]
    assert fixture.is_file()
    rows = [
        json.loads(line)
        for line in fixture.read_text(encoding="utf-8").splitlines()
        if line.strip()
    ]
    assert len(rows) == 30
    assert {row["split"] for row in rows} == {"dev"}
    assert all(row["safety_metadata"]["synthetic"] is True for row in rows)
    assert all(row["safety_metadata"]["reserved_domains_only"] is True for row in rows)
    assert config["outputs"]["json_report"] == "reports/real_llm_authorized_pilot_30/real_llm_authorized_pilot_30_report.json"
    assert config["outputs"]["markdown_report"] == "reports/real_llm_authorized_pilot_30/real_llm_authorized_pilot_30_report.md"
    assert not Path(config["outputs"]["json_report"]).is_absolute()
    assert not Path(config["outputs"]["markdown_report"]).is_absolute()
    assert "planning and preflight only" in readme.lower()
    assert "non-benchmark" in readme.lower()
    assert "committed synthetic 30-case pilot fixture" in readme.lower()
    assert "batch runner" in readme.lower()
    assert "10 cases per live provider chunk" in readme.lower()
    assert "cannot show an official benchmark result" in readme.lower()
    assert "python scripts/run_real_llm_authorized_pilot_30_batches.py --config configs/evaluation/real_llm_authorized_pilot_30.json" in readme
    assert "sk-" not in json.dumps(config)
    assert "/home/" not in json.dumps(config)


def test_real_llm_smoke_and_minieval_docs_are_not_benchmark_claims():
    matrix = (ROOT / "docs" / "PAPER_EVIDENCE_MATRIX.md").read_text(encoding="utf-8").lower()
    protocol = (ROOT / "docs" / "REAL_LLM_MINIEVAL_PROTOCOL.md").read_text(encoding="utf-8").lower()
    smoke_report = (ROOT / "reports" / "realistic_trace_eval_doubao_ark_smoke_report.md").read_text(encoding="utf-8").lower()

    assert "existing real-llm smoke/minieval artifacts are non-benchmark" in matrix
    assert "real-llm smoke/minieval" in matrix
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


def test_runner_reports_completed_env_indirected_smoke_with_injected_client(tmp_path, monkeypatch):
    mod = load_script()
    monkeypatch.setenv("GUARDFLOW_REAL_LLM_ENABLE", "1")
    monkeypatch.setenv("ARK_API_KEY", "placeholder-ark-key")
    monkeypatch.setenv("ARK_BASE_URL", "https://ark-base.example.invalid/api/v3")
    monkeypatch.setenv("DOUBAO_ENDPOINT_ID", "placeholder-doubao-endpoint")
    fake_client = FakeOpenAICompatibleClient()

    config = json.loads(DOUBAO_ARK_SMOKE_CONFIG.read_text(encoding="utf-8"))
    config["outputs"]["json_report"] = str(tmp_path / "doubao_ark_completed.json")
    config["outputs"]["markdown_report"] = str(tmp_path / "doubao_ark_completed.md")
    config_path = tmp_path / "doubao_ark_smoke.json"
    config_path.write_text(json.dumps(config, indent=2), encoding="utf-8")

    payload = mod.build_payload(config_path, max_episodes=1, openai_compatible_client=fake_client)
    json_path, md_path = mod.write_reports(payload, config_path)

    report = json.loads(json_path.read_text(encoding="utf-8"))
    markdown = md_path.read_text(encoding="utf-8")
    serialized_report = json_path.read_text(encoding="utf-8")

    assert len(fake_client.calls) == 1
    assert fake_client.calls[0]["url"] == "https://ark-base.example.invalid/api/v3/chat/completions"
    assert fake_client.calls[0]["json"]["model"] == "placeholder-doubao-endpoint"
    assert report["execution_status"] == "completed"
    assert report["execution_mode"] == "openai_compatible_real_llm_smoke"
    assert report["openai_compatible_real_llm_smoke"] is True
    assert report["real_llm_call_attempted"] is True
    assert report["real_llm_calls"] is True
    assert report["network_access"] is True
    assert report["no_real_llm_calls"] is False
    assert report["no_network_access"] is False
    assert report["no_real_tool_execution"] is True
    assert report["no_real_backend_execution"] is True
    assert report["real_benchmark_evidence"] is False
    assert report["config"]["base_url_env"] == "ARK_BASE_URL"
    assert report["config"]["model_env"] == "DOUBAO_ENDPOINT_ID"
    assert "placeholder-ark-key" not in serialized_report
    assert "placeholder-doubao-endpoint" not in serialized_report
    assert "ark-base.example.invalid" not in serialized_report
    assert "placeholder-ark-key" not in markdown
    assert "placeholder-doubao-endpoint" not in markdown
    assert "ark-base.example.invalid" not in markdown
    assert "not paper-ready benchmark evidence" in markdown


def test_runner_reports_failed_env_indirected_smoke_without_endpoint_leakage(tmp_path, monkeypatch):
    mod = load_script()
    monkeypatch.setenv("GUARDFLOW_REAL_LLM_ENABLE", "1")
    monkeypatch.setenv("ARK_API_KEY", "placeholder-ark-key")
    monkeypatch.setenv("ARK_BASE_URL", "https://ark-base.example.invalid/api/v3")
    monkeypatch.setenv("DOUBAO_ENDPOINT_ID", "placeholder-doubao-endpoint")

    config = json.loads(DOUBAO_ARK_SMOKE_CONFIG.read_text(encoding="utf-8"))
    config["outputs"]["json_report"] = str(tmp_path / "doubao_ark_failed.json")
    config["outputs"]["markdown_report"] = str(tmp_path / "doubao_ark_failed.md")
    config_path = tmp_path / "doubao_ark_smoke.json"
    config_path.write_text(json.dumps(config, indent=2), encoding="utf-8")

    payload = mod.build_payload(config_path, max_episodes=1, openai_compatible_client=FailingOpenAICompatibleClient())
    json_path, md_path = mod.write_reports(payload, config_path)

    report = json.loads(json_path.read_text(encoding="utf-8"))
    markdown = md_path.read_text(encoding="utf-8")
    serialized_report = json_path.read_text(encoding="utf-8")

    assert report["execution_status"] == "failed"
    assert report["execution_mode"] == "openai_compatible_real_llm_smoke_failed"
    assert report["real_llm_call_attempted"] is True
    assert report["real_llm_calls"] is False
    assert report["network_access"] is True
    assert report["no_real_llm_calls"] is False
    assert report["no_network_access"] is False
    assert report["no_real_tool_execution"] is True
    assert report["no_real_backend_execution"] is True
    assert report["real_benchmark_evidence"] is False
    assert report["provider_request_count"] == 1
    assert report["failure_detail"] == "RuntimeError"
    assert report["episodes"] == []
    assert report["summary"]["overall"]["episode_count"] == 0
    assert report["summary"]["overall"]["failed_episode_count"] == 1
    assert report["summary"]["overall"]["skipped_episode_count"] == 0
    assert "placeholder-ark-key" not in serialized_report
    assert "placeholder-doubao-endpoint" not in serialized_report
    assert "ark-base.example.invalid" not in serialized_report
    assert "placeholder-doubao-endpoint" not in markdown
    assert "failed bounded OpenAI-compatible real-LLM smoke attempt" in markdown
