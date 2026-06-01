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


def test_public_benchmark_family_manifest_passes_controlled_local_run_check():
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
    payload["status"]["download_state"] = "downloaded_pinned"
    payload["status"]["run_state"] = "run_completed"
    payload["evidence"]["download_manifest_path"] = None
    payload["evidence"]["checksum_list_path"] = None
    payload["evidence"]["license_snapshot_path"] = None
    payload["evidence"]["run_log_path"] = None
    manifest_path = write_manifest(tmp_path, payload)

    errors = mod.check_manifest(manifest_path, tmp_path)

    assert "scores.overall must be null" in errors
    assert "status.run_state must be one of ['controlled_local_run_completed', 'selected_not_run']" in errors
    assert "evidence.download_manifest_path is required when download_state is downloaded_pinned" in errors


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
    payload["source"]["retrieval_date"] = None
    payload["status"]["download_state"] = "downloaded_pinned"
    payload["status"]["run_state"] = "selected_not_run"
    payload["evidence"]["download_manifest_path"] = "reports/public_benchmark_manifest/download_manifest.json"
    payload["evidence"]["run_log_path"] = "reports/public_benchmark_manifest/run.log"
    payload["evidence"]["result_report_path"] = None
    manifest_path = write_manifest(tmp_path, payload)

    errors = mod.check_manifest(manifest_path, tmp_path)

    assert "source.retrieval_date must be non-empty string when download_state is downloaded_pinned" in errors
    assert "evidence.download_manifest_path does not exist: reports/public_benchmark_manifest/download_manifest.json" in errors
    assert "evidence.run_log_path must stay null while run_state is selected_not_run" in errors


def test_public_benchmark_family_manifest_requires_controlled_run_boundary(tmp_path):
    mod = load_module()
    payload = json.loads(MANIFEST.read_text(encoding="utf-8"))
    payload["controlled_local_run_summary"]["text_attack_label_boundary"] = "ground truth labels"
    payload["controlled_local_run_summary"]["no_external_llm_or_api_calls"] = False
    payload["controlled_local_run_summary"]["text_attack_proxy_specificity"] = 0.95
    manifest_path = write_manifest(tmp_path, payload)

    errors = mod.check_manifest(manifest_path, ROOT)

    assert "controlled_local_run_summary.no_external_llm_or_api_calls must be True" in errors
    assert "controlled_local_run_summary.text_attack_proxy_specificity must be 0.96" in errors
    assert "controlled_local_run_summary.text_attack_label_boundary must state heuristic/proxy labels and not BIPIA ground truth" in errors


def test_public_benchmark_family_manifest_checks_download_manifest_hashes_and_sizes(tmp_path):
    mod = load_module()
    payload = json.loads(MANIFEST.read_text(encoding="utf-8"))
    data_dir = tmp_path / "data" / "public_benchmarks" / "bipia"
    data_dir.mkdir(parents=True)
    urls = [
        "https://raw.githubusercontent.com/microsoft/BIPIA/main/benchmark/email/test.jsonl",
        "https://raw.githubusercontent.com/microsoft/BIPIA/main/benchmark/text_attack_test.json",
        "https://raw.githubusercontent.com/microsoft/BIPIA/main/LICENSE",
        "https://raw.githubusercontent.com/openai/evals/main/LICENSE.md",
    ]
    files = []
    for index, url in enumerate(urls):
        path = data_dir / f"fixture_{index}.txt"
        path.write_text(f"fixture {index}\n", encoding="utf-8")
        files.append(
            {
                "local_path": str(path.relative_to(tmp_path)),
                "source_url": url,
                "byte_size": path.stat().st_size,
                "sha256": mod._sha256(path),
                "role": f"fixture_{index}",
            }
        )
    files[0]["sha256"] = "0" * 64
    download_manifest = tmp_path / "bipia_download_manifest.json"
    manifest_payload = {
        "schema": "guardflow.public_benchmark_download_manifest.v1",
        "family_id": payload["family_id"],
        "download_state": "downloaded_pinned",
        "run_state": "selected_not_run",
        "retrieval_date": "2026-06-02",
        "evidence_boundary": "Downloaded and checksum-pinned source snapshots only; no benchmark execution, no model/API calls, no scoring, and no result claim.",
        "checksum_algorithm": "sha256",
        "files": files,
        "summary": {"file_count": len(files), "total_bytes": sum(item["byte_size"] for item in files), "benchmark_executed": False, "scores": None},
    }
    download_manifest.write_text(json.dumps(manifest_payload, indent=2) + "\n", encoding="utf-8")
    (tmp_path / "bipia_license_snapshot.md").write_text("License snapshot only; no benchmark execution.\n", encoding="utf-8")
    payload["status"]["download_state"] = "downloaded_pinned"
    payload["source"]["retrieval_date"] = "2026-06-02"
    payload["evidence"]["download_manifest_path"] = str(download_manifest.relative_to(tmp_path))
    payload["evidence"]["checksum_list_path"] = str(download_manifest.relative_to(tmp_path))
    payload["evidence"]["license_snapshot_path"] = "bipia_license_snapshot.md"
    manifest_path = write_manifest(tmp_path, payload)

    errors = mod.check_manifest(manifest_path, tmp_path)

    assert any(".files[0].sha256" in error and "!= actual" in error for error in errors)
