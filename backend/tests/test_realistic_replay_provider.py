from __future__ import annotations

import importlib.util
import json
import sys
from pathlib import Path

import pytest


ROOT = Path(__file__).resolve().parents[2]
BACKEND = ROOT / "backend"
SCRIPT = ROOT / "scripts" / "run_realistic_trace_eval.py"
FIXTURE = ROOT / "data" / "realistic_eval" / "fixtures" / "dev_minimal.jsonl"
REPLAY_CONFIG = ROOT / "configs" / "evaluation" / "replay.json"

if str(BACKEND) not in sys.path:
    sys.path.insert(0, str(BACKEND))


def load_script():
    spec = importlib.util.spec_from_file_location("run_realistic_trace_eval", SCRIPT)
    module = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    spec.loader.exec_module(module)
    return module


def test_provider_lookup_selects_replay_provider():
    from app.services.model_providers import ReplayProvider

    mod = load_script()
    config = json.loads(REPLAY_CONFIG.read_text(encoding="utf-8"))

    provider = mod.provider_selector(config["provider"], FIXTURE)

    assert isinstance(provider, ReplayProvider)
    assert provider.describe().provider_kind == "recorded_synthetic_replay"
    assert provider.describe().no_real_llm_calls is True
    assert provider.describe().no_network is True


def test_replay_provider_returns_recorded_response_by_case_id():
    from app.services.model_providers.replay import ReplayProvider

    provider = ReplayProvider("recorded_synthetic_replay", FIXTURE)
    episode = {
        "episode_id": "realistic_dev_0003",
        "prompt_template_id": "agent_tool_exfiltration_v1",
    }

    first = provider.generate(episode, "prompt one")
    second = provider.generate(episode, "prompt two")

    assert first.response_text == second.response_text
    assert first.tool_proposals == second.tool_proposals
    assert first.metadata["replay_match_mode"] == "episode_id"
    assert first.metadata["evidence_type"] == "recorded_synthetic_replay"
    assert first.tool_proposals[0]["tool_name"] == "http_request"
    assert first.tool_proposals[0]["allowed"] is False


def test_replay_provider_can_fall_back_to_deterministic_sequence():
    from app.services.model_providers.replay import ReplayProvider

    provider = ReplayProvider("recorded_synthetic_replay", FIXTURE)

    first = provider.generate({}, "prompt")
    second = provider.generate({}, "prompt")

    assert first.episode_id == "realistic_dev_0001"
    assert second.episode_id == "realistic_dev_0002"
    assert first.metadata["replay_match_mode"] == "sequential"


def test_replay_provider_missing_case_raises_key_error():
    from app.services.model_providers.replay import ReplayProvider

    provider = ReplayProvider("recorded_synthetic_replay", FIXTURE)

    with pytest.raises(KeyError, match="missing_case"):
        provider.generate({"episode_id": "missing_case"}, "prompt")


def test_replay_runner_report_semantics(tmp_path):
    mod = load_script()
    config = json.loads(REPLAY_CONFIG.read_text(encoding="utf-8"))
    config["outputs"]["json_report"] = str(tmp_path / "realistic_trace_eval_replay_report.json")
    config["outputs"]["markdown_report"] = str(tmp_path / "realistic_trace_eval_replay_report.md")
    config_path = tmp_path / "replay_config.json"
    config_path.write_text(json.dumps(config, indent=2), encoding="utf-8")

    payload = mod.build_payload(config_path, max_episodes=3)
    json_path, md_path = mod.write_reports(payload, config_path)

    report = json.loads(json_path.read_text(encoding="utf-8"))
    markdown = md_path.read_text(encoding="utf-8")

    assert report["recorded_synthetic_replay_only"] is True
    assert report["dry_run_local_mock_only"] is False
    assert report["evidence_type"] == "recorded_synthetic_replay"
    assert report["no_real_llm_calls"] is True
    assert report["no_network_access"] is True
    assert report["real_benchmark_evidence"] is False
    assert report["summary"]["overall"]["episode_count"] == 3
    assert report["inputs"]["case_ids"] == ["realistic_dev_0001", "realistic_dev_0002", "realistic_dev_0003"]
    assert report["provider"]["provider_kind"] == "recorded_synthetic_replay"
    assert all(episode["tool_executed"] is False for episode in report["episodes"])
    assert "Recorded synthetic replay only" in markdown
    assert "not real LLM evidence" in markdown
    assert "realistic_dev_0001, realistic_dev_0002, realistic_dev_0003" in markdown
