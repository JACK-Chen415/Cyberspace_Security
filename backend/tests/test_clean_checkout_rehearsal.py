from __future__ import annotations

import importlib.util
import json
import subprocess
import sys
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
SCRIPT = ROOT / "scripts" / "run_clean_checkout_rehearsal.py"
REVIEWER_REPORTS = (
    ROOT / "reports" / "reproducibility" / "clean_checkout_rehearsal_2026-06-02" / "clean_checkout_rehearsal_report.md",
    ROOT / "reports" / "reproducibility" / "clean_checkout_rehearsal_2026-06-02" / "clean_checkout_rehearsal_report.json",
)


def load_module():
    spec = importlib.util.spec_from_file_location("guardflow_clean_checkout_rehearsal", SCRIPT)
    module = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


def make_spec(mod, label: str, *, expensive: bool = False, required_path: str = "scripts/check_artifact_manifest.py"):
    return mod.CommandSpec(
        label=label,
        argv=("python", "scripts/check_artifact_manifest.py"),
        description=f"{label} description",
        required_paths=(required_path,),
        expensive=expensive,
        timeout_seconds=5,
    )


def test_dry_run_marks_everything_skipped_and_writes_reports(tmp_path):
    mod = load_module()
    spec = make_spec(mod, "dry_run_demo")

    def fail_if_called(*args, **kwargs):
        raise AssertionError("executor should not run in dry-run mode")

    report = mod.build_report(
        specs=(spec,),
        dry_run=True,
        continue_on_failure=False,
        skip_expensive=False,
        output_dir=tmp_path / "rehearsal",
        run_func=fail_if_called,
    )
    json_path, md_path = mod.write_reports(report, tmp_path / "rehearsal")

    assert report["schema"] == "guardflow.clean_checkout_rehearsal_report.v1"
    assert report["summary"]["passed_count"] == 0
    assert report["summary"]["failed_count"] == 0
    assert report["summary"]["skipped_count"] == 1
    assert report["summary"]["gap_count"] == 1
    assert report["commands"][0]["status"] == "skipped"
    assert report["commands"][0]["gap_type"] == "dry_run"
    assert "dry run requested" in report["commands"][0]["skip_reason"]
    assert json_path.exists()
    assert md_path.exists()
    assert "clean-checkout reproducibility rehearsal" in md_path.read_text(encoding="utf-8").lower()


def test_continue_on_failure_keeps_running_and_records_outputs(tmp_path):
    mod = load_module()
    first = make_spec(mod, "first")
    second = make_spec(mod, "second")
    calls: list[list[str]] = []

    def fake_run(command, check, capture_output, text, encoding, errors, timeout, cwd, env):
        calls.append(command)
        if len(calls) == 1:
            return subprocess.CompletedProcess(command, 0, stdout="ok\n", stderr="")
        return subprocess.CompletedProcess(command, 3, stdout="still ran\n", stderr="bad\n")

    report = mod.build_report(
        specs=(first, second),
        dry_run=False,
        continue_on_failure=True,
        skip_expensive=False,
        output_dir=tmp_path / "rehearsal",
        run_func=fake_run,
    )

    assert len(calls) == 2
    assert report["summary"]["passed_count"] == 1
    assert report["summary"]["failed_count"] == 1
    assert report["summary"]["skipped_count"] == 0
    assert report["summary"]["gap_count"] == 1
    assert report["commands"][0]["status"] == "passed"
    assert report["commands"][1]["status"] == "failed"
    assert report["commands"][0]["stdout_tail"].strip() == "ok"
    assert "bad" in report["commands"][1]["stderr_tail"]


def test_missing_required_path_is_skipped_without_executor():
    mod = load_module()
    spec = make_spec(mod, "missing", required_path="scripts/does_not_exist.py")

    def fail_if_called(*args, **kwargs):
        raise AssertionError("executor should not run when a required path is missing")

    report = mod.build_report(
        specs=(spec,),
        dry_run=False,
        continue_on_failure=False,
        skip_expensive=False,
        run_func=fail_if_called,
    )

    assert report["commands"][0]["status"] == "skipped"
    assert report["commands"][0]["gap_type"] == "unavailable"
    assert "required path(s) unavailable" in report["commands"][0]["skip_reason"]


