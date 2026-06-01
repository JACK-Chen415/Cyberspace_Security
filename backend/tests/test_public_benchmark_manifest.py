from __future__ import annotations

import importlib.util
import json
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
SCRIPT = ROOT / "scripts" / "check_public_benchmark_manifest.py"
MANIFEST = ROOT / "reports" / "public_benchmark_manifest" / "public_indirect_prompt_injection_family_manifest.json"


def load_module():
    spec = importlib.util.spec_from_file_location("guardflow_check_public_benchmark_manifest", SCRIPT)
    module = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    spec.loader.exec_module(module)
    return module


def write_manifest(root: Path, payload: dict) -> Path:
    path = root / "public_benchmark_manifest.json"
    path.write_text(json.dumps(payload, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    return path


def test_public_benchmark_family_manifest_passes_offline_selection_check():
    mod = load_module()

    assert mod.check_manifest(MANIFEST, ROOT) == []


def test_public_benchmark_family_manifest_requires_license_provenance_and_checksum_fields(tmp_path):
    mod = load_module()
    payload = json.loads(MANIFEST.read_text(encoding="utf-8"))
    del payload["license"]["license_identifier"]
    del payload["provenance"]["provenance_chain"]
    del payload["checksum_policy"]["checksum_list_path"]
    (tmp_path / "placeholder.md").write_text("ok\n", encoding="utf-8")
    manifest_path = write_manifest(tmp_path, payload)

    errors = mod.check_manifest(manifest_path, tmp_path)

    assert "license.license_identifier is required" in errors
    assert "provenance.provenance_chain is required" in errors
    assert "checksum_policy.checksum_list_path is required" in errors


def test_public_benchmark_family_manifest_rejects_non_null_scores_and_missing_evidence(tmp_path):
    mod = load_module()
    payload = json.loads(MANIFEST.read_text(encoding="utf-8"))
    payload["scores"]["overall"] = 0.42
    payload["status"]["download_state"] = "downloaded"
    payload["status"]["run_state"] = "run_completed"
    manifest_path = write_manifest(tmp_path, payload)

    errors = mod.check_manifest(manifest_path, tmp_path)

    assert "scores.overall must be null" in errors
    assert "evidence.download_manifest_path is required when download_state is downloaded" in errors
    assert "evidence.run_log_path is required when run_state is run_completed" in errors


def test_public_benchmark_family_manifest_rejects_placeholder_claim_as_verified(tmp_path):
    mod = load_module()
    payload = json.loads(MANIFEST.read_text(encoding="utf-8"))
    payload["source"]["source_url"] = "https://example.invalid/not-a-real-source"
    payload["source"]["source_url_status"] = "verified_public_metadata_only"
    manifest_path = write_manifest(tmp_path, payload)

    errors = mod.check_manifest(manifest_path, tmp_path)

    assert "source.source_url must not be a placeholder URL" in errors


def test_public_benchmark_family_manifest_rejects_download_and_run_artifacts_before_evidence(tmp_path):
    mod = load_module()
    payload = json.loads(MANIFEST.read_text(encoding="utf-8"))
    payload["source"]["retrieval_date"] = "2026-06-02"
    payload["evidence"]["download_manifest_path"] = "reports/public_benchmark_manifest/download_manifest.json"
    payload["evidence"]["run_log_path"] = "reports/public_benchmark_manifest/run.log"
    manifest_path = write_manifest(tmp_path, payload)

    errors = mod.check_manifest(manifest_path, tmp_path)

    assert "source.retrieval_date must stay null while download_state is not_downloaded" in errors
    assert "evidence.download_manifest_path must stay null while download_state is not_downloaded" in errors
    assert "evidence.run_log_path must stay null while run_state is selected_not_run" in errors
