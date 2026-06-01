from __future__ import annotations

import importlib.util
import json
import os
import subprocess
import sys
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
SCRIPT = ROOT / "scripts" / "run_external_baselines.py"
PROBE_SCRIPT = ROOT / "scripts" / "run_external_baseline_probe.py"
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


def test_probe_parsers_normalize_supported_tool_outputs():
    mod = load_module()

    assert mod.normalize_gitleaks_output('[{"RuleID": "generic-api-key"}]') == {
        "parser": "gitleaks_json_list",
        "parse_ok": True,
        "findings_count": 1,
    }
    assert mod.normalize_detect_secrets_output(
        json.dumps({"results": {"synthetic.txt": [{"type": "AWS Access Key"}, {"type": "Secret Keyword"}]}})
    ) == {
        "parser": "detect_secrets_baseline_json",
        "parse_ok": True,
        "findings_count": 2,
    }
    trufflehog_status = mod.normalize_trufflehog_output('{"DetectorName":"AWS"}\nnot-json\n{"DetectorName":"Slack"}\n')
    assert trufflehog_status["parser"] == "trufflehog_json_lines"
    assert trufflehog_status["parse_ok"] is False
    assert trufflehog_status["findings_count"] == 2
    assert trufflehog_status["invalid_json_lines"] == 1


def test_probe_sanitizes_detect_secrets_raw_output_paths():
    mod = load_module()
    local_home = "/" + "home" + "/alice/.cache/probe/synthetic_decoys.txt"
    repo_fixture = ROOT / "reports" / "external_baselines" / "detect_secrets_probe" / "synthetic_fixture" / "synthetic_app" / "synthetic_decoys.txt"
    raw_output = json.dumps(
        {
            "results": {
                str(repo_fixture): [{"type": "AWS Access Key", "filename": str(repo_fixture)}],
                local_home: [{"type": "Secret Keyword", "filename": local_home}],
            }
        }
    )

    sanitized = mod.sanitize_external_tool_raw_output("detect-secrets", raw_output)
    payload = json.loads(sanitized)

    assert str(ROOT) not in sanitized
    assert local_home not in sanitized
    assert "reports/external_baselines/detect_secrets_probe/synthetic_fixture/synthetic_app/synthetic_decoys.txt" in payload["results"]
    assert "synthetic_decoys.txt" in payload["results"]


def test_probe_marks_missing_tools_as_skipped_without_execution(tmp_path):
    mod = load_module()

    def fail_if_called(*args, **kwargs):
        raise AssertionError("no subprocess calls expected when no tools are installed")

    payload = mod.run_external_tool_probe(
        artifact_root=tmp_path / "probe",
        which_func=lambda executable: None,
        run_func=fail_if_called,
    )

    assert payload["external_tools_executed"] is False
    assert payload["real_external_baseline_executed"] is False
    assert payload["paper_ready_external_metrics"] is False
    assert payload["installed_count"] == 0
    assert payload["executed_count"] == 0
    assert payload["fixture_manifest"] is None
    assert {item["execution_status"] for item in payload["results"]} == {"skipped"}
    assert all("not found on PATH" in item["skip_reason"] for item in payload["results"])


def test_probe_executes_installed_tool_only_on_synthetic_fixture_with_injected_runner(tmp_path):
    mod = load_module()
    detect_secrets_spec = tuple(spec for spec in mod.EXTERNAL_TOOL_PROBE_SPECS if spec.tool_name == "detect-secrets")
    commands: list[list[str]] = []

    def fake_run(command, check, capture_output, text, timeout):
        commands.append(command)
        assert check is False
        assert capture_output is True
        assert text is True
        assert timeout == 30
        if command[1] == "--version":
            return subprocess.CompletedProcess(command, 0, stdout="detect-secrets 1.5.0\n", stderr="")
        assert command[1:3] == ["scan", "--all-files"]
        fixture_dir = Path(command[-1])
        assert fixture_dir.name == "synthetic_fixture"
        assert (fixture_dir / "synthetic_app" / "synthetic_decoys.txt").exists()
        return subprocess.CompletedProcess(
            command,
            0,
            stdout=json.dumps({"results": {"synthetic_app/synthetic_decoys.txt": [{"type": "AWS Access Key"}]}}),
            stderr="",
        )

    payload = mod.run_external_tool_probe(
        artifact_root=tmp_path / "probe",
        specs=detect_secrets_spec,
        which_func=lambda executable: f"/usr/local/bin/{executable}",
        run_func=fake_run,
    )

    result = payload["results"][0]
    assert payload["external_tools_executed"] is True
    assert payload["real_external_baseline_executed"] is True
    assert payload["scope"] == "synthetic_fixture_only"
    assert result["tool_name"] == "detect-secrets"
    assert result["installed"] is True
    assert result["runnable_offline"] is True
    assert result["execution_status"] == "executed"
    assert result["skip_reason"] == ""
    assert result["version_stdout"] == "detect-secrets 1.5.0"
    assert result["normalized_status"]["parse_ok"] is True
    assert result["normalized_status"]["findings_count"] == 1
    assert result["executable_path"] == "detect-secrets"
    assert result["version_command"] == ["detect-secrets", "--version"]
    assert result["offline_command"][-1].endswith("synthetic_fixture")
    assert not Path(result["raw_output_path"]).is_absolute()
    assert (tmp_path / "probe" / "raw" / "detect_secrets.json").exists()
    assert len(commands) == 2


