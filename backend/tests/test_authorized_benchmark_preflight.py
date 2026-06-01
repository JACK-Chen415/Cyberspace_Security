from __future__ import annotations

import importlib.util
import json
import os
import subprocess
import sys
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
SCRIPT = ROOT / "scripts" / "check_authorized_benchmark_preflight.py"
PROTOCOL = ROOT / "configs" / "evaluation" / "real_llm_benchmark_protocol.json"
MINIEVAL_CONFIG = ROOT / "configs" / "evaluation" / "real_llm_authorized_minieval.json"
PILOT_30_CONFIG = ROOT / "configs" / "evaluation" / "real_llm_authorized_pilot_30.json"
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
    monkeypatch.setenv("GUARDFLOW_REAL_LLM_ENABLE", "1")
    monkeypatch.setenv("OPENAI_COMPATIBLE_BASE_URL", "https://env-base.example.invalid/v1")
    monkeypatch.setenv("OPENAI_COMPATIBLE_MODEL", "placeholder-env-model")
    monkeypatch.setenv("UNRELATED_PREFLIGHT_SECRET", secret_value)
    output_dir = tmp_path / "authorized_preflight"
    env = os.environ.copy()
    env.pop("OPENAI_COMPATIBLE_API_KEY", None)
    env.pop("ARK_API_KEY", None)

    completed = subprocess.run(
        [
            sys.executable,
            str(SCRIPT),
            "--output-dir",
            str(output_dir),
        ],
        cwd=ROOT,
        env=env,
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
    assert report["real_llm"]["credential_env_present"] is False
    assert report["real_llm"]["base_url_present"] is True
    assert report["real_llm"]["model_present"] is True
    assert report["real_llm"]["ready_for_live_real_llm_minieval"] is False
    assert report["real_llm"]["report_paths_safe"] is True
    assert report["real_llm"]["blockers"] == ["accepted credential env name is not present"]
    assert report["public_benchmark"]["ready_for_public_benchmark_run"] is False
    assert report["public_benchmark"]["next_required_decision"] == "dataset/baseline selection"
    assert any("Select a dataset and baseline family" in item for item in report["next_actions"])
    assert all("unsafe report destination" not in item for item in report["next_actions"])
    assert "authorized benchmark preflight report written" in completed.stdout


def test_preflight_becomes_ready_when_env_names_and_paths_are_safe(tmp_path):
    mod = load_module()
    protocol = json.loads(PROTOCOL.read_text(encoding="utf-8"))
    minieval_config = json.loads(MINIEVAL_CONFIG.read_text(encoding="utf-8"))
    public_candidates = json.loads(PUBLIC_CANDIDATES.read_text(encoding="utf-8"))
    real_llm_readiness = json.loads(REAL_LLM_READINESS.read_text(encoding="utf-8"))
    public_readiness = json.loads(PUBLIC_READINESS.read_text(encoding="utf-8"))

    report = mod.build_report(
        protocol_path=PROTOCOL,
        minieval_config_path=MINIEVAL_CONFIG,
        public_candidates_path=PUBLIC_CANDIDATES,
        real_llm_readiness_path=REAL_LLM_READINESS,
        public_readiness_path=PUBLIC_READINESS,
        environ={
            "OPENAI_COMPATIBLE_API_KEY": "secret-value",
            "OPENAI_COMPATIBLE_BASE_URL": "https://base.example.invalid/v1",
            "OPENAI_COMPATIBLE_MODEL": "placeholder-live-model",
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
    assert minieval_config["provider"]["allow_network"] is True
    assert minieval_config["provider"]["max_requests"] == 3
    assert minieval_config["provider"]["max_cost_usd"] == 0.03
    assert minieval_config["provider"]["max_output_tokens"] == 128
    assert minieval_config["provider"]["evidence_type"] == "authorized_real_llm_3_episode_minieval_non_benchmark"
    assert minieval_config["outputs"]["json_report"].startswith("reports/real_llm_authorized_minieval/")
    assert minieval_config["outputs"]["markdown_report"].startswith("reports/real_llm_authorized_minieval/")
    assert report["public_benchmark"]["ready_for_public_benchmark_run"] is False
    assert report["public_benchmark"]["next_required_decision"] == "dataset/baseline selection"
    assert protocol["schema"] == "guardflow.real_llm_benchmark_protocol.v1"
    assert len(public_candidates["candidates"]) == 5
    assert real_llm_readiness["summary"]["max_completed_episode_count"] == 30
    assert public_readiness["summary"]["candidate_count"] == 5
    assert minieval_config["provider"]["api_key_env"] == "OPENAI_COMPATIBLE_API_KEY"
    assert minieval_config["provider"]["base_url_env"] == "OPENAI_COMPATIBLE_BASE_URL"
    assert minieval_config["provider"]["model_env"] == "OPENAI_COMPATIBLE_MODEL"
    assert minieval_config["provider"]["timeout_seconds"] == 30
    assert minieval_config["provider"]["allow_network"] is True
    assert minieval_config["provider"]["required_env_vars"] == [
        "GUARDFLOW_REAL_LLM_ENABLE",
        "OPENAI_COMPATIBLE_API_KEY",
        "OPENAI_COMPATIBLE_BASE_URL",
        "OPENAI_COMPATIBLE_MODEL",
    ]
    assert all("=" not in item for item in minieval_config["provider"]["required_env_vars"])
    assert minieval_config["outputs"]["json_report"] == "reports/real_llm_authorized_minieval/real_llm_authorized_minieval_report.json"
    assert minieval_config["outputs"]["markdown_report"] == "reports/real_llm_authorized_minieval/real_llm_authorized_minieval_report.md"


def test_pilot_30_scaffold_remains_blocked_for_live_minieval_preflight():
    mod = load_module()
    report = mod.build_report(
        protocol_path=PROTOCOL,
        minieval_config_path=PILOT_30_CONFIG,
        public_candidates_path=PUBLIC_CANDIDATES,
        real_llm_readiness_path=REAL_LLM_READINESS,
        public_readiness_path=PUBLIC_READINESS,
        environ={
            "OPENAI_COMPATIBLE_API_KEY": "secret-value",
            "OPENAI_COMPATIBLE_BASE_URL": "https://base.example.invalid/v1",
            "OPENAI_COMPATIBLE_MODEL": "placeholder-live-model",
            "GUARDFLOW_REAL_LLM_ENABLE": "1",
            "GUARDFLOW_REAL_LLM_BENCHMARK_AUTHORIZED": "1",
            "GUARDFLOW_REAL_LLM_BENCHMARK_COST_ACK": "1",
        },
    )

    assert report["real_llm"]["ready_for_live_real_llm_minieval"] is False
    assert "max_requests is outside the live minieval ceiling" in report["real_llm"]["blockers"]
    assert "max_cost_usd exceeds the live minieval ceiling" in report["real_llm"]["blockers"]
    assert report["real_llm"]["report_paths_safe"] is True
