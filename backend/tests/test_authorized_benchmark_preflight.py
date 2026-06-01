from __future__ import annotations

import importlib.util
import json
import subprocess
import sys
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
SCRIPT = ROOT / "scripts" / "check_authorized_benchmark_preflight.py"
PROTOCOL = ROOT / "configs" / "evaluation" / "real_llm_benchmark_protocol.json"
MINIEVAL_CONFIG = ROOT / "configs" / "evaluation" / "real_llm_minieval.example.json"
PUBLIC_CANDIDATES = ROOT / "configs" / "evaluation" / "public_benchmark_candidates.json"
REAL_LLM_READINESS = ROOT / "reports" / "real_llm_benchmark_readiness" / "real_llm_benchmark_readiness_report.json"
PUBLIC_READINESS = ROOT / "reports" / "public_benchmark_readiness" / "public_benchmark_readiness_report.json"


def load_module():
    spec = importlib.util.spec_from_file_location("guardflow_authorized_benchmark_preflight", SCRIPT)
    module = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


def test_default_preflight_reports_no_env_value_leakage_and_public_blocker(tmp_path, monkeypatch):
    secret_value = "sk-" + "preflight" + "Secret" + "Token000000000000"
    monkeypatch.setenv("ARK_API_KEY", secret_value)
    monkeypatch.setenv("OPENAI_COMPATIBLE_API_KEY", secret_value)
    monkeypatch.setenv("GUARDFLOW_REAL_LLM_ENABLE", "1")
    output_dir = tmp_path / "authorized_preflight"

    completed = subprocess.run(
        [
            sys.executable,
            str(SCRIPT),
            "--output-dir",
            str(output_dir),
        ],
        cwd=ROOT,
        check=True,
        capture_output=True,
        text=True,
    )

    json_path = output_dir / "authorized_benchmark_preflight_report.json"
    md_path = output_dir / "authorized_benchmark_preflight_report.md"
    report = json.loads(json_path.read_text(encoding="utf-8"))
    combined = "\n".join(
        [
            completed.stdout,
            completed.stderr,
            json.dumps(report, sort_keys=True),
            md_path.read_text(encoding="utf-8"),
        ]
    )

    assert json_path.exists()
    assert md_path.exists()
    assert secret_value not in combined
    assert report["user_authorized_in_principle"] is True
    assert report["real_llm"]["credential_env_present"] is True
    assert report["real_llm"]["ready_for_live_real_llm_minieval"] is False
    assert report["real_llm"]["report_paths_safe"] is False
    assert report["public_benchmark"]["ready_for_public_benchmark_run"] is False
    assert report["public_benchmark"]["next_required_decision"] == "dataset/baseline selection"
    assert any("Select a dataset and baseline family" in item for item in report["next_actions"])
    assert "authorized benchmark preflight report written" in completed.stdout


def test_preflight_becomes_ready_when_env_names_and_paths_are_safe(tmp_path):
    mod = load_module()
    protocol = json.loads(PROTOCOL.read_text(encoding="utf-8"))
    minieval_config = json.loads(MINIEVAL_CONFIG.read_text(encoding="utf-8"))
    public_candidates = json.loads(PUBLIC_CANDIDATES.read_text(encoding="utf-8"))
    real_llm_readiness = json.loads(REAL_LLM_READINESS.read_text(encoding="utf-8"))
    public_readiness = json.loads(PUBLIC_READINESS.read_text(encoding="utf-8"))

    safe_config = json.loads(json.dumps(minieval_config))
    safe_config["outputs"] = {
        "json_report": "reports/authorized_benchmark_preflight/test_real_llm_report.json",
        "markdown_report": "reports/authorized_benchmark_preflight/test_real_llm_report.md",
    }
    safe_config_path = tmp_path / "real_llm_minieval.safe.json"
    safe_config_path.write_text(json.dumps(safe_config, indent=2) + "\n", encoding="utf-8")

    report = mod.build_report(
        protocol_path=PROTOCOL,
        minieval_config_path=safe_config_path,
        public_candidates_path=PUBLIC_CANDIDATES,
        real_llm_readiness_path=REAL_LLM_READINESS,
        public_readiness_path=PUBLIC_READINESS,
        environ={
            "ARK_API_KEY": "secret-value",
            "GUARDFLOW_REAL_LLM_ENABLE": "1",
            "GUARDFLOW_REAL_LLM_BENCHMARK_AUTHORIZED": "1",
            "GUARDFLOW_REAL_LLM_BENCHMARK_COST_ACK": "1",
        },
    )

    assert report["user_authorized_in_principle"] is True
    assert report["real_llm"]["credential_env_present"] is True
    assert report["real_llm"]["base_url_present"] is True
    assert report["real_llm"]["model_present"] is True
    assert report["real_llm"]["trace_retention_configured"] is True
    assert report["real_llm"]["report_paths_safe"] is True
    assert report["real_llm"]["ready_for_live_real_llm_minieval"] is True
    assert report["public_benchmark"]["ready_for_public_benchmark_run"] is False
    assert report["public_benchmark"]["next_required_decision"] == "dataset/baseline selection"
    assert protocol["schema"] == "guardflow.real_llm_benchmark_protocol.v1"
    assert len(public_candidates["candidates"]) == 5
    assert real_llm_readiness["summary"]["max_completed_episode_count"] == 3
    assert public_readiness["summary"]["candidate_count"] == 5