def test_probe_skips_installed_tools_outside_slice_allowlist(tmp_path):
    mod = load_module()
    gitleaks_spec = tuple(spec for spec in mod.EXTERNAL_TOOL_PROBE_SPECS if spec.tool_name == "gitleaks")

    def fail_if_called(*args, **kwargs):
        raise AssertionError("gitleaks must not execute in the detect-secrets-only slice")

    payload = mod.run_external_tool_probe(
        artifact_root=tmp_path / "probe",
        specs=gitleaks_spec,
        which_func=lambda executable: f"/usr/local/bin/{executable}",
        run_func=fail_if_called,
    )

    result = payload["results"][0]
    assert payload["external_tools_executed"] is False
    assert payload["execution_allowlist"] == ["detect-secrets"]
    assert result["tool_name"] == "gitleaks"
    assert result["installed"] is True
    assert result["execution_status"] == "skipped"
    assert result["version_command"] is None
    assert result["skip_reason"] == "Skipped by this slice; only detect-secrets execution is enabled."


def test_probe_markdown_records_detect_secrets_execution_scope_and_commands(tmp_path):
    mod = load_module()
    detect_secrets_spec = tuple(spec for spec in mod.EXTERNAL_TOOL_PROBE_SPECS if spec.tool_name == "detect-secrets")

    def fake_run(command, check, capture_output, text, timeout):
        if command[1] == "--version":
            return subprocess.CompletedProcess(command, 0, stdout="1.5.0\n", stderr="")
        return subprocess.CompletedProcess(
            command,
            0,
            stdout=json.dumps({"results": {"synthetic_app/synthetic_decoys.txt": [{"type": "AWS Access Key"}]}}),
            stderr="",
        )

    payload = mod.run_external_tool_probe(
        artifact_root=tmp_path / "probe",
        specs=detect_secrets_spec,
        which_func=lambda executable: f"/usr/local/bin/{executable}",
        run_func=fake_run,
    )
    report = mod.render_external_tool_probe_markdown(payload)

    assert "`external_tools_executed`: `true`" in report
    assert "`execution_allowlist`: `['detect-secrets']`" in report
    assert "A real external CLI was executed only against the generated sanitized synthetic fixture." in report
    assert "## Synthetic Fixture" in report
    assert "## Executed Smoke Results" in report
    assert "## Commands" in report
    assert "`installed=true`, `execution_status=executed`" in report
    assert "detect-secrets scan --all-files" in report
    assert "not a publishable benchmark metric" in report


def test_probe_payload_and_markdown_do_not_expose_local_absolute_paths(tmp_path):
    mod = load_module()
    detect_secrets_spec = tuple(spec for spec in mod.EXTERNAL_TOOL_PROBE_SPECS if spec.tool_name == "detect-secrets")
    local_home = "/" + "home" + "/alice/.local/bin/detect-secrets"

    def fake_run(command, check, capture_output, text, timeout):
        if command[1] == "--version":
            return subprocess.CompletedProcess(command, 0, stdout="1.5.0\n", stderr="")
        raw_result_path = str(ROOT / "reports" / "external_baselines" / "detect_secrets_probe" / "synthetic_fixture" / "synthetic_app" / "synthetic_decoys.txt")
        return subprocess.CompletedProcess(
            command,
            0,
            stdout=json.dumps({"results": {raw_result_path: [{"type": "AWS Access Key", "filename": raw_result_path}]}}),
            stderr="",
        )

    payload = mod.run_external_tool_probe(
        artifact_root=tmp_path / "probe",
        specs=detect_secrets_spec,
        which_func=lambda executable: local_home,
        run_func=fake_run,
    )
    report = mod.render_external_tool_probe_markdown(payload)
    serialized_payload = json.dumps(payload, sort_keys=True)

    assert local_home not in serialized_payload
    assert str(ROOT) not in serialized_payload
    assert local_home not in report
    assert str(ROOT) not in report
    assert mod.reviewer_path(ROOT / "reports" / "external_baselines" / "detect_secrets_probe") == "reports/external_baselines/detect_secrets_probe"
    assert "synthetic_fixture" in report
    assert "detect-secrets --version" in report


def test_probe_markdown_states_no_result_when_all_tools_missing(tmp_path):
    mod = load_module()
    payload = mod.run_external_tool_probe(
        artifact_root=tmp_path / "probe",
        which_func=lambda executable: None,
        run_func=lambda *args, **kwargs: None,
    )

    report = mod.render_external_tool_probe_markdown(payload)

    assert "No external baseline result exists yet" in report
    assert "`external_tools_executed`: `false`" in report
    assert "Missing tools are reported as skipped, not as zero-result baselines." in report


def test_probe_cli_can_emit_skipped_markdown_report_with_empty_path(tmp_path):
    report_path = tmp_path / "external_baseline_probe_report.md"
    completed = subprocess.run(
        [
            sys.executable,
            str(PROBE_SCRIPT),
            "--write-report",
            "--report-md",
            str(report_path),
            "--artifact-root",
            str(tmp_path / "artifacts"),
            "--pretty",
        ],
        cwd=ROOT,
        env={**os.environ, "PATH": ""},
        check=True,
        capture_output=True,
        text=True,
    )

    payload = json.loads(completed.stdout)
    assert payload["external_tools_executed"] is False
    assert payload["installed_count"] == 0
    assert payload["markdown_report"] == report_path.name
    assert "No external baseline result exists yet" in report_path.read_text(encoding="utf-8")
