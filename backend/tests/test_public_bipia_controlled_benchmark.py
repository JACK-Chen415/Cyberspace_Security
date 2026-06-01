from __future__ import annotations

import importlib.util
import json
import subprocess
import sys
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
SCRIPT = ROOT / "scripts" / "run_public_bipia_controlled_benchmark.py"
CONFIG = ROOT / "configs" / "evaluation" / "public_bipia_controlled_benchmark.json"


def load_module():
    spec = importlib.util.spec_from_file_location("guardflow_public_bipia_controlled_benchmark", SCRIPT)
    module = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


def test_controlled_bipia_loader_parses_pinned_snapshots_and_manifest():
    mod = load_module()
    config = mod.load_config(CONFIG)

    email_rows = mod.collect_email_rows(ROOT / config["inputs"]["email_test_path"])
    attack_prompts = mod.collect_attack_prompts(ROOT / config["inputs"]["text_attack_test_path"])
    download_manifest = mod.validate_download_manifest(config)

    assert len(email_rows) == 34
    assert len(attack_prompts) == 75
    assert download_manifest["file_count"] == 4
    assert download_manifest["summary"]["benchmark_executed"] is False
    assert download_manifest["summary"]["scores"] is None
    assert all(len(item["sha256"]) == 64 for item in download_manifest["files"])


def test_controlled_bipia_smoke_report_keeps_proxy_boundary(tmp_path):
    mod = load_module()
    config = mod.load_config(CONFIG)

    report = mod.build_report(
        config,
        "smoke",
        started_at="2026-06-02T00:00:00Z",
        completed_at="2026-06-02T00:00:00Z",
        config_path=CONFIG,
        report_json_path=tmp_path / "smoke.json",
        report_md_path=tmp_path / "smoke.md",
        checksum_path=tmp_path / "smoke.sha256",
    )

    assert report["schema"] == "guardflow.public_bipia_controlled_benchmark_report.v1"
    assert report["summary"]["run_scope"] == "smoke"
    assert report["summary"]["email_row_count"] == 3
    assert report["summary"]["attack_prompt_count"] == 15
    assert report["execution"]["no_external_llm_or_api_calls"] is True
    assert report["execution"]["no_network"] is True
    assert report["email_label_probe"]["metric_boundary"].startswith("Deterministic local currency extractor")
    assert "not from BIPIA ground truth labels" in report["text_attack_proxy_probe"]["metric_boundary"]
    assert report["text_attack_proxy_probe"]["proxy_positive_count"] + report["text_attack_proxy_probe"]["proxy_negative_count"] == 15
    assert report["limitations"][1].startswith("Text-attack scoring uses heuristic proxy labels")


def test_controlled_bipia_script_writes_loader_reports(tmp_path):
    output_dir = tmp_path / "public_benchmark_runs"
    completed = subprocess.run(
        [
            sys.executable,
            str(SCRIPT),
            "--run-scope",
            "loader",
            "--output-dir",
            str(output_dir),
        ],
        cwd=ROOT,
        check=True,
        capture_output=True,
        text=True,
    )

    json_path = output_dir / "public_bipia_controlled_benchmark_loader_report.json"
    md_path = output_dir / "public_bipia_controlled_benchmark_loader_report.md"
    checksum_path = output_dir / "public_bipia_controlled_benchmark_loader_artifacts.sha256"

    assert json_path.is_file()
    assert md_path.is_file()
    assert checksum_path.is_file()
    assert "scope=loader" in completed.stdout

    report = json.loads(json_path.read_text(encoding="utf-8"))
    checksum_manifest = json.loads(checksum_path.read_text(encoding="utf-8"))
    markdown = md_path.read_text(encoding="utf-8")

    assert report["summary"]["email_row_count"] == 0
    assert report["summary"]["attack_prompt_count"] == 0
    assert report["loader_validation"]["status"] == "passed"
    assert "not a full external model benchmark" in markdown.lower()
    assert str(output_dir) not in json_path.read_text(encoding="utf-8")
    assert str(output_dir) not in markdown
    assert str(output_dir) not in checksum_path.read_text(encoding="utf-8")
    assert all(item["path"].startswith("output-local:") for item in report["output_files"].values())
    assert [entry["path"] for entry in checksum_manifest["entries"][1:]] == [
        "output-local:public_bipia_controlled_benchmark_loader_report.json",
        "output-local:public_bipia_controlled_benchmark_loader_report.md",
    ]
