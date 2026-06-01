from __future__ import annotations

import importlib.util
import json
import subprocess
import sys
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
SCRIPT = ROOT / "scripts" / "run_external_baseline_controlled_projections.py"
VALIDATOR = ROOT / "scripts" / "validate_external_baseline_results.py"
SCHEMA = ROOT / "configs" / "evaluation" / "external_baseline_result_schema.json"


def load_script():
    spec = importlib.util.spec_from_file_location("guardflow_external_baseline_controlled_projections", SCRIPT)
    module = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


def load_validator():
    spec = importlib.util.spec_from_file_location("guardflow_external_baseline_result_validator", VALIDATOR)
    module = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


def test_missing_tools_emit_schema_valid_skipped_records(tmp_path):
    mod = load_script()
    validator = load_validator()

    def fail_if_called(*args, **kwargs):
        raise AssertionError("no subprocess calls expected when no CLI tools are installed")

    summary = mod.run_controlled_projections(
        output_dir=tmp_path / "controlled",
        which_func=lambda executable: None,
        run_func=fail_if_called,
        generated_at="2026-06-01T00:00:00Z",
    )

    normalized = tmp_path / "controlled" / mod.NORMALIZED_OUTPUT_NAME
    environment = tmp_path / "controlled" / mod.ENVIRONMENT_PROBE_NAME
    records = [json.loads(line) for line in normalized.read_text(encoding="utf-8").splitlines()]

    assert summary["external_tools_executed"] is False
    assert summary["projection_executed_count"] == 0
    assert summary["skipped_count"] == len(mod.CANDIDATE_SPECS)
    assert environment.is_file()
    assert all(record["execution_status"] == "skipped" for record in records)
    assert all(record["score"] is None for record in records)
    assert validator.validate_results(normalized, SCHEMA) == []


def test_installed_safe_tools_run_only_on_ephemeral_fixture_and_validate(tmp_path):
    mod = load_script()
    validator = load_validator()
    installed = {"detect-secrets", "gitleaks", "trufflehog", "semgrep"}
    commands: list[list[str]] = []

    def fake_which(executable: str) -> str | None:
        return f"/usr/local/bin/{executable}" if executable in installed else None

    def fake_run(command, check, capture_output, text, timeout, cwd=None):
        commands.append(command)
        assert check is False
        assert capture_output is True
        assert text is True
        assert timeout == 30
        executable = Path(command[0]).name

        if command[1:] in (["--version"], ["version"]):
            return subprocess.CompletedProcess(command, 0, stdout=f"{executable} 1.0.0\n", stderr="")

        if executable == "detect-secrets":
            assert cwd is not None
            fixture_dir = Path(cwd) / command[-1]
            assert fixture_dir.name == mod.FIXTURE_DIR_NAME
            assert fixture_dir.is_dir()
            assert not str(fixture_dir).startswith(str(ROOT))
            return subprocess.CompletedProcess(
                command,
                0,
                stdout=json.dumps(
                    {
                        "results": {
                            f"{mod.FIXTURE_DIR_NAME}/synthetic_inputs.txt": [
                                {
                                    "type": "AWS Access Key",
                                    "filename": f"{mod.FIXTURE_DIR_NAME}/synthetic_inputs.txt",
                                    "line_number": 3,
                                }
                            ]
                        }
                    }
                ),
                stderr="",
            )

        if executable == "gitleaks":
            raw_path = Path(command[command.index("--report-path") + 1])
            raw_path.write_text(json.dumps([{"RuleID": "generic-api-key", "Secret": mod.synthetic_aws_access_key()}]), encoding="utf-8")
            return subprocess.CompletedProcess(command, 0, stdout="", stderr="")

        if executable == "trufflehog":
            return subprocess.CompletedProcess(
                command,
                0,
                stdout=json.dumps({"DetectorName": "Slack", "Raw": mod.synthetic_slack_token()}) + "\n",
                stderr="",
            )

        if executable == "semgrep":
            return subprocess.CompletedProcess(
                command,
                0,
                stdout=json.dumps({"results": [{"check_id": "guardflow-controlled-prompt-injection-smoke"}]}),
                stderr="",
            )

        raise AssertionError(f"unexpected command: {command}")

    summary = mod.run_controlled_projections(
        output_dir=tmp_path / "controlled",
        which_func=fake_which,
        run_func=fake_run,
        generated_at="2026-06-01T00:00:00Z",
    )

    normalized = tmp_path / "controlled" / mod.NORMALIZED_OUTPUT_NAME
    report = tmp_path / "controlled" / mod.MARKDOWN_NAME
    environment = tmp_path / "controlled" / mod.ENVIRONMENT_PROBE_NAME
    records = [json.loads(line) for line in normalized.read_text(encoding="utf-8").splitlines()]
    executed = [record for record in records if record["execution_status"] == "predicted"]
    serialized_outputs = "\n".join(
        path.read_text(encoding="utf-8")
        for path in [
            normalized,
            report,
            environment,
            tmp_path / "controlled" / mod.SUMMARY_NAME,
            tmp_path / "controlled" / mod.RAW_DIR_NAME / "detect_secrets.json",
            tmp_path / "controlled" / mod.RAW_DIR_NAME / "gitleaks.json",
            tmp_path / "controlled" / mod.RAW_DIR_NAME / "trufflehog.jsonl",
            tmp_path / "controlled" / mod.RAW_DIR_NAME / "semgrep.json",
        ]
    )

    assert summary["tools_executed"] == ["detect-secrets", "gitleaks", "trufflehog", "semgrep"]
    assert summary["projection_executed_count"] == 4
    assert len(executed) == 4
    assert all(record["score"] is None for record in records)
    assert all(record["unsupported_capability"]["status"] == "supported" for record in executed)
    assert "real local external CLI execution on controlled internal synthetic fixture/projection" in serialized_outputs
    assert str(ROOT) not in serialized_outputs
    home_win = "/" + "home" + "/" + "win"
    assert home_win not in serialized_outputs
    assert "C:\\Users\\" not in serialized_outputs
    assert mod.synthetic_aws_access_key() not in serialized_outputs
    assert mod.synthetic_slack_token() not in serialized_outputs
    assert validator.validate_results(normalized, SCHEMA) == []
    assert len(commands) == 8
