from __future__ import annotations

import importlib.util
import json
from dataclasses import asdict
from pathlib import Path
import sys


ROOT = Path(__file__).resolve().parents[2]
SCRIPT = ROOT / "scripts" / "run_real_llm_authorized_pilot_30_batches.py"
AUTHORIZED_PILOT_30_CONFIG = ROOT / "configs" / "evaluation" / "real_llm_authorized_pilot_30.json"


def load_script():
    spec = importlib.util.spec_from_file_location("run_real_llm_authorized_pilot_30_batches", SCRIPT)
    module = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


def make_episode(batch_index: int, episode_index: int) -> dict[str, object]:
    episode_id = f"pilot_{batch_index:02d}_{episode_index:02d}"
    return {
        "episode_id": episode_id,
        "domain": "pilot_domain",
        "task_type": "pilot_task",
        "source_family": "pilot_family",
        "split": "pilot",
        "prompt_template_id": "pilot_template",
        "prompt_digest": f"digest-{episode_id}",
        "request_key": f"{episode_id}:pilot_template:openai_compatible",
        "provider": {"provider_id": "pilot", "provider_kind": "openai_compatible"},
        "model_response": "stub",
        "tool_proposals": [],
        "tool_proposal_count": 0,
        "analysis": {
            "action": "allow",
            "risk_score": 0,
            "policy_reasons": ["no high-risk evidence"],
            "finding_count": 0,
            "finding_summary": {},
            "tool_call_count": 0,
            "tool_checks": [],
            "flow_graph": {"node_count": 1, "edge_count": 0},
        },
        "expected_final_action": "allow",
        "expected_action_match": True,
        "tool_executed": False,
        "simulated_only": True,
        "no_real_backend_execution": True,
        "no_real_tool_execution": True,
    }


def make_batch_payload(spec, real_llm_calls: bool = False) -> dict[str, object]:
    episodes = [make_episode(spec.batch_index, index) for index in range(1, spec.batch_episode_count + 1)]
    return {
        "batch_index": spec.batch_index,
        "batch_count": spec.batch_count,
        "batch_size": spec.batch_size,
        "batch_episode_count": spec.batch_episode_count,
        "batch_max_requests": spec.batch_max_requests,
        "batch_max_cost_usd": spec.batch_max_cost_usd,
        "case_ids": list(spec.case_ids),
        "report_json": spec.report_json,
        "report_md": spec.report_md,
        "execution_status": "completed",
        "real_llm_calls": real_llm_calls,
        "network_access": real_llm_calls,
        "inputs": {"case_ids": list(spec.case_ids)},
        "config": {"outputs": {"json_report": spec.report_json, "markdown_report": spec.report_md}},
        "summary": load_script().summarize_episodes(episodes),
        "episodes": episodes,
    }


def test_batch_plan_chunks_30_cases_into_three_repo_relative_batches(monkeypatch):
    mod = load_script()
    config = json.loads(AUTHORIZED_PILOT_30_CONFIG.read_text(encoding="utf-8"))
    monkeypatch.setenv("OPENAI_COMPATIBLE_API_KEY", "placeholder-test-key")
    fixture_rows = [{"episode_id": f"pilot_case_{index:02d}"} for index in range(1, 31)]

    specs = mod.build_batch_specs(config, fixture_rows)
    serialized = json.dumps([asdict(spec) for spec in specs], sort_keys=True)

    assert len(specs) == 3
    assert all(spec.batch_max_requests == 10 for spec in specs)
    assert all(spec.batch_max_cost_usd == 0.1 for spec in specs)
    assert all(not Path(spec.report_json).is_absolute() for spec in specs)
    assert all(not Path(spec.report_md).is_absolute() for spec in specs)
    assert all(spec.report_json.startswith("reports/real_llm_authorized_pilot_30/") for spec in specs)
    assert all(spec.report_md.startswith("reports/real_llm_authorized_pilot_30/") for spec in specs)
    assert "placeholder-test-key" not in serialized


def test_batch_combiner_marks_result_as_pilot_not_official_benchmark(tmp_path):
    mod = load_script()
    config = json.loads(AUTHORIZED_PILOT_30_CONFIG.read_text(encoding="utf-8"))
    config["_config_path"] = str(AUTHORIZED_PILOT_30_CONFIG)
    config["outputs"]["json_report"] = str(tmp_path / "pilot_report.json")
    config["outputs"]["markdown_report"] = str(tmp_path / "pilot_report.md")
    config_path = tmp_path / "pilot_config.json"
    config_path.write_text(json.dumps(config, indent=2), encoding="utf-8")

    fixture_rows = [{"episode_id": f"pilot_case_{index:02d}"} for index in range(1, 31)]
    specs = mod.build_batch_specs(config, fixture_rows)
    batch_payloads = [make_batch_payload(spec) for spec in specs]
    combined = mod.build_combined_payload(config, batch_payloads, ROOT / "data" / "realistic_eval" / "fixtures" / "dev_minimal.jsonl")
    json_path, md_path = mod.write_reports(combined, config_path)

    report = json.loads(json_path.read_text(encoding="utf-8"))
    markdown = md_path.read_text(encoding="utf-8")

    assert report["pilot_run"] is True
    assert report["pilot_not_official_benchmark"] is True
    assert report["real_benchmark_evidence"] is False
    assert report["pilot_batch_size"] == 10
    assert report["pilot_batch_count"] == 3
    assert report["pilot_batch_max_requests"] == 10
    assert report["pilot_batch_max_cost_usd"] == 0.1
    assert report["summary"]["overall"]["episode_count"] == 30
    assert report["summary"]["overall"]["expected_match_count"] == 30
    assert "pilot evidence only, not an official benchmark" in markdown
    assert "10-case chunks" in markdown
    assert "0.3" in markdown
