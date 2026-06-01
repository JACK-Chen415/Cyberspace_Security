from __future__ import annotations

import importlib.util
import json
import subprocess
import sys
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
SCRIPT = ROOT / "scripts" / "run_external_baselines.py"
MODULE_PATH = ROOT / "backend" / "app" / "evaluation" / "external_baselines.py"


def load_module():
    spec = importlib.util.spec_from_file_location("guardflow_external_baselines", MODULE_PATH)
    module = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


def load_script_module():
    spec = importlib.util.spec_from_file_location("guardflow_run_external_baselines", SCRIPT)
    module = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


def test_registry_metadata_is_complete_and_scaffold_only_for_planned_external_baselines():
    mod = load_module()
    baseline_ids = [spec.baseline_id for spec in mod.BASELINE_REGISTRY]

    assert len(baseline_ids) == len(set(baseline_ids))
    assert {"gitleaks_like_external_planned", "detect_secrets_like_external_planned", "promptguard_like_external_skipped", "llm_guard_like_external_planned"}.issubset(set(baseline_ids))

    for spec in mod.BASELINE_REGISTRY:
        assert spec.baseline_id
        assert spec.family
        assert spec.mode_group
        assert spec.capabilities
        assert isinstance(spec.requires_external_tool, bool)
        assert spec.execution_status in {"planned", "scaffold", "available", "skipped"}
        assert spec.notes

    planned_external = [
        spec for spec in mod.BASELINE_REGISTRY if spec.requires_external_tool and spec.execution_status in {"planned", "skipped"}
    ]
    assert planned_external
    for spec in planned_external:
        text = f"{spec.notes} {spec.result_claim}".lower()
        assert spec.result_claim == "none"
        assert "measured" not in text
        assert "paper-ready result" not in text
        assert "no real results" in text or "not executed" in text or "placeholder" in text or "skipped" in text
        assert spec.command_template
        assert spec.expected_input_mode in mod.VALID_INPUT_MODES
        assert spec.expected_output_path
        assert spec.version_pin_required is True
        assert spec.network_allowed is False
        assert spec.real_execution is False
        assert spec.skip_reason

    assert mod.validate_registry() == []


def test_default_cli_lists_offline_json_without_external_dependencies():
    completed = subprocess.run(
        [sys.executable, str(SCRIPT)],
        cwd=ROOT,
        check=True,
        capture_output=True,
        text=True,
    )

    payload = json.loads(completed.stdout)
    assert payload["offline_default"] is True
    assert payload["network_access"] is False
    assert payload["external_tools_executed"] is False
    assert payload["validated"] is False
    assert len(payload["baselines"]) >= 4
    assert any(item["baseline_id"] == "guardflow_offline_llm_judge_scaffold" for item in payload["baselines"])


def test_validate_cli_reports_clean_registry():
    completed = subprocess.run(
        [sys.executable, str(SCRIPT), "--validate"],
        cwd=ROOT,
        check=True,
        capture_output=True,
        text=True,
    )

    payload = json.loads(completed.stdout)
    assert payload["validated"] is True
    assert payload["validation"]["ok"] is True
    assert payload["validation"]["error_count"] == 0
    assert payload["validation"]["errors"] == []


def test_plan_runs_cli_emits_external_dry_run_plan_without_results():
    completed = subprocess.run(
        [sys.executable, str(SCRIPT), "--plan-runs"],
        cwd=ROOT,
        check=True,
        capture_output=True,
        text=True,
    )

    payload = json.loads(completed.stdout)
    plan = payload["run_plan"]
    planned_runs = plan["planned_runs"]

    assert payload["external_tools_executed"] is False
    assert payload["real_results"] is False
    assert plan["plan_only"] is True
    assert plan["external_tools_executed"] is False
    assert plan["network_access"] is False
    assert plan["real_results"] is False
    assert planned_runs
    assert {item["baseline_id"] for item in planned_runs} == {
        "gitleaks_like_external_planned",
        "detect_secrets_like_external_planned",
        "promptguard_like_external_skipped",
        "llm_guard_like_external_planned",
    }

    for item in planned_runs:
        assert item["command_template"]
        assert item["expected_input_mode"]
        assert item["expected_output_path"]
        assert item["version_pin_required"] is True
        assert item["network_allowed"] is False
        assert item["real_execution"] is False
        assert item["skip_reason"]


def test_allow_external_execution_flag_is_refused():
    completed = subprocess.run(
        [sys.executable, str(SCRIPT), "--allow-external-execution"],
        cwd=ROOT,
        check=False,
        capture_output=True,
        text=True,
    )

    assert completed.returncode == 2
    assert completed.stdout == ""
    assert "External execution is refused" in completed.stderr


def test_markdown_report_is_plan_only_and_claims_no_external_execution(tmp_path):
    mod = load_script_module()
    payload = mod.build_payload(validate=True, plan_runs=True, config=mod.load_config(None))
    report_path = tmp_path / "external_baseline_registry_report.md"

    mod.write_markdown_report(payload, report_path)

    report = report_path.read_text(encoding="utf-8")
    assert "Plan-only/no external tool executed/no real results." in report
    assert "did not call external CLIs, APIs, LLMs, network services, or execute tools" in report
    assert "`external_tools_executed`: `false`" in report
    assert "`real_results`: `false`" in report
    assert "gitleaks_like_external_planned" in report
