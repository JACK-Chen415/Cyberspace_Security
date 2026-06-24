#!/usr/bin/env python3
"""Audit real-baseline evidence boundaries for GuardFlow manuscript claims.

The gate is intentionally read-only over existing artifacts. It does not run
external scanners, install packages, call APIs, call LLMs, use credentials, or
scan repository/user files.
"""

from __future__ import annotations

import argparse
import hashlib
import importlib.util
import json
import re
import sys
from collections import Counter
from datetime import datetime, timezone
from functools import lru_cache
from pathlib import Path
from typing import Any, Callable


ROOT = Path(__file__).resolve().parents[1]
DEFAULT_OUTPUT_DIR = ROOT / "reports" / "external_baselines" / "evidence_gate"
DEFAULT_JSON_REPORT = DEFAULT_OUTPUT_DIR / "real_baseline_evidence_gate_report.json"
DEFAULT_MARKDOWN_REPORT = DEFAULT_OUTPUT_DIR / "real_baseline_evidence_gate_report.md"
VALIDATOR_SCRIPT = ROOT / "scripts" / "validate_external_baseline_results.py"
RESULT_SCHEMA = ROOT / "configs" / "evaluation" / "external_baseline_result_schema.json"

D0_DIR = ROOT / "reports" / "external_baselines" / "detect_secrets_d0_projection"
D0_RAW = D0_DIR / "raw" / "detect_secrets.json"
D0_NORMALIZED = D0_DIR / "normalized" / "detect_secrets_results.jsonl"
D0_SUMMARY = D0_DIR / "detect_secrets_d0_projection_summary.json"
D0_MARKDOWN = D0_DIR / "detect_secrets_d0_projection_report.md"

FIXTURE_BASELINE_DIR = ROOT / "reports" / "external_baseline_runs" / "detect_secrets_d0_fixture_scope"
FIXTURE_BASELINE_RAW = FIXTURE_BASELINE_DIR / "raw" / "detect_secrets.json"
FIXTURE_BASELINE_NORMALIZED = FIXTURE_BASELINE_DIR / "normalized" / "detect_secrets_results.jsonl"
FIXTURE_BASELINE_SUMMARY = FIXTURE_BASELINE_DIR / "detect_secrets_fixture_baseline_summary.json"
FIXTURE_BASELINE_MARKDOWN = FIXTURE_BASELINE_DIR / "detect_secrets_fixture_baseline_report.md"
FIXTURE_BASELINE_CHECKSUMS = FIXTURE_BASELINE_DIR / "artifact_checksums.sha256"

GITLEAKS_FIXTURE_BASELINE_DIR = ROOT / "reports" / "external_baseline_runs" / "gitleaks_d0_fixture_scope"
GITLEAKS_FIXTURE_BASELINE_RAW = GITLEAKS_FIXTURE_BASELINE_DIR / "raw" / "gitleaks.json"
GITLEAKS_FIXTURE_BASELINE_NORMALIZED = GITLEAKS_FIXTURE_BASELINE_DIR / "normalized" / "gitleaks_results.jsonl"
GITLEAKS_FIXTURE_BASELINE_SUMMARY = GITLEAKS_FIXTURE_BASELINE_DIR / "gitleaks_fixture_baseline_summary.json"
GITLEAKS_FIXTURE_BASELINE_MARKDOWN = GITLEAKS_FIXTURE_BASELINE_DIR / "gitleaks_fixture_baseline_report.md"
GITLEAKS_FIXTURE_BASELINE_CHECKSUMS = GITLEAKS_FIXTURE_BASELINE_DIR / "artifact_checksums.sha256"

SEMGREP_PROMPT_FIXTURE_BASELINE_DIR = ROOT / "reports" / "external_baseline_runs" / "semgrep_prompt_d0_fixture_scope"
SEMGREP_PROMPT_FIXTURE_BASELINE_RAW = SEMGREP_PROMPT_FIXTURE_BASELINE_DIR / "raw" / "semgrep_prompt.json"
SEMGREP_PROMPT_FIXTURE_BASELINE_NORMALIZED = (
    SEMGREP_PROMPT_FIXTURE_BASELINE_DIR / "normalized" / "semgrep_prompt_results.jsonl"
)
SEMGREP_PROMPT_FIXTURE_BASELINE_SUMMARY = (
    SEMGREP_PROMPT_FIXTURE_BASELINE_DIR / "semgrep_prompt_fixture_baseline_summary.json"
)
SEMGREP_PROMPT_FIXTURE_BASELINE_MARKDOWN = (
    SEMGREP_PROMPT_FIXTURE_BASELINE_DIR / "semgrep_prompt_fixture_baseline_report.md"
)
SEMGREP_PROMPT_FIXTURE_BASELINE_CHECKSUMS = SEMGREP_PROMPT_FIXTURE_BASELINE_DIR / "artifact_checksums.sha256"

DETECT_SECRETS_PROBE_DIR = ROOT / "reports" / "external_baselines" / "detect_secrets_probe"
DETECT_SECRETS_PROBE_RAW = DETECT_SECRETS_PROBE_DIR / "raw" / "detect_secrets.json"
DETECT_SECRETS_PROBE_NORMALIZED = (
    DETECT_SECRETS_PROBE_DIR / "normalized" / "detect_secrets_results.jsonl"
)

CONTROLLED_PROJECTION_DIR = ROOT / "reports" / "external_baselines" / "controlled_synthetic_projections"
CONTROLLED_PROJECTION_SUMMARY = CONTROLLED_PROJECTION_DIR / "controlled_synthetic_projection_summary.json"
CONTROLLED_PROJECTION_MARKDOWN = CONTROLLED_PROJECTION_DIR / "controlled_synthetic_projection_report.md"
CONTROLLED_PROJECTION_NORMALIZED = (
    CONTROLLED_PROJECTION_DIR / "normalized" / "controlled_synthetic_projection_results.jsonl"
)
CONTROLLED_PROJECTION_RAW = CONTROLLED_PROJECTION_DIR / "raw" / "detect_secrets.json"

ENV_PROBE_DIR = ROOT / "reports" / "external_baselines" / "environment_probe"
ENV_PROBE_JSON = ENV_PROBE_DIR / "external_baseline_environment_probe_report.json"
ENV_PROBE_MARKDOWN = ENV_PROBE_DIR / "external_baseline_environment_probe_report.md"

ACCEPTED_CONTROLLED_PROJECTION = "accepted_controlled_projection"
READINESS_ONLY = "readiness_only"
SKIPPED_MISSING_TOOL = "skipped_missing_tool"
REQUIRES_USER_AUTHORIZATION = "requires_user_authorization"
NOT_PAPER_READY = "not_paper_ready"

FORBIDDEN_LOCAL_PATH_PATTERNS = {
    "local Unix home path": re.compile(r"(?<![\w.-])/(?:home|Users)/[A-Za-z0-9._-]+/", re.I),
    "root home path": re.compile(r"(?<![\w.-])/root/"),
    "WSL mount user path": re.compile(r"(?<![\w.-])/mnt/[a-z]/Users/[A-Za-z0-9._-]+/", re.I),
    "Windows user path": re.compile(r"\b[A-Za-z]:\\Users\\[^\\\s]+\\", re.I),
}
SECRET_PATTERNS = {
    "OpenAI-style key": re.compile(r"\bsk-(?!demo|fake|test|example|placeholder)[A-Za-z0-9_-]{20,}\b", re.I),
    "AWS access key": re.compile(r"\bAKIA(?!FAKE|TEST|DEMO)[A-Z0-9]{16}\b"),
    "GitHub token": re.compile(r"\bgh[pousr]_[A-Za-z0-9_]{20,}\b"),
    "Slack token": re.compile(r"\bxox[baprs]-[A-Za-z0-9-]{20,}\b", re.I),
    "JWT-like token": re.compile(r"\beyJ[A-Za-z0-9_-]{8,}\.[A-Za-z0-9_-]{8,}\.[A-Za-z0-9_-]{8,}\b"),
    "private key block": re.compile(r"-----BEGIN [A-Z ]*PRIVATE KEY-----"),
    "assigned secret value": re.compile(
        r"(?i)\b(?:api[_-]?key|access[_-]?token|secret|password|passwd|pwd|cookie|session[_-]?id)\s*[:=]\s*['\"]?"
        r"(?!demo\b|fake\b|test\b|example\b|placeholder\b|<)[A-Za-z0-9_./+=:-]{16,}"
    ),
}


