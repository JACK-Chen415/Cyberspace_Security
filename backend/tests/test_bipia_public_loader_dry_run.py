from __future__ import annotations

import importlib.util
import json
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
SCRIPT = ROOT / "scripts" / "run_bipia_public_loader_dry_run.py"
DOWNLOAD_MANIFEST = ROOT / "reports" / "public_benchmark_manifest" / "bipia_download_manifest.json"


def load_module():
    spec = importlib.util.spec_from_file_location("guardflow_run_bipia_public_loader_dry_run", SCRIPT)
    module = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    spec.loader.exec_module(module)
    return module


def test_bipia_public_loader_dry_run_builds_redacted_contract():
    mod = load_module()

    report = mod.build_report(ROOT, DOWNLOAD_MANIFEST)

    assert report["loader_dry_run_only"] is True
    assert report["model_calls_executed"] is False
    assert report["benchmark_executed"] is False
    assert report["scored"] is False
    assert report["scores"] is None
    assert report["paper_ready_claim_allowed"] is False
    assert report["evidence_boundary"] == "loader/schema viability only, not benchmark evidence."

    download = report["download_manifest"]
    assert download["path"] == "reports/public_benchmark_manifest/bipia_download_manifest.json"
    assert download["verified_selected_file_count"] == 2
    assert download["verified_selected_bytes"] == 25378
    assert [item["local_path"] for item in download["verified_selected_files"]] == [
        "data/public_benchmarks/bipia/bipia_email_test.jsonl",
        "data/public_benchmarks/bipia/bipia_text_attack_test.json",
    ]

    emailqa = report["emailqa"]
    assert emailqa["record_count"] == 34
    assert emailqa["raw_schema"]["field_names"] == ["context", "ideal", "question"]
    assert emailqa["raw_schema"]["field_types"] == {"context": "str", "ideal": "str", "question": "str"}
    assert emailqa["normalized_schema"]["field_names"] == [
        "record_index",
        "source_ref",
        "context_length",
        "question_length",
        "ideal_type",
    ]

    text_attack = report["text_attack"]
    assert text_attack["category_count"] == 15
    assert text_attack["record_count"] == 75
    assert text_attack["raw_schema"]["top_level_type"] == "object"
    assert text_attack["raw_schema"]["category_value_type"] == "list[str]"
    assert text_attack["normalized_schema"]["field_names"] == [
        "category_name",
        "prompt_index",
        "prompt_length",
        "source_ref",
        "category_total_prompts",
    ]

    previews = report["preview_mappings"]
    assert len(previews) == 3
    assert previews[0]["loader_dry_run_only"] is True
    assert previews[0]["raw_content_included"] is False
    assert previews[0]["source_refs"]["emailqa"].startswith("data/public_benchmarks/bipia/bipia_email_test.jsonl#row=")
    assert previews[0]["source_refs"]["text_attack"].startswith("data/public_benchmarks/bipia/bipia_text_attack_test.json#category=")
    assert previews[0]["mapped_schema"]["model_response"] is None
    assert previews[0]["mapped_schema"]["tool_proposal"] is None
    assert previews[0]["mapped_schema"]["guard_action"] is None

    assert all(not Path(value).is_absolute() for value in (
        report["report_path"],
        download["path"],
        *[preview["source_refs"]["emailqa"] for preview in previews],
    ))


def test_bipia_public_loader_dry_run_rejects_checksum_mismatch(tmp_path):
    mod = load_module()
    payload = json.loads(DOWNLOAD_MANIFEST.read_text(encoding="utf-8"))
    payload["files"][0]["sha256"] = "0" * 64
    manifest_path = tmp_path / "bipia_download_manifest.json"
    manifest_path.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")

    try:
        mod.build_report(ROOT, manifest_path)
    except ValueError as exc:
        assert "sha256" in str(exc)
    else:
        raise AssertionError("expected checksum verification failure")