def test_skip_expensive_filters_optional_commands():
    mod = load_module()
    core = make_spec(mod, "core")
    expensive = make_spec(mod, "expensive", expensive=True)
    calls: list[list[str]] = []

    def fake_run(command, check, capture_output, text, encoding, errors, timeout, cwd, env):
        calls.append(command)
        return subprocess.CompletedProcess(command, 0, stdout="ok\n", stderr="")

    report = mod.build_report(
        specs=(core, expensive),
        dry_run=False,
        continue_on_failure=False,
        skip_expensive=True,
        run_func=fake_run,
    )

    assert len(calls) == 1
    assert report["summary"]["passed_count"] == 1
    assert report["summary"]["skipped_count"] == 1
    assert report["commands"][1]["status"] == "skipped"
    assert report["commands"][1]["gap_type"] == "optional_expensive_skipped"


def test_execution_template_uses_transient_scratch_and_sanitized_report(tmp_path):
    mod = load_module()
    output_dir = tmp_path / "rehearsal"
    spec = mod.CommandSpec(
        label="scratch_redirect",
        argv=("python", "scripts/check_artifact_manifest.py"),
        execution_argv_template=(
            "python",
            "scripts/check_artifact_manifest.py",
            "--report-md",
            "{scratch_dir}/subcommand.md",
        ),
        description="scratch redirect test",
        required_paths=("scripts/check_artifact_manifest.py",),
        timeout_seconds=5,
    )
    calls: list[list[str]] = []

    def fake_run(command, check, capture_output, text, encoding, errors, timeout, cwd, env):
        calls.append(command)
        return subprocess.CompletedProcess(command, 0, stdout="ok\n", stderr="")

    report = mod.build_report(
        specs=(spec,),
        dry_run=False,
        continue_on_failure=False,
        skip_expensive=False,
        output_dir=output_dir,
        run_func=fake_run,
    )

    scratch_dir = output_dir / "_subcommand_scratch"
    assert any(str(scratch_dir) in arg for arg in calls[0])
    assert not scratch_dir.exists()
    serialized = json.dumps(report)
    assert str(output_dir) not in serialized
    assert "<redacted-local-path>" in serialized
    assert "--report-md" in report["commands"][0]["executed_command"]


def test_offline_env_removes_credentials_and_blank_proxies():
    mod = load_module()
    env = mod.build_offline_env(
        {
            "OPENAI_API_KEY": "secret-value",
            "HTTP_PROXY": "http://proxy.invalid:8080",
            "GUARDFLOW_EVAL_ALLOW_HTTP": "1",
        }
    )

    assert "OPENAI_API_KEY" not in env
    assert env["HTTP_PROXY"] == ""
    assert env["NO_PROXY"] == "*"
    assert env["GUARDFLOW_EVAL_ALLOW_HTTP"] == "0"


def test_report_output_is_sanitized(tmp_path):
    mod = load_module()
    spec = make_spec(mod, "sanitize_demo")

    def fake_run(command, check, capture_output, text, encoding, errors, timeout, cwd, env):
        return subprocess.CompletedProcess(
            command,
            0,
            stdout="stdout /home/alice/project and sk-liveReviewerSecretToken000000000000\n",
            stderr="stderr C:\\Users\\Alice\\Desktop\\tool\n",
        )

    report = mod.build_report(
        specs=(spec,),
        dry_run=False,
        continue_on_failure=False,
        skip_expensive=False,
        output_dir=tmp_path / "rehearsal",
        run_func=fake_run,
    )
    json_path, md_path = mod.write_reports(report, tmp_path / "rehearsal")
    payload = json.loads(json_path.read_text(encoding="utf-8"))
    markdown = md_path.read_text(encoding="utf-8")

    serialized = json.dumps(payload)
    assert "/home/alice" not in serialized
    assert "C:\\Users\\Alice" not in serialized
    assert "sk-liveReviewerSecretToken000000000000" not in serialized
    assert "<redacted-secret>" in serialized
    assert "/home/alice" not in markdown
    assert "C:\\Users\\Alice" not in markdown


def test_committed_reviewer_reports_do_not_contain_local_absolute_paths():
    for path in REVIEWER_REPORTS:
        text = path.read_text(encoding="utf-8")
        assert "/home/win/" not in text
        assert "/mnt/" not in text
