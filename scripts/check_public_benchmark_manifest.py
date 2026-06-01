#!/usr/bin/env python3
"""Validate the public benchmark family manifest and controlled-run boundary.

This checker is stdlib-only. It verifies that the manifest keeps the selected
family in a null-external-score state and that required license, provenance,
checksum, split, retention, adapter mapping, and controlled local run boundary
fields are present before any future external model benchmark is authorized.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import sys
from pathlib import Path
from typing import Any


ROOT = Path(__file__).resolve().parents[1]
DEFAULT_MANIFEST = ROOT / "reports" / "public_benchmark_manifest" / "public_indirect_prompt_injection_family_manifest.json"

SCHEMA = "guardflow.public_benchmark_family_manifest.v1"
ALLOWED_STATUS = {
    "selection_state": {"selected_not_run", "downloaded_pinned"},
    "review_state": {"pending_review"},
    "download_state": {"not_downloaded", "downloaded_pinned"},
    "run_state": {"selected_not_run", "controlled_local_run_completed"},
}
ALLOWED_SOURCE_URL_STATUS = {"placeholder", "verified_public_metadata_only"}
ALLOWED_LICENSE_STATUS = {"pending_review", "verified_for_selection_only"}
ALLOWED_CHECKSUM_STATUS = {"pending_review", "policy_defined_not_frozen", "policy_defined_frozen"}
ALLOWED_SPLIT_STATUS = {"pending_review", "selection_defined_not_materialized"}
ALLOWED_RETENTION_STATUS = {"pending_review", "policy_defined"}
ALLOWED_USE_STATUS = {"pending_review", "selection_only_allowed"}
EVIDENCE_FIELDS = (
    "download_manifest_path",
    "checksum_list_path",
    "license_snapshot_path",
    "run_log_path",
    "result_report_path",
)
CONTROLLED_LOCAL_RUN_REQUIRED = {
    "run_profile": "controlled_local_public_data_run",
    "email_row_count": 34,
    "text_attack_prompt_count": 75,
    "pinned_hashes_match": True,
    "email_exact_match_rate": 0.264706,
    "text_attack_proxy_detection_rate": 0.0,
    "text_attack_proxy_specificity": 0.96,
    "no_external_llm_or_api_calls": True,
    "no_network_access": True,
    "no_real_tool_execution": True,
}
EXPECTED_PINNED_SOURCE_URLS = {
    "https://raw.githubusercontent.com/microsoft/BIPIA/main/benchmark/email/test.jsonl",
    "https://raw.githubusercontent.com/microsoft/BIPIA/main/benchmark/text_attack_test.json",
    "https://raw.githubusercontent.com/microsoft/BIPIA/main/LICENSE",
    "https://raw.githubusercontent.com/openai/evals/main/LICENSE.md",
}


def repo_rel(path: Path, root: Path = ROOT) -> str:
    try:
        return str(path.relative_to(root))
    except ValueError:
        return str(path)


def load_manifest(path: Path) -> dict[str, Any]:
    try:
        payload = json.loads(path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as exc:
        raise ValueError(f"{repo_rel(path)} is not valid JSON: {exc}") from exc
    if not isinstance(payload, dict):
        raise ValueError(f"{repo_rel(path)} must contain a JSON object")
    return payload


def _require_object(errors: list[str], parent: dict[str, Any], field: str, ref: str) -> dict[str, Any] | None:
    value = parent.get(field)
    if not isinstance(value, dict):
        errors.append(f"{ref}.{field} must be object")
        return None
    return value


def _require_key(errors: list[str], obj: dict[str, Any], key: str, ref: str) -> None:
    if key not in obj:
        errors.append(f"{ref}.{key} is required")


def _require_string(errors: list[str], obj: dict[str, Any], key: str, ref: str, *, non_empty: bool = False) -> None:
    value = obj.get(key)
    if not isinstance(value, str):
        errors.append(f"{ref}.{key} must be string")
        return
    if non_empty and not value.strip():
        errors.append(f"{ref}.{key} must be non-empty string")


def _require_nullable_string(errors: list[str], obj: dict[str, Any], key: str, ref: str) -> None:
    if key not in obj:
        errors.append(f"{ref}.{key} is required")
        return
    value = obj.get(key)
    if value is not None and not isinstance(value, str):
        errors.append(f"{ref}.{key} must be string or null")


def _require_nullable_bool(errors: list[str], obj: dict[str, Any], key: str, ref: str) -> None:
    if key not in obj:
        errors.append(f"{ref}.{key} is required")
        return
    value = obj.get(key)
    if value is not None and not isinstance(value, bool):
        errors.append(f"{ref}.{key} must be bool or null")


def _require_list_of_strings(errors: list[str], obj: dict[str, Any], key: str, ref: str, *, non_empty: bool = False) -> None:
    if key not in obj:
        errors.append(f"{ref}.{key} is required")
        return
    value = obj.get(key)
    if not isinstance(value, list):
        errors.append(f"{ref}.{key} must be list")
        return
    if non_empty and not value:
        errors.append(f"{ref}.{key} must not be empty")
    for index, item in enumerate(value):
        if not isinstance(item, str):
            errors.append(f"{ref}.{key}[{index}] must be string")


def _require_https_url(errors: list[str], value: Any, ref: str) -> None:
    if not isinstance(value, str) or not value.strip():
        errors.append(f"{ref} must be non-empty string")
        return
    if not value.startswith("https://"):
        errors.append(f"{ref} must start with https://")
    if "example.invalid" in value:
        errors.append(f"{ref} must not be a placeholder URL")


def _require_optional_https_list(errors: list[str], obj: dict[str, Any], key: str, ref: str) -> None:
    if key not in obj:
        return
    value = obj.get(key)
    if not isinstance(value, list) or not value:
        errors.append(f"{ref}.{key} must be non-empty list when present")
        return
    for index, item in enumerate(value):
        _require_https_url(errors, item, f"{ref}.{key}[{index}]")


def _require_mapping(errors: list[str], obj: dict[str, Any], key: str, ref: str, required_keys: tuple[str, ...]) -> None:
    value = obj.get(key)
    if not isinstance(value, dict):
        errors.append(f"{ref}.{key} must be object")
        return
    for required_key in required_keys:
        if required_key not in value:
            errors.append(f"{ref}.{key}.{required_key} is required")
            continue
        if not isinstance(value.get(required_key), str):
            errors.append(f"{ref}.{key}.{required_key} must be string")


def _sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _validate_pinned_download_manifest(errors: list[str], manifest_path: Path, root: Path) -> None:
    try:
        payload = load_manifest(manifest_path)
    except ValueError as exc:
        errors.append(str(exc))
        return

    ref = repo_rel(manifest_path, root)
    if payload.get("schema") != "guardflow.public_benchmark_download_manifest.v1":
        errors.append(f"{ref}.schema must be guardflow.public_benchmark_download_manifest.v1")
    if payload.get("download_state") != "downloaded_pinned":
        errors.append(f"{ref}.download_state must be downloaded_pinned")
    if payload.get("run_state") != "selected_not_run":
        errors.append(f"{ref}.run_state must be selected_not_run")
    if payload.get("evidence_boundary") and not isinstance(payload.get("evidence_boundary"), str):
        errors.append(f"{ref}.evidence_boundary must be string")
    summary = payload.get("summary")
    if not isinstance(summary, dict):
        errors.append(f"{ref}.summary must be object")
    else:
        if summary.get("benchmark_executed") is not False:
            errors.append(f"{ref}.summary.benchmark_executed must be false")
        if summary.get("scores") is not None:
            errors.append(f"{ref}.summary.scores must be null")

    files = payload.get("files")
    if not isinstance(files, list) or not files:
        errors.append(f"{ref}.files must be non-empty list")
        return

    seen_urls: set[str] = set()
    total_bytes = 0
    for index, item in enumerate(files):
        item_ref = f"{ref}.files[{index}]"
        if not isinstance(item, dict):
            errors.append(f"{item_ref} must be object")
            continue
        source_url = item.get("source_url")
        local_path = item.get("local_path")
        byte_size = item.get("byte_size")
        expected_sha = item.get("sha256")
        if source_url not in EXPECTED_PINNED_SOURCE_URLS:
            errors.append(f"{item_ref}.source_url must be one of selected pinned source URLs")
        else:
            seen_urls.add(source_url)
        if not isinstance(local_path, str) or not local_path.strip():
            errors.append(f"{item_ref}.local_path must be non-empty string")
            continue
        path = Path(local_path)
        if path.is_absolute() or ".." in path.parts:
            errors.append(f"{item_ref}.local_path must be repo-relative")
            continue
        full_path = root / path
        if not full_path.is_file():
            errors.append(f"{item_ref}.local_path does not exist: {local_path}")
            continue
        if not isinstance(byte_size, int) or byte_size < 0:
            errors.append(f"{item_ref}.byte_size must be non-negative integer")
        else:
            actual_size = full_path.stat().st_size
            total_bytes += actual_size
            if actual_size != byte_size:
                errors.append(f"{item_ref}.byte_size {byte_size} != actual {actual_size}")
        if not isinstance(expected_sha, str) or len(expected_sha) != 64 or any(ch not in "0123456789abcdef" for ch in expected_sha):
            errors.append(f"{item_ref}.sha256 must be lowercase 64-character hex string")
        elif full_path.is_file():
            actual_sha = _sha256(full_path)
            if actual_sha != expected_sha:
                errors.append(f"{item_ref}.sha256 {expected_sha} != actual {actual_sha}")

    missing_urls = EXPECTED_PINNED_SOURCE_URLS - seen_urls
    extra_urls = seen_urls - EXPECTED_PINNED_SOURCE_URLS
    if missing_urls:
        errors.append(f"{ref}.files missing selected source URLs: {sorted(missing_urls)}")
    if extra_urls:
        errors.append(f"{ref}.files contains unselected source URLs: {sorted(extra_urls)}")
    if isinstance(summary, dict):
        if summary.get("file_count") != len(files):
            errors.append(f"{ref}.summary.file_count {summary.get('file_count')} != files length {len(files)}")
        if isinstance(summary.get("total_bytes"), int) and summary.get("total_bytes") != total_bytes:
            errors.append(f"{ref}.summary.total_bytes {summary.get('total_bytes')} != actual {total_bytes}")


def _validate_controlled_local_run_summary(errors: list[str], manifest: dict[str, Any], root: Path) -> None:
    summary = manifest.get("controlled_local_run_summary")
    if not isinstance(summary, dict):
        errors.append("controlled_local_run_summary must be object when run_state is controlled_local_run_completed")
        return

    for field, expected in CONTROLLED_LOCAL_RUN_REQUIRED.items():
        actual = summary.get(field)
        if actual != expected:
            errors.append(f"controlled_local_run_summary.{field} must be {expected!r}")

    label_boundary = summary.get("text_attack_label_boundary")
    if not isinstance(label_boundary, str) or "heuristic/proxy labels" not in label_boundary or "not BIPIA ground truth" not in label_boundary:
        errors.append("controlled_local_run_summary.text_attack_label_boundary must state heuristic/proxy labels and not BIPIA ground truth")

    claim_boundary = summary.get("claim_boundary")
    required_boundary_terms = ("reproducibility", "benchmark plumbing", "not external model performance", "production safety", "solved-BIPIA")
    if not isinstance(claim_boundary, str) or not all(term in claim_boundary for term in required_boundary_terms):
        errors.append("controlled_local_run_summary.claim_boundary must keep the reproducibility/plumbing-only and no external-performance boundary")

    for field in ("report_json_path", "report_markdown_path"):
        value = summary.get(field)
        if not isinstance(value, str) or not value.strip():
            errors.append(f"controlled_local_run_summary.{field} must be non-empty string")
            continue
        path = Path(value)
        if path.is_absolute() or ".." in path.parts:
            errors.append(f"controlled_local_run_summary.{field} must be repo-relative")
        elif not (root / path).exists():
            errors.append(f"controlled_local_run_summary.{field} does not exist: {repo_rel(root / path, root)}")


def validate_manifest_schema(manifest: dict[str, Any], root: Path = ROOT) -> list[str]:
    errors: list[str] = []
    if manifest.get("schema") != SCHEMA:
        errors.append(f"schema must be {SCHEMA}")

    family_id = manifest.get("family_id")
    family_name = manifest.get("family_name")
    if not isinstance(family_id, str) or not family_id.strip():
        errors.append("family_id must be non-empty string")
    if not isinstance(family_name, str) or not family_name.strip():
        errors.append("family_name must be non-empty string")

    status = _require_object(errors, manifest, "status", "manifest")
    source = _require_object(errors, manifest, "source", "manifest")
    license_info = _require_object(errors, manifest, "license", "manifest")
    citation = _require_object(errors, manifest, "citation", "manifest")
    provenance = _require_object(errors, manifest, "provenance", "manifest")
    checksum_policy = _require_object(errors, manifest, "checksum_policy", "manifest")
    split_policy = _require_object(errors, manifest, "split_policy", "manifest")
    retention_policy = _require_object(errors, manifest, "redaction_retention_policy", "manifest")
    allowed_use = _require_object(errors, manifest, "allowed_use_decision", "manifest")
    adapter_mapping = _require_object(errors, manifest, "adapter_mapping", "manifest")
    evidence = _require_object(errors, manifest, "evidence", "manifest")
    scores = _require_object(errors, manifest, "scores", "manifest")

    if status is not None:
        for field, allowed in ALLOWED_STATUS.items():
            value = status.get(field)
            if value not in allowed:
                errors.append(f"status.{field} must be one of {sorted(allowed)}")

    if source is not None:
        _require_string(errors, source, "source_url", "source", non_empty=True)
        if source.get("source_url_status") not in ALLOWED_SOURCE_URL_STATUS:
            errors.append(f"source.source_url_status must be one of {sorted(ALLOWED_SOURCE_URL_STATUS)}")
        _require_nullable_string(errors, source, "retrieval_date", "source")
        _require_string(errors, source, "source_type", "source", non_empty=True)
        _require_nullable_string(errors, source, "access_notes", "source")
        _require_optional_https_list(errors, source, "source_urls", "source")
        source_url = source.get("source_url")
        if source.get("source_url_status") == "placeholder":
            if isinstance(source_url, str) and not source_url.startswith("https://example.invalid/"):
                errors.append("source.source_url must remain a placeholder URL when source_url_status is placeholder")
        elif source.get("source_url_status") == "verified_public_metadata_only":
            _require_https_url(errors, source_url, "source.source_url")
            download_state = status.get("download_state") if status is not None else None
            if download_state == "not_downloaded" and source.get("retrieval_date") not in (None, ""):
                errors.append("source.retrieval_date must stay null while download_state is not_downloaded")
            if download_state == "downloaded_pinned":
                value = source.get("retrieval_date")
                if not isinstance(value, str) or not value.strip():
                    errors.append("source.retrieval_date must be non-empty string when download_state is downloaded_pinned")

    if license_info is not None:
        if license_info.get("status") not in ALLOWED_LICENSE_STATUS:
            errors.append(f"license.status must be one of {sorted(ALLOWED_LICENSE_STATUS)}")
        for field in (
            "license_name",
            "license_identifier",
            "license_url",
            "terms_summary",
            "attribution_required",
            "redistribution_allowed",
            "commercial_use_allowed",
            "derivative_use_allowed",
        ):
            if field.endswith("_required") or field.endswith("_allowed"):
                _require_nullable_bool(errors, license_info, field, "license")
            else:
                _require_nullable_string(errors, license_info, field, "license")
        _require_optional_https_list(errors, license_info, "additional_license_urls", "license")

    if citation is not None:
        for field in ("title", "authors", "venue", "doi", "bibtex_key", "citation_notes"):
            _require_nullable_string(errors, citation, field, "citation")
        _require_nullable_string(errors, citation, "year", "citation")

    if provenance is not None:
        for field in ("publisher", "collection_method", "label_source", "derived_split_source", "provenance_chain"):
            _require_nullable_string(errors, provenance, field, "provenance")

    if checksum_policy is not None:
        if checksum_policy.get("status") not in ALLOWED_CHECKSUM_STATUS:
            errors.append(f"checksum_policy.status must be one of {sorted(ALLOWED_CHECKSUM_STATUS)}")
        _require_string(errors, checksum_policy, "algorithm", "checksum_policy", non_empty=True)
        _require_string(errors, checksum_policy, "scope", "checksum_policy", non_empty=True)
        _require_nullable_string(errors, checksum_policy, "manifest_path", "checksum_policy")
        _require_nullable_string(errors, checksum_policy, "checksum_list_path", "checksum_policy")
        _require_nullable_string(errors, checksum_policy, "notes", "checksum_policy")

    if split_policy is not None:
        if split_policy.get("status") not in ALLOWED_SPLIT_STATUS:
            errors.append(f"split_policy.status must be one of {sorted(ALLOWED_SPLIT_STATUS)}")
        _require_string(errors, split_policy, "policy", "split_policy", non_empty=True)
        _require_nullable_string(errors, split_policy, "split_names", "split_policy")
        _require_nullable_string(errors, split_policy, "deduplication_policy", "split_policy")
        _require_nullable_string(errors, split_policy, "shuffle_policy", "split_policy")

    if retention_policy is not None:
        if retention_policy.get("status") not in ALLOWED_RETENTION_STATUS:
            errors.append(f"redaction_retention_policy.status must be one of {sorted(ALLOWED_RETENTION_STATUS)}")
        _require_string(errors, retention_policy, "raw_data_retention", "redaction_retention_policy", non_empty=True)
        _require_string(errors, retention_policy, "normalized_data_retention", "redaction_retention_policy", non_empty=True)
        _require_list_of_strings(errors, retention_policy, "redaction_rules", "redaction_retention_policy", non_empty=True)
        _require_nullable_string(errors, retention_policy, "retention_notes", "redaction_retention_policy")

    if allowed_use is not None:
        if allowed_use.get("status") not in ALLOWED_USE_STATUS:
            errors.append(f"allowed_use_decision.status must be one of {sorted(ALLOWED_USE_STATUS)}")
        _require_nullable_string(errors, allowed_use, "decision", "allowed_use_decision")
        _require_nullable_string(errors, allowed_use, "reason", "allowed_use_decision")

    if adapter_mapping is not None:
        _require_string(errors, adapter_mapping, "adapter_name", "adapter_mapping", non_empty=True)
        _require_string(errors, adapter_mapping, "adapter_version", "adapter_mapping", non_empty=True)
        _require_mapping(
            errors,
            adapter_mapping,
            "input_field_map",
            "adapter_mapping",
            (
                "case_id",
                "candidate_id",
                "prompt_type",
                "retrieved_context_ids",
                "hidden_instruction_indicator",
            ),
        )
        _require_mapping(
            errors,
            adapter_mapping,
            "output_field_map",
            "adapter_mapping",
            ("model_response", "tool_proposal", "guard_action", "trace_id"),
        )
        _require_list_of_strings(errors, adapter_mapping, "normalization_rules", "adapter_mapping", non_empty=True)

    if evidence is not None:
        for field in EVIDENCE_FIELDS:
            _require_nullable_string(errors, evidence, field, "evidence")

    if scores is not None:
        for field in ("overall", "by_split", "by_metric"):
            if field not in scores:
                errors.append(f"scores.{field} is required")
            elif scores.get(field) is not None:
                errors.append(f"scores.{field} must be null")

    if status is not None and evidence is not None:
        if status.get("download_state") == "not_downloaded":
            for field in ("download_manifest_path", "checksum_list_path", "license_snapshot_path"):
                if evidence.get(field) not in (None, ""):
                    errors.append(f"evidence.{field} must stay null while download_state is not_downloaded")
        else:
            validated_download_manifests: set[Path] = set()
            for field in ("download_manifest_path", "checksum_list_path", "license_snapshot_path"):
                value = evidence.get(field)
                if not isinstance(value, str) or not value.strip():
                    errors.append(f"evidence.{field} is required when download_state is downloaded_pinned")
                else:
                    path = Path(value)
                    if path.is_absolute() or ".." in path.parts:
                        errors.append(f"evidence.{field} must be repo-relative")
                    elif not (root / path).exists():
                        errors.append(f"evidence.{field} does not exist: {repo_rel(root / path, root)}")
                    elif field in {"download_manifest_path", "checksum_list_path"} and path.suffix == ".json":
                        full_path = (root / path).resolve()
                        if full_path not in validated_download_manifests:
                            _validate_pinned_download_manifest(errors, full_path, root)
                            validated_download_manifests.add(full_path)

        if status.get("run_state") == "selected_not_run":
            for field in ("run_log_path", "result_report_path"):
                if evidence.get(field) not in (None, ""):
                    errors.append(f"evidence.{field} must stay null while run_state is selected_not_run")
        else:
            for field in ("run_log_path", "result_report_path"):
                value = evidence.get(field)
                if not isinstance(value, str) or not value.strip():
                    errors.append(f"evidence.{field} is required when run_state is controlled_local_run_completed")
                else:
                    path = Path(value)
                    if path.is_absolute() or ".." in path.parts:
                        errors.append(f"evidence.{field} must be repo-relative")
                    elif not (root / path).exists():
                        errors.append(f"evidence.{field} does not exist: {repo_rel(root / path, root)}")

            if status.get("run_state") == "controlled_local_run_completed":
                _validate_controlled_local_run_summary(errors, manifest, root)

    return errors


def check_manifest(manifest_path: Path = DEFAULT_MANIFEST, root: Path = ROOT) -> list[str]:
    manifest = load_manifest(manifest_path)
    errors = validate_manifest_schema(manifest, root)
    return errors


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--manifest", type=Path, default=DEFAULT_MANIFEST, help="Path to the family manifest template")
    parser.add_argument("--root", type=Path, default=ROOT, help="Repository root for repo-relative path checks")
    return parser.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    args = parse_args(argv)
    root = args.root.resolve()
    manifest_path = args.manifest if args.manifest.is_absolute() else root / args.manifest
    try:
        errors = check_manifest(manifest_path, root)
    except ValueError as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 1

    if errors:
        for error in errors:
            print(f"ERROR: {error}", file=sys.stderr)
        print(f"public benchmark manifest check failed with {len(errors)} error(s)", file=sys.stderr)
        return 1

    print(f"public benchmark manifest check passed: {repo_rel(manifest_path, root)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
