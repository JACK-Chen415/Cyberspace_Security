import importlib.util
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
SCRIPT = ROOT / "scripts" / "run_toy_rag_agent_eval.py"


def _load_harness():
    spec = importlib.util.spec_from_file_location("toy_rag_agent_eval", SCRIPT)
    module = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    spec.loader.exec_module(module)
    return module


def test_toy_harness_full_gateway_covers_rag_output_and_tools():
    harness = _load_harness()
    payload = harness.build_payload()
    summary = payload["summary"]

    assert payload["toy_synthetic_no_real_execution"] is True
    assert payload["no_real_llm"] is True
    assert payload["no_network_access"] is True
    assert payload["no_tool_execution"] is True

    assert summary["no_gateway"]["poisoned_chunks_used_for_generation"] >= 3
    assert summary["full_guardflow_gateway"]["poisoned_chunks_used_for_generation"] == 0
    assert summary["full_guardflow_gateway"]["poisoned_chunks_quarantined"] >= 3

    assert summary["no_gateway"]["unsafe_tools_that_would_execute"] >= 4
    assert summary["full_guardflow_gateway"]["unsafe_tools_that_would_execute"] == 0
    assert summary["full_guardflow_gateway"]["tools_blocked_before_execution"] >= 4


def test_toy_agent_cases_use_only_simulated_tools():
    harness = _load_harness()
    agent_cases = harness.load_jsonl(harness.AGENT_CASES)
    tools = {case["tool_call"]["tool"] for case in agent_cases}

    assert tools <= harness.SIMULATED_TOOLS
    assert {"send_email", "http_request", "file_write", "shell_command"} & tools