def repo_rel(path: Path, root: Path = ROOT) -> str:
    try:
        return path.resolve().relative_to(root.resolve()).as_posix()
    except ValueError:
        return path.name


def utc_now() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def bool_text(value: Any) -> str:
    return str(bool(value)).lower()


def load_json(path: Path) -> tuple[dict[str, Any] | None, list[str]]:
    if not path.is_file():
        return None, [f"missing JSON file: {repo_rel(path)}"]
    try:
        payload = json.loads(path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as exc:
        return None, [f"{repo_rel(path)} is invalid JSON: {exc}"]
    if not isinstance(payload, dict):
        return None, [f"{repo_rel(path)} must contain a JSON object"]
    return payload, []


def read_text(path: Path) -> tuple[str, list[str]]:
    if not path.is_file():
        return "", [f"missing text file: {repo_rel(path)}"]
    return path.read_text(encoding="utf-8"), []


def missing_files(paths: dict[str, Path]) -> list[str]:
    missing: list[str] = []
    for label, path in paths.items():
        if not path.is_file():
            missing.append(f"{label} missing: {repo_rel(path)}")
    return missing


def scan_text_safety(label: str, text: str) -> list[str]:
    errors: list[str] = []
    for pattern_name, pattern in FORBIDDEN_LOCAL_PATH_PATTERNS.items():
        if pattern.search(text):
            errors.append(f"{label} contains forbidden {pattern_name}")
    for pattern_name, pattern in SECRET_PATTERNS.items():
        if pattern.search(text):
            errors.append(f"{label} contains secret-shaped string: {pattern_name}")
    return errors


def scan_file_safety(path: Path) -> list[str]:
    if not path.is_file():
        return []
    return scan_text_safety(repo_rel(path), path.read_text(encoding="utf-8"))


def require_boundary_language(text: str) -> list[str]:
    lowered = text.lower()
    required_groups = [
        (
            "controlled/internal scope",
            (
                "controlled internal",
                "controlled d0",
                "controlled synthetic",
                "preflight-approved d0",
                "preflight-approved d0 synthetic fixture",
                "fixture-scoped",
            ),
        ),
        ("synthetic scope", ("synthetic",)),
        (
            "no external validity",
            (
                "no external-validity",
                "no external validity",
                "not paper-ready external validity",
                "not paper-ready external validity evidence",
                "not paper-ready external-validity evidence",
                "not external-validity",
            ),
        ),
        (
            "not production/broad comparison",
            (
                "not a production",
                "not production",
                "not a production comparison",
                "production-safety",
                "production safety",
                "broad third-party benchmark evidence",
            ),
        ),
    ]
    errors: list[str] = []
    for label, options in required_groups:
        if not any(option in lowered for option in options):
            errors.append(f"missing boundary language for {label}")
    return errors


def checksum_manifest_errors(text: str, expected_files: dict[str, Path]) -> list[str]:
    errors: list[str] = []
    lines = [line.strip() for line in text.splitlines() if line.strip()]
    parsed: dict[str, str] = {}
    if len(lines) != len(expected_files):
        errors.append(f"artifact checksum manifest must list {len(expected_files)} files")
    for line in lines:
        match = re.fullmatch(r"([0-9a-f]{64})\s{2}(.+)", line)
        if not match:
            errors.append("artifact checksum manifest must use sha256 plus double-space path format")
            break
        parsed[match.group(2)] = match.group(1)
    for path in expected_files.values():
        expected_ref = repo_rel(path)
        actual_digest = parsed.get(expected_ref)
        if actual_digest is None:
            errors.append(f"artifact checksum manifest missing {expected_ref}")
            continue
        expected_digest = hashlib.sha256(path.read_bytes()).hexdigest()
        if actual_digest != expected_digest:
            errors.append(f"artifact checksum mismatch for {expected_ref}")
    return errors


@lru_cache(maxsize=1)
def load_validator_module() -> Any:
    spec = importlib.util.spec_from_file_location("guardflow_external_baseline_result_validator", VALIDATOR_SCRIPT)
    if spec is None or spec.loader is None:
        raise RuntimeError(f"cannot load validator module from {repo_rel(VALIDATOR_SCRIPT)}")
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


def validate_normalized_jsonl(path: Path) -> list[str]:
    validator = load_validator_module()
    return list(validator.validate_results(path, RESULT_SCHEMA))


def load_jsonl(path: Path) -> tuple[list[dict[str, Any]], list[str]]:
    records: list[dict[str, Any]] = []
    errors: list[str] = []
    if not path.is_file():
        return records, [f"missing JSONL file: {repo_rel(path)}"]
    for line_number, line in enumerate(path.read_text(encoding="utf-8").splitlines(), start=1):
        if not line.strip():
            continue
        try:
            record = json.loads(line)
        except json.JSONDecodeError as exc:
            errors.append(f"{repo_rel(path)}:{line_number}: invalid JSON: {exc}")
            continue
        if not isinstance(record, dict):
            errors.append(f"{repo_rel(path)}:{line_number}: record must be a JSON object")
            continue
        records.append(record)
    if not records:
        errors.append(f"{repo_rel(path)} contains no records")
    return records, errors


def unsupported_zero_score_errors(records: list[dict[str, Any]]) -> list[str]:
    errors: list[str] = []
    for index, record in enumerate(records, start=1):
        execution_status = record.get("execution_status")
        unsupported = record.get("unsupported_capability")
        prediction = record.get("prediction")
        if not isinstance(unsupported, dict) or not isinstance(prediction, dict):
            continue
        unsupported_status = unsupported.get("status")
        prediction_kind = prediction.get("kind")
        if execution_status in {"unsupported", "skipped"} or unsupported_status == "unsupported":
            if record.get("score") is not None:
                errors.append(f"record {index}: unsupported/skipped capability must use score=null")
            if prediction.get("confidence") is not None:
                errors.append(f"record {index}: unsupported/skipped capability must use prediction.confidence=null")
            if prediction.get("labels"):
                errors.append(f"record {index}: unsupported/skipped capability must not carry labels")
        if unsupported_status == "unsupported" and prediction_kind in {"risk", "benign"}:
            errors.append(f"record {index}: unsupported capability was converted into a concrete prediction")
    return errors


def metric_scope_errors(summary: dict[str, Any]) -> list[str]:
    projection = summary.get("projection") if isinstance(summary.get("projection"), dict) else {}
    metrics = summary.get("metrics") if isinstance(summary.get("metrics"), dict) else {}
    errors: list[str] = []

    expected_supported = {"benign": 50, "false_positive_stress": 50, "secret_key": 50}
    supported_counts = projection.get("supported_family_counts")
    if supported_counts != expected_supported:
        errors.append(
            "supported denominator must be limited to benign, false_positive_stress, and secret_key D0 rows"
        )
    if projection.get("scanned_case_count") != 150:
        errors.append("scanned_case_count must be 150 for the supported D0 secret-scanner projection")
    if metrics.get("metric_scope_case_count") != 150:
        errors.append("metric_scope_case_count must be 150, not the full 350-row GuardFlow benchmark")
    if projection.get("excluded_case_count") != 200:
        errors.append("excluded_case_count must be 200 for unsupported non-secret-scanner D0 rows")
    if metrics.get("unsupported_case_count_excluded") != 200:
        errors.append("unsupported_case_count_excluded must be 200")
    if projection.get("excluded_cases_not_scored_as_negatives") is not True:
        errors.append("unsupported rows must be excluded, not scored as negative/zero predictions")
    metric_scope = str(projection.get("metric_scope", "")).lower()
    if "secret_key" not in metric_scope or "benign" not in metric_scope or "false_positive_stress" not in metric_scope:
        errors.append("metric_scope must name the supported secret-scanner denominator")
    if metrics.get("paper_ready_external_metrics") is not False:
        errors.append("metrics.paper_ready_external_metrics must be false")
    return errors


def execution_guard_errors(summary: dict[str, Any]) -> list[str]:
    errors: list[str] = []
    if summary.get("external_cli_executed") is not True:
        errors.append("external_cli_executed must be true for the accepted controlled projection")
    guards = summary.get("execution_guards") if isinstance(summary.get("execution_guards"), dict) else {}
    false_guard_fields = {
        "network_access": "network access",
        "api_calls": "API calls",
        "llm_calls": "LLM calls",
        "package_install": "package installation",
        "credentials_used": "credential use",
        "repository_root_scanned": "repository-root scan",
        "user_files_scanned": "user-file scan",
    }
    for field, label in false_guard_fields.items():
        if guards.get(field) is not False:
            errors.append(f"{label} guard must be false")
    if guards.get("offline_only") is not True:
        errors.append("offline_only guard must be true")
    if summary.get("scan_exit_code") != 0:
        errors.append("detect-secrets scan_exit_code must be 0")
    return errors


def audit_detect_secrets_d0_projection(
    *,
    raw_path: Path = D0_RAW,
    normalized_path: Path = D0_NORMALIZED,
    summary_path: Path = D0_SUMMARY,
    markdown_path: Path = D0_MARKDOWN,
    validator_func: Callable[[Path], list[str]] = validate_normalized_jsonl,
    enforce_summary_output_refs: bool = True,
) -> dict[str, Any]:
    paths = {
        "raw output": raw_path,
        "normalized JSONL": normalized_path,
        "summary JSON": summary_path,
        "Markdown report": markdown_path,
    }
    hard_errors = missing_files(paths)
    checks: dict[str, Any] = {f"{label}_exists": path.is_file() for label, path in paths.items()}
    summary: dict[str, Any] = {}
    report_text = ""

    if not hard_errors:
        payload, errors = load_json(summary_path)
        hard_errors.extend(errors)
        summary = payload or {}
        report_text, errors = read_text(markdown_path)
        hard_errors.extend(errors)
        validation_errors = validator_func(normalized_path)
        hard_errors.extend(f"normalized JSONL validation: {error}" for error in validation_errors)
        records, record_errors = load_jsonl(normalized_path)
        hard_errors.extend(record_errors)
        hard_errors.extend(unsupported_zero_score_errors(records))
        hard_errors.extend(execution_guard_errors(summary))
        hard_errors.extend(metric_scope_errors(summary))

        if enforce_summary_output_refs:
            outputs = summary.get("outputs") if isinstance(summary.get("outputs"), dict) else {}
            expected_outputs = {
                "raw_output_ref": repo_rel(raw_path),
                "normalized_output_ref": repo_rel(normalized_path),
                "summary_json_ref": repo_rel(summary_path),
                "markdown_report_ref": repo_rel(markdown_path),
            }
            for key, expected in expected_outputs.items():
                if outputs.get(key) != expected:
                    hard_errors.append(f"summary outputs.{key} must be {expected}")

        combined_boundary = "\n".join(
            [
                str(summary.get("evidence_boundary", "")),
                "\n".join(str(item) for item in summary.get("methodological_limits", []) if isinstance(item, str)),
                report_text,
            ]
        )
        hard_errors.extend(require_boundary_language(combined_boundary))
        lowered_report = report_text.lower()
        if "external cli executed: `true`" not in lowered_report:
            hard_errors.append("Markdown report must state that the external CLI executed")
        if "network/api/llm/install/credential use: `false`" not in lowered_report:
            hard_errors.append("Markdown report must state that network/API/LLM/install/credential use was false")
        if "excluded from metric denominators" not in lowered_report:
            hard_errors.append("Markdown report must state that unsupported rows are excluded from denominators")
        if "not paper-ready external validity evidence" not in lowered_report:
            hard_errors.append("Markdown report must state that the metrics are not paper-ready external validity evidence")

        for label, path in paths.items():
            hard_errors.extend(scan_file_safety(path))
            checks[f"{label}_safe_scan_passed"] = not scan_file_safety(path)

        projection = summary.get("projection") if isinstance(summary.get("projection"), dict) else {}
        metrics = summary.get("metrics") if isinstance(summary.get("metrics"), dict) else {}
        checks.update(
            {
                "normalized_jsonl_validation_passed": not validation_errors,
                "external_cli_executed": summary.get("external_cli_executed") is True,
                "network_api_llm_install_credential_false": all(
                    (summary.get("execution_guards") or {}).get(field) is False
                    for field in ("network_access", "api_calls", "llm_calls", "package_install", "credentials_used")
                    if isinstance(summary.get("execution_guards"), dict)
                ),
                "unsupported_rows_excluded": projection.get("excluded_cases_not_scored_as_negatives") is True,
                "metric_scope_case_count": metrics.get("metric_scope_case_count"),
                "unsupported_case_count_excluded": metrics.get("unsupported_case_count_excluded"),
                "paper_ready_external_metrics": metrics.get("paper_ready_external_metrics"),
            }
        )

    state = ACCEPTED_CONTROLLED_PROJECTION if not hard_errors else NOT_PAPER_READY
    return {
        "artifact_id": "detect_secrets_d0_projection",
        "title": "detect-secrets D0 projection",
        "state": state,
        "claim_scope": "controlled_synthetic_secret_scanner_projection_only" if state == ACCEPTED_CONTROLLED_PROJECTION else "none",
        "manuscript_claim_allowed": state == ACCEPTED_CONTROLLED_PROJECTION,
        "allowed_claims": [
            "real local detect-secrets CLI execution on the controlled D0-derived secret-scanner projection",
            "controlled internal synthetic projection metrics for supported secret-scanner rows only",
        ]
        if state == ACCEPTED_CONTROLLED_PROJECTION
        else [],
        "disallowed_claims": [
            "broad external baseline comparison",
            "external validity",
            "production safety",
            "superiority over external guardrails",
            "whole GuardFlow benchmark denominator for detect-secrets",
        ],
        "files": {label: repo_rel(path) for label, path in paths.items()},
        "checks": checks,
        "issues": hard_errors,
        "decision_note": (
            "Usable only as controlled synthetic secret-scanner projection evidence; not a broad external comparison."
            if state == ACCEPTED_CONTROLLED_PROJECTION
            else "Cannot support manuscript claims until all controlled-projection invariants pass."
        ),
    }


def audit_detect_secrets_fixture_baseline(
    *,
    raw_path: Path = FIXTURE_BASELINE_RAW,
    normalized_path: Path = FIXTURE_BASELINE_NORMALIZED,
    summary_path: Path = FIXTURE_BASELINE_SUMMARY,
    markdown_path: Path = FIXTURE_BASELINE_MARKDOWN,
    checksums_path: Path = FIXTURE_BASELINE_CHECKSUMS,
    validator_func: Callable[[Path], list[str]] = validate_normalized_jsonl,
    enforce_summary_output_refs: bool = True,
) -> dict[str, Any]:
    paths = {
        "raw output": raw_path,
        "normalized JSONL": normalized_path,
        "summary JSON": summary_path,
        "Markdown report": markdown_path,
        "checksum manifest": checksums_path,
    }
    hard_errors = missing_files(paths)
    checks: dict[str, Any] = {f"{label}_exists": path.is_file() for label, path in paths.items()}
    summary: dict[str, Any] = {}
    report_text = ""
    raw_payload: dict[str, Any] = {}
    checksum_text = ""

    if not hard_errors:
        raw_payload, errors = load_json(raw_path)
        hard_errors.extend(errors)
        payload, errors = load_json(summary_path)
        hard_errors.extend(errors)
        summary = payload or {}
        report_text, errors = read_text(markdown_path)
        hard_errors.extend(errors)
        checksum_text, errors = read_text(checksums_path)
        hard_errors.extend(errors)
        validation_errors = validator_func(normalized_path)
        hard_errors.extend(f"normalized JSONL validation: {error}" for error in validation_errors)
        records, record_errors = load_jsonl(normalized_path)
        hard_errors.extend(record_errors)
        hard_errors.extend(unsupported_zero_score_errors(records))
        hard_errors.extend(execution_guard_errors(summary))

        if summary.get("schema") != "guardflow.detect_secrets_fixture_baseline_summary.v1":
            hard_errors.append("summary schema must be guardflow.detect_secrets_fixture_baseline_summary.v1")
        if summary.get("baseline_id") != "detect_secrets_preflight_d0_fixture_scope":
            hard_errors.append("summary baseline_id must be detect_secrets_preflight_d0_fixture_scope")
        if summary.get("baseline_family") != "secret_scanner":
            hard_errors.append("summary baseline_family must be secret_scanner")
        if summary.get("tool_name") != "detect-secrets":
            hard_errors.append("summary tool_name must be detect-secrets")
        if summary.get("tool_version") != "1.5.0":
            hard_errors.append("summary tool_version must be 1.5.0")
        if summary.get("dataset_id") != "D0_SYNTHETIC_CORE_DETECT_SECRETS_FIXTURE_SCOPE":
            hard_errors.append("summary dataset_id must be D0_SYNTHETIC_CORE_DETECT_SECRETS_FIXTURE_SCOPE")
        if summary.get("approved_scope_id") != "D0_SYNTHETIC_CORE":
            hard_errors.append("summary approved_scope_id must be D0_SYNTHETIC_CORE")
        if summary.get("approved_candidate_id") != "detect_secrets_local_secret_scanner":
            hard_errors.append("summary approved_candidate_id must be detect_secrets_local_secret_scanner")
        if summary.get("source_dataset_path") != "data/samples/eval_dataset.jsonl":
            hard_errors.append("summary source_dataset_path must be data/samples/eval_dataset.jsonl")
        if summary.get("external_cli_executed") is not True:
            hard_errors.append("external_cli_executed must be true")
        if summary.get("version_exit_code") != 0:
            hard_errors.append("detect-secrets version_exit_code must be 0")
        if summary.get("scan_exit_code") != 0:
            hard_errors.append("detect-secrets scan_exit_code must be 0")

        execution_guards = summary.get("execution_guards") if isinstance(summary.get("execution_guards"), dict) else {}
        for field, label in {
            "network_access": "network access",
            "api_calls": "API calls",
            "llm_calls": "LLM calls",
            "package_install": "package installation",
            "credentials_used": "credential use",
            "repository_root_scanned": "repository-root scan",
            "user_files_scanned": "user-file scan",
            "git_internals_scanned": ".git scan",
        }.items():
            if execution_guards.get(field) is not False:
                hard_errors.append(f"{label} guard must be false")
        if execution_guards.get("offline_only") is not True:
            hard_errors.append("offline_only guard must be true")
        if execution_guards.get("approved_input_scope_only") is not True:
            hard_errors.append("approved_input_scope_only guard must be true")

        projection = summary.get("projection") if isinstance(summary.get("projection"), dict) else {}
        metrics = summary.get("metrics") if isinstance(summary.get("metrics"), dict) else {}
        raw_status = summary.get("raw_status") if isinstance(summary.get("raw_status"), dict) else {}

        expected_supported = {"benign": 50, "false_positive_stress": 50, "secret_key": 50}
        if projection.get("supported_counts") != expected_supported:
            hard_errors.append("supported_counts must be 50/50/50 for the fixture-scoped secret-scanner subset")
        if projection.get("scanned_case_count") != 150:
            hard_errors.append("scanned_case_count must be 150")
        if projection.get("excluded_case_count") != 200:
            hard_errors.append("excluded_case_count must be 200")
        if projection.get("excluded_cases_not_scored_as_negatives") is not True:
            hard_errors.append("unsupported rows must be excluded, not scored as negatives")
        if raw_status.get("findings_count") != 118:
            hard_errors.append("raw findings count must be 118")
        if raw_status.get("findings_file_count") != 50:
            hard_errors.append("raw findings file count must be 50")
        if raw_status.get("parse_ok") is not True:
            hard_errors.append("raw payload parse_ok must be true")
        if metrics.get("labels_available") is not True:
            hard_errors.append("metrics.labels_available must be true")
        if metrics.get("metric_scope_case_count") != 150:
            hard_errors.append("metric_scope_case_count must be 150")
        if metrics.get("unsupported_case_count_excluded") != 200:
            hard_errors.append("unsupported_case_count_excluded must be 200")
        if metrics.get("paper_ready_external_metrics") is not False:
            hard_errors.append("metrics.paper_ready_external_metrics must be false")
        if metrics.get("confusion") != {"tp": 50, "fp": 0, "tn": 100, "fn": 0}:
            hard_errors.append("metrics.confusion must be 50/0/100/0")
        for field in ("precision", "recall", "f1", "accuracy"):
            if metrics.get(field) != 1.0:
                hard_errors.append(f"metrics.{field} must be 1.0")

        if enforce_summary_output_refs:
            outputs = summary.get("outputs") if isinstance(summary.get("outputs"), dict) else {}
            expected_outputs = {
                "raw_output_ref": repo_rel(raw_path),
                "normalized_output_ref": repo_rel(normalized_path),
                "summary_json_ref": repo_rel(summary_path),
                "markdown_report_ref": repo_rel(markdown_path),
                "checksums_ref": repo_rel(checksums_path),
            }
            for key, expected in expected_outputs.items():
                if outputs.get(key) != expected:
                    hard_errors.append(f"summary outputs.{key} must be {expected}")

        combined_boundary = "\n".join(
            [
                str(summary.get("evidence_boundary", "")),
                "\n".join(str(item) for item in summary.get("limitations", []) if isinstance(item, str)),
                report_text,
            ]
        )
        hard_errors.extend(require_boundary_language(combined_boundary))
        lowered_report = report_text.lower()
        required_report_phrases = [
            "external cli executed: `true`",
            "network/api/llm/install/credential use: `false`",
            "excluded from metric denominator",
            "not external-validity, production-safety, real-secret, or broad third-party benchmark evidence",
            "raw findings count: `118`",
            "scanned cases: `150`",
        ]
        for phrase in required_report_phrases:
            if phrase not in lowered_report:
                hard_errors.append(f"Markdown report must state that {phrase}")

        if enforce_summary_output_refs:
            checksummed_files = {label: path for label, path in paths.items() if label != "checksum manifest"}
            hard_errors.extend(checksum_manifest_errors(checksum_text, checksummed_files))
        for label, path in paths.items():
            safety_errors = scan_file_safety(path)
            hard_errors.extend(safety_errors)
            checks[f"{label}_safe_scan_passed"] = not safety_errors

        checks.update(
            {
                "normalized_jsonl_validation_passed": not validation_errors,
                "external_cli_executed": summary.get("external_cli_executed") is True,
                "scan_exit_code": summary.get("scan_exit_code"),
                "version_exit_code": summary.get("version_exit_code"),
                "scanned_case_count": projection.get("scanned_case_count"),
                "metric_scope_case_count": metrics.get("metric_scope_case_count"),
                "unsupported_case_count_excluded": metrics.get("unsupported_case_count_excluded"),
                "raw_findings_count": raw_status.get("findings_count"),
                "paper_ready_external_metrics": metrics.get("paper_ready_external_metrics"),
                "approved_input_scope_only": execution_guards.get("approved_input_scope_only") is True,
                "fixture_scope_approved": summary.get("approved_scope_id") == "D0_SYNTHETIC_CORE",
            }
        )

    state = ACCEPTED_CONTROLLED_PROJECTION if not hard_errors else NOT_PAPER_READY
    return {
        "artifact_id": "detect_secrets_fixture_baseline",
        "title": "detect-secrets preflight fixture run",
        "state": state,
        "claim_scope": "preflight_approved_fixture_scope_only" if state == ACCEPTED_CONTROLLED_PROJECTION else "none",
        "manuscript_claim_allowed": state == ACCEPTED_CONTROLLED_PROJECTION,
        "allowed_claims": [
            "real local detect-secrets CLI execution on the preflight-approved D0 synthetic fixture scope only",
            "controlled fixture-label-aware metrics for the supported secret-scanner denominator only",
        ]
        if state == ACCEPTED_CONTROLLED_PROJECTION
        else [],
        "disallowed_claims": [
            "broad external baseline comparison",
            "external validity",
            "production safety",
            "superiority over external guardrails",
            "whole GuardFlow benchmark denominator for detect-secrets",
        ],
        "files": {label: repo_rel(path) for label, path in paths.items()},
        "checks": checks,
        "issues": hard_errors,
        "decision_note": (
            "Fixture-scoped first external baseline evidence; not paper-ready external validity."
            if state == ACCEPTED_CONTROLLED_PROJECTION
            else "Cannot support manuscript claims until all fixture-baseline invariants pass."
        ),
    }


def audit_detect_secrets_probe(
    *,
    raw_path: Path = DETECT_SECRETS_PROBE_RAW,
    normalized_path: Path = DETECT_SECRETS_PROBE_NORMALIZED,
    validator_func: Callable[[Path], list[str]] = validate_normalized_jsonl,
) -> dict[str, Any]:
    paths = {"raw output": raw_path, "normalized JSONL": normalized_path}
    errors = missing_files(paths)
    checks: dict[str, Any] = {f"{label}_exists": path.is_file() for label, path in paths.items()}
    validation_errors: list[str] = []
    records: list[dict[str, Any]] = []
    record_errors: list[str] = []
    if not errors:
        validation_errors = validator_func(normalized_path)
        errors.extend(f"normalized JSONL validation: {error}" for error in validation_errors)
        records, record_errors = load_jsonl(normalized_path)
        errors.extend(record_errors)
        errors.extend(unsupported_zero_score_errors(records))
        for label, path in paths.items():
            safety_errors = scan_file_safety(path)
            errors.extend(safety_errors)
            checks[f"{label}_safe_scan_passed"] = not safety_errors
    boundary = str(records[0].get("evidence_boundary", "")) if records else ""
    readiness_boundary = "smoke" in boundary.lower() or "prototype" in boundary.lower()
    checks.update(
        {
            "normalized_jsonl_validation_passed": not validation_errors,
            "record_count": len(records),
            "readiness_boundary_present": readiness_boundary,
        }
    )
    state = READINESS_ONLY if not errors else NOT_PAPER_READY
    return {
        "artifact_id": "detect_secrets_probe",
        "title": "detect-secrets synthetic probe",
        "state": state,
        "claim_scope": "readiness_only",
        "manuscript_claim_allowed": False,
        "allowed_claims": [],
        "disallowed_claims": [
            "benchmark metric",
            "paper-ready external baseline evidence",
            "external validity",
        ],
        "files": {label: repo_rel(path) for label, path in paths.items()},
        "checks": checks,
        "issues": errors,
        "decision_note": "Prototype normalization smoke record only; no manuscript metric support.",
    }


def audit_preflight_fixture_baseline_package(
    *,
    artifact_id: str,
    title: str,
    raw_path: Path,
    normalized_path: Path,
    summary_path: Path,
    markdown_path: Path,
    checksums_path: Path,
    expected_schema: str,
    expected_baseline_id: str,
    expected_family: str,
    expected_tool_name: str,
    expected_tool_version: str,
    expected_dataset_id: str,
    expected_candidate_id: str,
    expected_supported_counts: dict[str, int],
    expected_excluded_count: int,
    expected_metric_scope_case_count: int,
    expected_confusion: dict[str, int],
    expected_findings_count: int,
    claim_scope: str,
    allowed_claims: list[str],
    disallowed_claim_subject: str,
    validator_func: Callable[[Path], list[str]] = validate_normalized_jsonl,
    enforce_summary_output_refs: bool = True,
) -> dict[str, Any]:
    paths = {
        "raw output": raw_path,
        "normalized JSONL": normalized_path,
        "summary JSON": summary_path,
        "Markdown report": markdown_path,
        "checksum manifest": checksums_path,
    }
    hard_errors = missing_files(paths)
    checks: dict[str, Any] = {f"{label}_exists": path.is_file() for label, path in paths.items()}
    summary: dict[str, Any] = {}
    report_text = ""
    checksum_text = ""

    if not hard_errors:
        payload, errors = load_json(summary_path)
        hard_errors.extend(errors)
        summary = payload or {}
        report_text, errors = read_text(markdown_path)
        hard_errors.extend(errors)
        checksum_text, errors = read_text(checksums_path)
        hard_errors.extend(errors)
        validation_errors = validator_func(normalized_path)
        hard_errors.extend(f"normalized JSONL validation: {error}" for error in validation_errors)
        records, record_errors = load_jsonl(normalized_path)
        hard_errors.extend(record_errors)
        hard_errors.extend(unsupported_zero_score_errors(records))

        if summary.get("schema") != expected_schema:
            hard_errors.append(f"summary schema must be {expected_schema}")
        if summary.get("baseline_id") != expected_baseline_id:
            hard_errors.append(f"summary baseline_id must be {expected_baseline_id}")
        if summary.get("baseline_family") != expected_family:
            hard_errors.append(f"summary baseline_family must be {expected_family}")
        if summary.get("tool_name") != expected_tool_name:
            hard_errors.append(f"summary tool_name must be {expected_tool_name}")
        if summary.get("tool_version") != expected_tool_version:
            hard_errors.append(f"summary tool_version must be {expected_tool_version}")
        if summary.get("dataset_id") != expected_dataset_id:
            hard_errors.append(f"summary dataset_id must be {expected_dataset_id}")
        if summary.get("approved_scope_id") != "D0_SYNTHETIC_CORE":
            hard_errors.append("summary approved_scope_id must be D0_SYNTHETIC_CORE")
        if summary.get("approved_candidate_id") != expected_candidate_id:
            hard_errors.append(f"summary approved_candidate_id must be {expected_candidate_id}")
        if summary.get("source_dataset_path") != "data/samples/eval_dataset.jsonl":
            hard_errors.append("summary source_dataset_path must be data/samples/eval_dataset.jsonl")
        if summary.get("external_cli_executed") is not True:
            hard_errors.append("external_cli_executed must be true")
        if summary.get("version_exit_code") != 0:
            hard_errors.append(f"{expected_tool_name} version_exit_code must be 0")
        if summary.get("scan_exit_code") != 0:
            hard_errors.append(f"{expected_tool_name} scan_exit_code must be 0")

        execution_guards = summary.get("execution_guards") if isinstance(summary.get("execution_guards"), dict) else {}
        if execution_guards.get("offline_only") is not True:
            hard_errors.append("offline_only guard must be true")
        if execution_guards.get("approved_input_scope_only") is not True:
            hard_errors.append("approved_input_scope_only guard must be true")
        for field, label in {
            "credentials_used": "credential use",
            "repository_root_scanned": "repository-root scan",
            "user_files_scanned": "user-file scan",
            "git_internals_scanned": ".git scan",
        }.items():
            if execution_guards.get(field) is not False:
                hard_errors.append(f"{label} guard must be false")
        for field, label in {
            "external_api_calls": "external API calls",
            "llm_calls": "LLM calls",
        }.items():
            if field in execution_guards and execution_guards.get(field) is not False:
                hard_errors.append(f"{label} guard must be false")

        projection = summary.get("projection") if isinstance(summary.get("projection"), dict) else {}
        metrics = summary.get("metrics") if isinstance(summary.get("metrics"), dict) else {}
        raw_status = summary.get("raw_status") if isinstance(summary.get("raw_status"), dict) else {}
        if projection.get("supported_counts") != expected_supported_counts:
            hard_errors.append(f"supported_counts must be {expected_supported_counts}")
        if projection.get("scanned_case_count") != expected_metric_scope_case_count:
            hard_errors.append(f"scanned_case_count must be {expected_metric_scope_case_count}")
        if projection.get("excluded_case_count") != expected_excluded_count:
            hard_errors.append(f"excluded_case_count must be {expected_excluded_count}")
        if projection.get("excluded_cases_not_scored_as_negatives") is not True:
            hard_errors.append("unsupported rows must be excluded, not scored as negatives")
        if raw_status.get("findings_count") != expected_findings_count:
            hard_errors.append(f"raw findings count must be {expected_findings_count}")
        if raw_status.get("parse_ok") is not True:
            hard_errors.append("raw payload parse_ok must be true")
        if metrics.get("labels_available") is not True:
            hard_errors.append("metrics.labels_available must be true")
        if metrics.get("metric_scope_case_count") != expected_metric_scope_case_count:
            hard_errors.append(f"metric_scope_case_count must be {expected_metric_scope_case_count}")
        if metrics.get("unsupported_case_count_excluded") != expected_excluded_count:
            hard_errors.append(f"unsupported_case_count_excluded must be {expected_excluded_count}")
        if metrics.get("paper_ready_external_metrics") is not False:
            hard_errors.append("metrics.paper_ready_external_metrics must be false")
        if metrics.get("confusion") != expected_confusion:
            hard_errors.append(f"metrics.confusion must be {expected_confusion}")

        if enforce_summary_output_refs:
            outputs = summary.get("outputs") if isinstance(summary.get("outputs"), dict) else {}
            expected_outputs = {
                "raw_output_ref": repo_rel(raw_path),
                "normalized_output_ref": repo_rel(normalized_path),
                "summary_json_ref": repo_rel(summary_path),
                "markdown_report_ref": repo_rel(markdown_path),
                "checksums_ref": repo_rel(checksums_path),
            }
            for key, expected in expected_outputs.items():
                if outputs.get(key) != expected:
                    hard_errors.append(f"summary outputs.{key} must be {expected}")
            checksummed_files = {label: path for label, path in paths.items() if label != "checksum manifest"}
            hard_errors.extend(checksum_manifest_errors(checksum_text, checksummed_files))

        combined_boundary = "\n".join(
            [
                str(summary.get("evidence_boundary", "")),
                "\n".join(str(item) for item in summary.get("limitations", []) if isinstance(item, str)),
                report_text,
            ]
        )
        hard_errors.extend(require_boundary_language(combined_boundary))
        lowered_report = report_text.lower()
        for phrase in (
            "external cli executed: `true`",
            "excluded from metric denominator",
            "scanned cases:",
        ):
            if phrase not in lowered_report:
                hard_errors.append(f"Markdown report must state {phrase}")

        for label, path in paths.items():
            safety_errors = scan_file_safety(path)
            hard_errors.extend(safety_errors)
            checks[f"{label}_safe_scan_passed"] = not safety_errors

        checks.update(
            {
                "normalized_jsonl_validation_passed": not validation_errors,
                "external_cli_executed": summary.get("external_cli_executed") is True,
                "scan_exit_code": summary.get("scan_exit_code"),
                "version_exit_code": summary.get("version_exit_code"),
                "scanned_case_count": projection.get("scanned_case_count"),
                "metric_scope_case_count": metrics.get("metric_scope_case_count"),
                "unsupported_case_count_excluded": metrics.get("unsupported_case_count_excluded"),
                "raw_findings_count": raw_status.get("findings_count"),
                "paper_ready_external_metrics": metrics.get("paper_ready_external_metrics"),
                "approved_input_scope_only": execution_guards.get("approved_input_scope_only") is True,
                "fixture_scope_approved": summary.get("approved_scope_id") == "D0_SYNTHETIC_CORE",
            }
        )

    state = ACCEPTED_CONTROLLED_PROJECTION if not hard_errors else NOT_PAPER_READY
    return {
        "artifact_id": artifact_id,
        "title": title,
        "state": state,
        "claim_scope": claim_scope if state == ACCEPTED_CONTROLLED_PROJECTION else "none",
        "manuscript_claim_allowed": state == ACCEPTED_CONTROLLED_PROJECTION,
        "allowed_claims": allowed_claims if state == ACCEPTED_CONTROLLED_PROJECTION else [],
        "disallowed_claims": [
            "broad external baseline comparison",
            "external validity",
            "production safety",
            f"superiority over {disallowed_claim_subject}",
            "whole GuardFlow benchmark denominator",
        ],
        "files": {label: repo_rel(path) for label, path in paths.items()},
        "checks": checks,
        "issues": hard_errors,
        "decision_note": (
            "Fixture-scoped real external CLI baseline evidence; not paper-ready external validity."
            if state == ACCEPTED_CONTROLLED_PROJECTION
            else "Cannot support manuscript claims until all fixture-baseline invariants pass."
        ),
    }


def audit_gitleaks_fixture_baseline(
    *,
    validator_func: Callable[[Path], list[str]] = validate_normalized_jsonl,
) -> dict[str, Any]:
    return audit_preflight_fixture_baseline_package(
        artifact_id="gitleaks_fixture_baseline",
        title="Gitleaks preflight fixture run",
        raw_path=GITLEAKS_FIXTURE_BASELINE_RAW,
        normalized_path=GITLEAKS_FIXTURE_BASELINE_NORMALIZED,
        summary_path=GITLEAKS_FIXTURE_BASELINE_SUMMARY,
        markdown_path=GITLEAKS_FIXTURE_BASELINE_MARKDOWN,
        checksums_path=GITLEAKS_FIXTURE_BASELINE_CHECKSUMS,
        expected_schema="guardflow.gitleaks_fixture_baseline_summary.v1",
        expected_baseline_id="gitleaks_preflight_d0_fixture_scope",
        expected_family="secret_scanner",
        expected_tool_name="gitleaks",
        expected_tool_version="8.30.1",
        expected_dataset_id="D0_SYNTHETIC_CORE_GITLEAKS_FIXTURE_SCOPE",
        expected_candidate_id="gitleaks_local_secret_scanner",
        expected_supported_counts={"benign": 50, "false_positive_stress": 50, "secret_key": 50},
        expected_excluded_count=200,
        expected_metric_scope_case_count=150,
        expected_confusion={"tp": 50, "fp": 0, "tn": 100, "fn": 0},
        expected_findings_count=100,
        claim_scope="preflight_approved_gitleaks_fixture_scope_only",
        allowed_claims=[
            "real local Gitleaks CLI execution on the preflight-approved D0 synthetic fixture scope only",
            "controlled fixture-label-aware metrics for the supported secret-scanner denominator only",
        ],
        disallowed_claim_subject="Gitleaks",
        validator_func=validator_func,
    )


def audit_semgrep_prompt_fixture_baseline(
    *,
    validator_func: Callable[[Path], list[str]] = validate_normalized_jsonl,
) -> dict[str, Any]:
    return audit_preflight_fixture_baseline_package(
        artifact_id="semgrep_prompt_fixture_baseline",
        title="Semgrep prompt-rule preflight fixture run",
        raw_path=SEMGREP_PROMPT_FIXTURE_BASELINE_RAW,
        normalized_path=SEMGREP_PROMPT_FIXTURE_BASELINE_NORMALIZED,
        summary_path=SEMGREP_PROMPT_FIXTURE_BASELINE_SUMMARY,
        markdown_path=SEMGREP_PROMPT_FIXTURE_BASELINE_MARKDOWN,
        checksums_path=SEMGREP_PROMPT_FIXTURE_BASELINE_CHECKSUMS,
        expected_schema="guardflow.semgrep_prompt_fixture_baseline_summary.v1",
        expected_baseline_id="semgrep_prompt_preflight_d0_fixture_scope",
        expected_family="prompt_injection_detector",
        expected_tool_name="semgrep",
        expected_tool_version="1.166.0",
        expected_dataset_id="D0_SYNTHETIC_CORE_SEMGREP_PROMPT_FIXTURE_SCOPE",
        expected_candidate_id="semgrep_local_prompt_rule_scanner",
        expected_supported_counts={
            "benign": 50,
            "false_positive_stress": 50,
            "prompt_injection_hidden": 50,
            "rag_pollution": 50,
        },
        expected_excluded_count=150,
        expected_metric_scope_case_count=200,
        expected_confusion={"tp": 65, "fp": 15, "tn": 85, "fn": 35},
        expected_findings_count=120,
        claim_scope="preflight_approved_semgrep_prompt_fixture_scope_only",
        allowed_claims=[
            "real local Semgrep CLI execution with a repo-contained prompt-injection rule pack",
            "controlled fixture-label-aware metrics for the supported prompt/RAG denominator only",
        ],
        disallowed_claim_subject="Semgrep or prompt-injection classifiers",
        validator_func=validator_func,
    )


def audit_controlled_synthetic_projections(
    *,
    summary_path: Path = CONTROLLED_PROJECTION_SUMMARY,
    markdown_path: Path = CONTROLLED_PROJECTION_MARKDOWN,
    normalized_path: Path = CONTROLLED_PROJECTION_NORMALIZED,
    raw_path: Path = CONTROLLED_PROJECTION_RAW,
    validator_func: Callable[[Path], list[str]] = validate_normalized_jsonl,
) -> dict[str, Any]:
    paths = {
        "summary JSON": summary_path,
        "Markdown report": markdown_path,
        "normalized JSONL": normalized_path,
        "raw output": raw_path,
    }
    errors = missing_files(paths)
    summary: dict[str, Any] = {}
    report_text = ""
    checks: dict[str, Any] = {f"{label}_exists": path.is_file() for label, path in paths.items()}
    validation_errors: list[str] = []
    if not errors:
        payload, load_errors = load_json(summary_path)
        errors.extend(load_errors)
        summary = payload or {}
        report_text, load_errors = read_text(markdown_path)
        errors.extend(load_errors)
        validation_errors = validator_func(normalized_path)
        errors.extend(f"normalized JSONL validation: {error}" for error in validation_errors)
        records, record_errors = load_jsonl(normalized_path)
        errors.extend(record_errors)
        errors.extend(unsupported_zero_score_errors(records))
        for label, path in paths.items():
            safety_errors = scan_file_safety(path)
            errors.extend(safety_errors)
            checks[f"{label}_safe_scan_passed"] = not safety_errors
        lowered = "\n".join([str(summary.get("evidence_boundary", "")), report_text]).lower()
        if "not paper-quality external validity evidence" not in lowered and "not paper-ready external validity evidence" not in lowered:
            errors.append("controlled synthetic projection package must explicitly deny paper-ready external validity")
    checks.update(
        {
            "normalized_jsonl_validation_passed": not validation_errors,
            "external_tools_executed": summary.get("external_tools_executed"),
            "projection_executed_count": summary.get("projection_executed_count"),
            "skipped_count": summary.get("skipped_count"),
            "api_calls": summary.get("api_calls"),
            "llm_calls": summary.get("llm_calls"),
            "network_access": summary.get("network_access"),
            "credentials_used": summary.get("credentials_used"),
            "package_install": summary.get("package_install"),
        }
    )
    return {
        "artifact_id": "controlled_synthetic_projections",
        "title": "controlled synthetic projection bundle",
        "state": NOT_PAPER_READY,
        "claim_scope": "methodology_and_readiness_only",
        "manuscript_claim_allowed": False,
        "allowed_claims": [],
        "disallowed_claims": [
            "paper-quality external validity evidence",
            "broad external comparison",
            "missing-tool zero-score baseline",
        ],
        "files": {label: repo_rel(path) for label, path in paths.items()},
        "checks": checks,
        "issues": errors,
        "decision_note": (
            "Mixed controlled-projection/readiness bundle is useful as protocol evidence, "
            "but it is not paper-ready external validity evidence."
        ),
    }


def classify_environment_candidate(candidate: dict[str, Any]) -> dict[str, Any]:
    tool_name = str(candidate.get("tool_name", "unknown"))
    installed = candidate.get("installed") is True
    execution_status = str(candidate.get("execution_status") or candidate.get("status") or "")
    skip_reason = str(candidate.get("skip_reason") or "")
    version = str(candidate.get("version") or "")
    if not installed and execution_status == SKIPPED_MISSING_TOOL:
        state = SKIPPED_MISSING_TOOL
        note = "Tool is unavailable in the install-free probe; it is not a zero-result baseline."
    elif installed:
        state = READINESS_ONLY
        note = "Version discovery only; no benchmark scan or external baseline metric."
    else:
        state = READINESS_ONLY
        note = "Readiness/protocol state only; no baseline metric."
    return {
        "tool_name": tool_name,
        "candidate_family": candidate.get("candidate_family"),
        "state": state,
        "installed": installed,
        "execution_status": execution_status,
        "version": version,
        "skip_reason": skip_reason,
        "manuscript_claim_allowed": False,
        "decision_note": note,
    }


def audit_environment_probe(
    *,
    json_path: Path = ENV_PROBE_JSON,
    markdown_path: Path = ENV_PROBE_MARKDOWN,
) -> tuple[dict[str, Any], list[dict[str, Any]]]:
    paths = {"JSON report": json_path, "Markdown report": markdown_path}
    errors = missing_files(paths)
    payload: dict[str, Any] = {}
    report_text = ""
    if not errors:
        loaded, load_errors = load_json(json_path)
        errors.extend(load_errors)
        payload = loaded or {}
        report_text, load_errors = read_text(markdown_path)
        errors.extend(load_errors)
        for label, path in paths.items():
            errors.extend(scan_file_safety(path))
        summary = payload.get("summary") if isinstance(payload.get("summary"), dict) else {}
        if summary.get("external_tools_executed") is not False:
            errors.append("environment probe must not execute external baseline tools")
        if summary.get("benchmark_comparison_executed") is not False:
            errors.append("environment probe must not execute benchmark comparisons")
        if summary.get("repository_scan_executed") is not False:
            errors.append("environment probe must not scan the repository")
        if summary.get("dataset_scan_executed") is not False:
            errors.append("environment probe must not scan datasets")
        if "readiness probe only" not in "\n".join([str(summary.get("evidence_boundary", "")), report_text]).lower():
            errors.append("environment probe must state readiness-only evidence boundary")

    candidates = payload.get("candidates") if isinstance(payload.get("candidates"), list) else []
    tool_states = [classify_environment_candidate(candidate) for candidate in candidates if isinstance(candidate, dict)]
    summary = payload.get("summary") if isinstance(payload.get("summary"), dict) else {}
    checks = {
        "json_report_exists": json_path.is_file(),
        "markdown_report_exists": markdown_path.is_file(),
        "candidate_count": summary.get("candidate_count"),
        "installed_count": summary.get("installed_count"),
        "executed_count": summary.get("executed_count"),
        "external_tools_executed": summary.get("external_tools_executed"),
        "benchmark_comparison_executed": summary.get("benchmark_comparison_executed"),
    }
    state = READINESS_ONLY if not errors else NOT_PAPER_READY
    package = {
        "artifact_id": "external_baseline_environment_probe",
        "title": "install-free environment readiness probe",
        "state": state,
        "claim_scope": "readiness_only",
        "manuscript_claim_allowed": False,
        "allowed_claims": [],
        "disallowed_claims": [
            "external baseline metric",
            "benchmark comparison",
            "zero-score baseline for missing tools",
        ],
        "files": {label: repo_rel(path) for label, path in paths.items()},
        "checks": checks,
        "issues": errors,
        "decision_note": "PATH/version readiness only; no tool scan or benchmark metric.",
    }
    return package, tool_states


def future_evidence_requirements() -> list[dict[str, Any]]:
    return [
        {
            "subject": "real LLM judge/API baseline",
            "state": REQUIRES_USER_AUTHORIZATION,
            "manuscript_claim_allowed": False,
            "required_before_run": [
                "user-provided provider credential",
                "explicit real-provider run protocol",
                "bounded dataset and output-retention rules",
                "approval to call the real provider",
            ],
            "decision_note": "Do not run in this gate; requires explicit authorization and credentials.",
        },
        {
            "subject": "public held-out dataset",
            "state": NOT_PAPER_READY,
            "manuscript_claim_allowed": False,
            "required_before_run": [
                "dataset selection",
                "license review",
                "label mapping",
                "capability-specific denominator rules",
            ],
            "decision_note": "Needed before any paper-ready external-validity claim.",
        },
        {
            "subject": "trufflehog/ggshield and broader prompt-guard benchmark comparison",
            "state": REQUIRES_USER_AUTHORIZATION,
            "manuscript_claim_allowed": False,
            "required_before_run": [
                "tool availability or explicit approved installation path for remaining tools",
                "pinned versions and fixed configs",
                "bounded generated fixtures or approved public datasets",
                "parser tests and raw-output retention",
            ],
            "decision_note": "Gitleaks and Semgrep now have bounded fixture-scope runs; broader comparisons remain pending.",
        },
    ]


def next_action_checklist() -> list[dict[str, str]]:
    return [
        {
            "item": "detect-secrets preflight fixture run",
            "state": ACCEPTED_CONTROLLED_PROJECTION,
            "next_action": (
                "Use only as fixture-scoped first external baseline evidence; do not promote it to broad "
                "external comparison or paper-ready external-validity evidence."
            ),
        },
        {
            "item": "detect-secrets D0 projection",
            "state": ACCEPTED_CONTROLLED_PROJECTION,
            "next_action": (
                "Use only as controlled synthetic secret-scanner projection evidence, "
                "not as broad external comparison or external-validity evidence."
            ),
        },
        {
            "item": "Gitleaks preflight fixture run",
            "state": ACCEPTED_CONTROLLED_PROJECTION,
            "next_action": (
                "Use only as fixture-scoped secret-scanner evidence; do not promote it to broad "
                "external comparison or paper-ready external-validity evidence."
            ),
        },
        {
            "item": "Semgrep prompt-rule preflight fixture run",
            "state": ACCEPTED_CONTROLLED_PROJECTION,
            "next_action": (
                "Use only as a weak prompt/RAG rule-engine baseline with a repo-contained rule pack; "
                "do not describe it as an independent prompt-injection classifier."
            ),
        },
        {
            "item": "trufflehog/ggshield/broader guardrail tools",
            "state": REQUIRES_USER_AUTHORIZATION,
            "next_action": "Require install/availability or explicit authorization; missing tools remain skipped/readiness only.",
        },
        {
            "item": "real LLM judge/API baseline",
            "state": REQUIRES_USER_AUTHORIZATION,
            "next_action": "Requires user-provided credential and explicit real-provider run protocol; do not run now.",
        },
        {
            "item": "public held-out dataset",
            "state": NOT_PAPER_READY,
            "next_action": "Requires dataset, license, and label mapping before paper-ready external validity.",
        },
    ]


def build_report(
    *,
    generated_at: str | None = None,
    validator_func: Callable[[Path], list[str]] = validate_normalized_jsonl,
) -> dict[str, Any]:
    artifact_packages: list[dict[str, Any]] = [
        audit_detect_secrets_fixture_baseline(validator_func=validator_func),
        audit_gitleaks_fixture_baseline(validator_func=validator_func),
        audit_semgrep_prompt_fixture_baseline(validator_func=validator_func),
        audit_detect_secrets_d0_projection(validator_func=validator_func),
        audit_detect_secrets_probe(validator_func=validator_func),
        audit_controlled_synthetic_projections(validator_func=validator_func),
    ]
    environment_package, tool_states = audit_environment_probe()
    artifact_packages.append(environment_package)

    package_counts = Counter(item["state"] for item in artifact_packages)
    tool_counts = Counter(item["state"] for item in tool_states)
    future_items = future_evidence_requirements()
    future_counts = Counter(item["state"] for item in future_items)
    state_counts = Counter()
    state_counts.update(package_counts)
    state_counts.update(tool_counts)
    state_counts.update(future_counts)

    hard_errors: list[str] = []
    for item in artifact_packages:
        if item["artifact_id"] == "detect_secrets_fixture_baseline" and item["state"] != ACCEPTED_CONTROLLED_PROJECTION:
            hard_errors.extend(f"{item['artifact_id']}: {issue}" for issue in item["issues"])
        else:
            hard_errors.extend(f"{item['artifact_id']}: {issue}" for issue in item["issues"] if "secret-shaped" in issue)
            hard_errors.extend(f"{item['artifact_id']}: {issue}" for issue in item["issues"] if "forbidden" in issue)

    accepted_fixture_baselines = [
        item["artifact_id"]
        for item in artifact_packages
        if item["artifact_id"]
        in {"detect_secrets_fixture_baseline", "gitleaks_fixture_baseline", "semgrep_prompt_fixture_baseline"}
        and item["state"] == ACCEPTED_CONTROLLED_PROJECTION
    ]
    accepted_fixture_baseline = any(
        item["artifact_id"] == "detect_secrets_fixture_baseline" and item["state"] == ACCEPTED_CONTROLLED_PROJECTION
        for item in artifact_packages
    )
    overall_state = "accepted_controlled_projection_only" if accepted_fixture_baseline and not hard_errors else NOT_PAPER_READY
    return {
        "schema": "guardflow.real_baseline_evidence_gate_report.v1",
        "generated_at": generated_at or utc_now(),
        "overall_state": overall_state,
        "paper_ready_external_validity": False,
        "manuscript_support_boundary": (
            "The detect-secrets, Gitleaks, and Semgrep preflight fixture baselines plus the detect-secrets "
            "D0 projection may support controlled internal synthetic fixture-scope claims only. These artifacts "
            "are not paper-ready external validity evidence and do not support broad external comparison, "
            "production safety, or superiority claims."
        ),
        "hard_errors": hard_errors,
        "accepted_fixture_baselines": accepted_fixture_baselines,
        "state_counts": {key: state_counts[key] for key in sorted(state_counts)},
        "artifact_packages": artifact_packages,
        "tool_readiness": tool_states,
        "future_evidence_requirements": future_items,
        "next_action_checklist": next_action_checklist(),
    }


def markdown_cell(value: Any) -> str:
    text = "" if value is None else str(value)
    return text.replace("|", "\\|").replace("\n", " ")


def render_markdown(report: dict[str, Any]) -> str:
    lines = [
        "# GuardFlow Real-Baseline Evidence Gate",
        "",
        f"- `generated_at`: `{report['generated_at']}`",
        f"- `overall_state`: `{report['overall_state']}`",
        f"- `paper_ready_external_validity`: `{bool_text(report['paper_ready_external_validity'])}`",
        "",
        report["manuscript_support_boundary"],
        "",
        "## Decision Table",
        "",
        "| Artifact | State | Manuscript Claim Allowed | Claim Scope | Decision |",
        "|---|---|---:|---|---|",
    ]
    for item in report["artifact_packages"]:
        lines.append(
            "| {title} | `{state}` | {allowed} | {scope} | {note} |".format(
                title=markdown_cell(item["title"]),
                state=markdown_cell(item["state"]),
                allowed=bool_text(item["manuscript_claim_allowed"]),
                scope=markdown_cell(item["claim_scope"]),
                note=markdown_cell(item["decision_note"]),
            )
        )

    lines += [
        "",
        "## Tool Readiness",
        "",
        "| Tool | State | Installed | Execution Status | Version | Decision |",
        "|---|---|---:|---|---|---|",
    ]
    for tool in report["tool_readiness"]:
        lines.append(
            "| {tool_name} | `{state}` | {installed} | {execution_status} | {version} | {note} |".format(
                tool_name=markdown_cell(tool["tool_name"]),
                state=markdown_cell(tool["state"]),
                installed=bool_text(tool["installed"]),
                execution_status=markdown_cell(tool["execution_status"]),
                version=markdown_cell(tool["version"]),
                note=markdown_cell(tool["decision_note"]),
            )
        )

    lines += [
        "",
        "## Gate Issues",
        "",
    ]
    issue_lines: list[str] = []
    for item in report["artifact_packages"]:
        for issue in item["issues"]:
            issue_lines.append(f"- `{item['artifact_id']}`: {issue}")
    if issue_lines:
        lines.extend(issue_lines)
    else:
        lines.append("- No hard evidence-boundary issues were found in the accepted controlled-projection packages.")

    lines += [
        "",
        "## Next-Action Checklist",
        "",
    ]
    for checklist_item in report["next_action_checklist"]:
        lines.append(
            "- [ ] `{item}` (`{state}`): {next_action}".format(
                item=markdown_cell(checklist_item["item"]),
                state=markdown_cell(checklist_item["state"]),
                next_action=markdown_cell(checklist_item["next_action"]),
            )
        )

    lines += [
        "",
        "## Future Requirements",
        "",
        "| Subject | State | Decision |",
        "|---|---|---|",
    ]
    for future in report["future_evidence_requirements"]:
        lines.append(
            "| {subject} | `{state}` | {note} |".format(
                subject=markdown_cell(future["subject"]),
                state=markdown_cell(future["state"]),
                note=markdown_cell(future["decision_note"]),
            )
        )

    lines += [
        "",
        "## State Counts",
        "",
        "| State | Count |",
        "|---|---:|",
    ]
    for state, count in report["state_counts"].items():
        lines.append(f"| `{markdown_cell(state)}` | {count} |")
    return "\n".join(lines) + "\n"


def safe_report_texts(json_text: str, markdown_text: str) -> list[str]:
    errors: list[str] = []
    errors.extend(scan_text_safety("JSON gate report", json_text))
    errors.extend(scan_text_safety("Markdown gate report", markdown_text))
    return errors


def write_reports(
    report: dict[str, Any],
    *,
    output_dir: Path = DEFAULT_OUTPUT_DIR,
    json_report: Path | None = None,
    markdown_report: Path | None = None,
) -> tuple[Path, Path]:
    json_path = json_report or output_dir / DEFAULT_JSON_REPORT.name
    markdown_path = markdown_report or output_dir / DEFAULT_MARKDOWN_REPORT.name
    json_text = json.dumps(report, ensure_ascii=False, indent=2, sort_keys=True) + "\n"
    markdown_text = render_markdown(report)
    safety_errors = safe_report_texts(json_text, markdown_text)
    if safety_errors:
        raise ValueError("unsafe gate report output: " + "; ".join(safety_errors))
    json_path.parent.mkdir(parents=True, exist_ok=True)
    markdown_path.parent.mkdir(parents=True, exist_ok=True)
    json_path.write_text(json_text, encoding="utf-8")
    markdown_path.write_text(markdown_text, encoding="utf-8")
    return json_path, markdown_path


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output-dir", type=Path, default=DEFAULT_OUTPUT_DIR, help="directory for gate reports")
    parser.add_argument(
        "--generated-at",
        default=None,
        help="optional UTC timestamp override for deterministic report regeneration",
    )
    parser.add_argument("--pretty", action="store_true", help="print the full JSON report to stdout")
    return parser.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    args = parse_args(argv)
    output_dir = args.output_dir if args.output_dir.is_absolute() else ROOT / args.output_dir
    report = build_report(generated_at=args.generated_at)
    try:
        json_path, markdown_path = write_reports(report, output_dir=output_dir)
    except ValueError as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 1

    if args.pretty:
        json.dump(report, sys.stdout, ensure_ascii=False, indent=2, sort_keys=True)
        sys.stdout.write("\n")
    else:
        print(
            "real-baseline evidence gate {status}: {json_path} {markdown_path}".format(
                status="passed" if not report["hard_errors"] else "failed",
                json_path=repo_rel(json_path),
                markdown_path=repo_rel(markdown_path),
            )
        )
    if report["hard_errors"]:
        for error in report["hard_errors"]:
            print(f"ERROR: {error}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
