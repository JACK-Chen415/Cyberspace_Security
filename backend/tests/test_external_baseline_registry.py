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
