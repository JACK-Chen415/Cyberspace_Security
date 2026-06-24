from __future__ import annotations

import importlib.util
import json
import shutil
import subprocess
import sys
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
SCRIPT = ROOT / "scripts" / "run_reviewer_reproducibility_quickstart.py"
REVIEWER_REPORTS = (
    ROOT / "reports" / "reproducibility" / "reviewer_quickstart" / "reviewer_quickstart_report.json",
    ROOT / "reports" / "reproducibility" / "reviewer_quickstart" / "reviewer_quickstart_report.md",
)
REVIEWER_BOOTSTRAP_FILES = (
    ROOT / "docs" / "REVIEWER_ENVIRONMENT_BOOTSTRAP.md",
    ROOT / "requirements" / "reviewer-bootstrap.txt",
    ROOT / "docs" / "REVIEWER_REPRODUCIBILITY_QUICKSTART.md",
    ROOT / "docs" / "ARTIFACT_REPRODUCIBILITY_GUIDE.md",
)
FORBIDDEN_LOCAL_PATH_SNIPPETS = ("/home/win", "/mnt/", "/tmp/", "/var/tmp/")


def load_module():
    spec = importlib.util.spec_from_file_location("guardflow_reviewer_reproducibility_quickstart", SCRIPT)
    module = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


def test_default_output_dir_uses_temp_and_stays_outside_repo():
    mod = load_module()
    output_dir, output_is_temp = mod.resolve_output_dir(None)
    try:
        assert output_is_temp is True
        assert not output_dir.resolve().is_relative_to(ROOT)
    finally:
        shutil.rmtree(output_dir, ignore_errors=True)


def test_build_report_redirects_temp_outputs_and_sanitizes_text(tmp_path):
    mod = load_module()
    calls: list[list[str]] = []

    def fake_run(command, check, capture_output, text, encoding, errors, timeout, cwd, env):
        calls.append(command)
        if command[1].endswith("check_real_baseline_evidence_gate.py"):
            return subprocess.CompletedProcess(
                command,
                0,
                stdout="gate ok /tmp/guardflow-reviewer-quickstart-subcommands-abc123/report.json\n",
                stderr="",
            )
        if command[1].endswith("check_external_baseline_preflight.py"):
            return subprocess.CompletedProcess(
                command,
                0,
                stdout="preflight ok /home/win/private and /mnt/c/Users/Alice/token\n",
                stderr="stderr with C:\\Users\\Alice\\Desktop\\tool\n",
            )
        return subprocess.CompletedProcess(command, 0, stdout="ok\n", stderr="")

    report = mod.build_report(
        scratch_dir=tmp_path,
        generated_at="2026-06-02T00:00:00Z",
        run_func=fake_run,
    )
    json_path, md_path = mod.write_reports(report, tmp_path / "report")
    payload = json.loads(json_path.read_text(encoding="utf-8"))
    markdown = md_path.read_text(encoding="utf-8")
    serialized = json.dumps(payload, sort_keys=True)

    assert len(calls) == 7
    assert all(call[0] == sys.executable for call in calls)
    assert all(command["command"].startswith("python ") for command in report["commands"])
    assert report["summary"]["passed_count"] == 7
    assert report["summary"]["failed_count"] == 0
    assert report["summary"]["skipped_count"] == 0
    assert "<redacted-temp-path>" in serialized
    assert "/home/win/" not in serialized
    assert "/mnt/" not in serialized
    assert "C:\\Users\\Alice" not in serialized
    assert "/tmp/" not in serialized
    assert "<redacted-temp-path>" in markdown
    assert "/home/win/" not in markdown
    assert "/mnt/" not in markdown
    assert "C:\\Users\\Alice" not in markdown


def test_committed_reviewer_reports_do_not_contain_local_absolute_paths():
    for path in REVIEWER_REPORTS:
        text = path.read_text(encoding="utf-8")
        assert "/home/win/" not in text
        assert "/mnt/" not in text
        assert "/tmp/" not in text
        assert "/var/tmp/" not in text


def test_reviewer_bootstrap_files_exist_and_avoid_local_absolute_paths():
    for path in REVIEWER_BOOTSTRAP_FILES:
        assert path.is_file(), f"missing reviewer bootstrap file: {path.relative_to(ROOT)}"
        text = path.read_text(encoding="utf-8")
        for forbidden in FORBIDDEN_LOCAL_PATH_SNIPPETS:
            assert forbidden not in text, f"{path.relative_to(ROOT)} contains {forbidden}"
