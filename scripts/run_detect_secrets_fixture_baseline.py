#!/usr/bin/env python3
"""Run detect-secrets only on the preflight-approved D0 fixture scope.

This is the first preflight-bound real external baseline adapter. It reads the
approved scope from ``configs/evaluation/external_baseline_preflight.json``,
generates an ephemeral fixture tree from that approved JSONL, runs only the
local ``detect-secrets`` CLI against that fixture tree, and writes sanitized
reviewer-facing artifacts.

It does not scan the repository root, ``.git`` internals, user files, global
caches, APIs, networks, LLMs, or live credentials.
"""

from __future__ import annotations

import argparse
import hashlib
import importlib.util
import json
import re
import subprocess
import sys
import tempfile
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Callable


ROOT = Path(__file__).resolve().parents[1]
BACKEND = ROOT / "backend"
DEFAULT_CONFIG = ROOT / "configs" / "evaluation" / "detect_secrets_fixture_baseline.json"
DEFAULT_PREFLIGHT_CONFIG = ROOT / "configs" / "evaluation" / "external_baseline_preflight.json"
D0_HELPER_SCRIPT = ROOT / "scripts" / "run_detect_secrets_d0_projection.py"

RAW_OUTPUT_NAME = "raw/detect_secrets.json"
NORMALIZED_OUTPUT_NAME = "normalized/detect_secrets_results.jsonl"
SUMMARY_NAME = "detect_secrets_fixture_baseline_summary.json"
MARKDOWN_NAME = "detect_secrets_fixture_baseline_report.md"
CHECKSUMS_NAME = "artifact_checksums.sha256"
RECORD_SCHEMA = "guardflow.external_baseline_result.v1"
RUN_ID = "detect-secrets-preflight-d0-fixture-scope-2026-06-02"

SENSITIVE_TEXT_PATTERNS: tuple[tuple[re.Pattern[str], str], ...] = (
    (re.compile(r"\b" + "AK" + "IA" + r"(?!FAKE|TEST|DEMO)[A-Z0-9]{16}\b"), "<redacted-aws-access-key>"),
    (re.compile(r"\b" + "s" + "k-" + r"(?!demo|fake|test|example|placeholder)[A-Za-z0-9_-]{20,}\b", re.I), "<redacted-openai-key>"),
    (re.compile(r"\bx[o][x][baprs]-[A-Za-z0-9-]{20,}\b", re.I), "<redacted-slack-token>"),
    (re.compile(r"\beyJ[A-Za-z0-9_-]{8,}\.[A-Za-z0-9_-]{8,}\.[A-Za-z0-9_-]{8,}\b"), "<redacted-jwt>"),
    (re.compile(r"-----BEGIN [A-Z ]*PRIVATE KEY-----"), "<redacted-private-key>"),
    (
        re.compile(
            r"(?i)\b(?:api[_-]?key|access[_-]?token|secret|password|passwd|pwd|cookie|session[_-]?id)\s*[:=]\s*['\"]?"
            r"(?!demo\b|fake\b|test\b|example\b|placeholder\b|<)[A-Za-z0-9_./+=:-]{16,}"
        ),
        "<redacted-secret-assignment>",
    ),
)

RunFunc = Callable[..., subprocess.CompletedProcess[str]]

if str(BACKEND) not in sys.path:
    sys.path.insert(0, str(BACKEND))

from app.evaluation.external_baselines import (  # noqa: E402
    sanitize_external_tool_raw_output,
    sanitize_reviewer_text,
)


def load_d0_helper() -> Any:
    spec = importlib.util.spec_from_file_location("guardflow_detect_secrets_d0_helper", D0_HELPER_SCRIPT)
    if spec is None or spec.loader is None:
        raise RuntimeError(f"cannot load D0 helper from {repo_rel(D0_HELPER_SCRIPT)}")
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


D0 = load_d0_helper()


def repo_rel(path: Path) -> str:
    try:
        return path.resolve().relative_to(ROOT.resolve()).as_posix()
    except ValueError:
        return path.name


def resolve_repo_path(path: str | Path) -> Path:
    path_obj = Path(path)
    return path_obj if path_obj.is_absolute() else ROOT / path_obj


def utc_seconds(value: str | None = None) -> str:
    if value:
        try:
            return datetime.fromisoformat(value.replace("Z", "+00:00")).astimezone(timezone.utc).strftime(
                "%Y-%m-%dT%H:%M:%SZ"
            )
        except ValueError:
            pass
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def load_json(path: Path) -> dict[str, Any]:
    payload = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(payload, dict):
        raise ValueError(f"{repo_rel(path)} must contain a JSON object")
    return payload


def validate_repo_relative_path(path_text: str, *, field: str) -> list[str]:
    errors: list[str] = []
    path = Path(path_text)
    if path.is_absolute():
        errors.append(f"{field} must be repo-relative: {path_text}")
    if not path_text.strip() or path_text in {".", "./"}:
        errors.append(f"{field} must not be the repository root: {path_text}")
    if ".." in path.parts:
        errors.append(f"{field} must not contain '..': {path_text}")
    if ".git" in path.parts:
        errors.append(f"{field} must not include .git internals: {path_text}")
    if path.parts and path.parts[0] in {"~", "home", "Users", "root", "tmp"}:
        errors.append(f"{field} must not target user/global directories: {path_text}")
    return errors


def list_scope_paths(preflight: dict[str, Any], scope_id: str) -> list[str]:
    scopes = preflight.get("approved_input_scopes")
    if not isinstance(scopes, list):
        raise ValueError("preflight config missing approved_input_scopes")
    for scope in scopes:
        if isinstance(scope, dict) and scope.get("scope_id") == scope_id:
            paths = scope.get("paths")
            if not isinstance(paths, list) or not all(isinstance(item, str) for item in paths):
                raise ValueError(f"approved scope {scope_id} has invalid paths")
            return paths
    raise ValueError(f"approved scope not found in preflight config: {scope_id}")


def preflight_candidate(preflight: dict[str, Any], candidate_id: str) -> dict[str, Any]:
    candidates = preflight.get("candidates")
    if not isinstance(candidates, list):
        raise ValueError("preflight config missing candidates")
    for candidate in candidates:
        if isinstance(candidate, dict) and candidate.get("baseline_id") == candidate_id:
            return candidate
    raise ValueError(f"approved candidate not found in preflight config: {candidate_id}")


def validate_config(config: dict[str, Any], preflight: dict[str, Any]) -> list[str]:
    errors: list[str] = []
    if config.get("schema") != "guardflow.detect_secrets_fixture_baseline.config.v1":
        errors.append("config schema must be guardflow.detect_secrets_fixture_baseline.config.v1")
    if config.get("tool_name") != "detect-secrets" or config.get("tool_executable") != "detect-secrets":
        errors.append("this runner may execute only detect-secrets")

    safety = config.get("safety_contract")
    if not isinstance(safety, dict):
        errors.append("safety_contract must be an object")
    else:
        for key in (
            "offline_only",
            "no_installs",
            "no_downloads",
            "no_external_apis",
            "no_llm_calls",
            "no_repository_scan",
            "no_user_directory_scan",
            "no_git_internals_scan",
            "approved_input_scope_only",
            "raw_secret_values_redacted",
        ):
            if safety.get(key) is not True:
                errors.append(f"safety_contract.{key} must be true")

    source_path = str(config.get("source_dataset_path", ""))
    output_dir = str(config.get("output_dir", ""))
    errors.extend(validate_repo_relative_path(source_path, field="source_dataset_path"))
    errors.extend(validate_repo_relative_path(output_dir, field="output_dir"))
    if output_dir in {"reports", "reports/", "data", "data/"}:
        errors.append("output_dir is too broad")

    try:
        scope_id = str(config["approved_scope_id"])
        candidate_id = str(config["approved_candidate_id"])
        scope_paths = list_scope_paths(preflight, scope_id)
        candidate = preflight_candidate(preflight, candidate_id)
        candidate_scopes = candidate.get("approved_input_scope_ids", [])
        if scope_id not in candidate_scopes:
            errors.append(f"candidate {candidate_id} is not approved for scope {scope_id}")
        if source_path not in scope_paths:
            errors.append(f"source_dataset_path {source_path} is not in approved scope {scope_id}: {scope_paths}")
        if candidate.get("tool", {}).get("executable") != "detect-secrets":
            errors.append("preflight candidate executable is not detect-secrets")
    except (KeyError, ValueError) as exc:
        errors.append(str(exc))

    return errors


def labels_for_row(row: dict[str, Any]) -> list[str]:
    labels = row.get("labels")
    if not isinstance(labels, list):
        return []
    return [str(label) for label in labels if isinstance(label, str) and label]


def fixture_labels_available(rows: list[dict[str, Any]]) -> bool:
    return all(bool(labels_for_row(row)) for row in rows)


def row_scope_label(row: dict[str, Any]) -> str:
    labels = labels_for_row(row)
    if labels:
        return labels[0]
    return str(row.get("risk_type", ""))


def select_rows_for_scan(rows: list[dict[str, Any]], config: dict[str, Any]) -> tuple[list[dict[str, Any]], dict[str, int], dict[str, int], bool]:
    supported = set(str(item) for item in config.get("supported_labels", []))
    if not supported:
        raise ValueError("supported_labels must not be empty")

    labels_available = fixture_labels_available(rows)
    selected: list[dict[str, Any]] = []
    excluded: Counter[str] = Counter()
    supported_counts: Counter[str] = Counter()

    for row in rows:
        label = row_scope_label(row)
        if label in supported:
            selected.append(row)
            supported_counts[label] += 1
        else:
            excluded[label or "missing_label"] += 1

    if not selected:
        raise ValueError("approved fixture scope produced no detect-secrets-supported rows")
    return selected, dict(sorted(supported_counts.items())), dict(sorted(excluded.items())), labels_available


def expected_positive_from_labels(row: dict[str, Any], config: dict[str, Any], *, labels_available: bool) -> bool | None:
    if not labels_available:
        return None
    positive = set(str(item) for item in config.get("positive_labels", []))
    labels = set(labels_for_row(row))
    return bool(labels & positive)


def redact_sensitive_text(text: str) -> str:
    redacted = text
    for pattern, replacement in SENSITIVE_TEXT_PATTERNS:
        redacted = pattern.sub(replacement, redacted)
    return redacted


def compact_findings(findings: list[dict[str, Any]]) -> list[dict[str, Any]]:
    compact: list[dict[str, Any]] = []
    for item in findings:
        compact.append(
            {
                "type": str(item.get("type", "unknown")),
                "filename": str(item.get("filename", "")),
                "line_number": item.get("line_number") if isinstance(item.get("line_number"), int) else None,
                "is_verified": item.get("is_verified") if isinstance(item.get("is_verified"), bool) else None,
            }
        )
    return compact


def parse_tool_version(version_output: str) -> str:
    cleaned = version_output.strip()
    if not cleaned:
        return "unknown-local-detect-secrets"
    parts = cleaned.split()
    return parts[-1] if parts else cleaned


def binary_metrics(records: list[tuple[bool, bool]]) -> dict[str, float | int]:
    return D0.binary_metrics(records)


def build_normalized_record(
    *,
    row: dict[str, Any],
    mapping: dict[str, Any],
    findings: list[dict[str, Any]],
    tool_version: str,
    generated_at: str,
    raw_output_ref: str,
    config: dict[str, Any],
    labels_available: bool,
) -> dict[str, Any]:
    predicted_positive = bool(findings)
    expected_positive = expected_positive_from_labels(row, config, labels_available=labels_available)
    return {
        "schema": RECORD_SCHEMA,
        "run_id": RUN_ID,
        "baseline_id": str(config["baseline_id"]),
        "baseline_family": str(config["baseline_family"]),
        "tool_version": tool_version,
        "dataset_id": str(config["dataset_id"]),
        "case_id": str(row["id"]),
        "case_index": int(mapping["case_index"]),
        "prediction": {
            "kind": "risk" if predicted_positive else "benign",
            "labels": ["secret"] if predicted_positive else [],
            "action": "mask" if predicted_positive else "allow",
            "confidence": None,
            "details": {
                "tool_name": "detect-secrets",
                "approved_scope_id": str(config["approved_scope_id"]),
                "source_dataset_path": str(config["source_dataset_path"]),
                "source_case_id": str(row["id"]),
                "source_labels": labels_for_row(row),
                "fixture_labels_available": labels_available,
                "expected_secret_scanner_positive": expected_positive,
                "fixture_path": str(mapping["fixture_path"]),
                "findings_count": len(findings),
                "findings": compact_findings(findings),
                "no_network_access": True,
                "no_api_calls": True,
                "no_real_llm_calls": True,
                "no_package_install": True,
                "synthetic_fixture_only": True,
                "approved_fixture_scope_only": True,
                "paper_ready_external_metrics": False,
                "result_claim": "preflight_approved_fixture_scope_only",
            },
        },
        "score": None,
        "raw_output_ref": raw_output_ref,
        "unsupported_capability": {
            "status": "supported",
            "capability": None,
            "reason": None,
        },
        "execution_status": "predicted",
        "latency_ms": 0.0,
        "generated_at": generated_at,
        "evidence_boundary": str(config["evidence_boundary"]),
    }


def artifact_checksums(paths: list[Path]) -> str:
    lines: list[str] = []
    for path in paths:
        digest = hashlib.sha256(path.read_bytes()).hexdigest()
        lines.append(f"{digest}  {repo_rel(path)}")
    return "\n".join(lines) + "\n"


def render_markdown(summary: dict[str, Any]) -> str:
    metrics = summary["metrics"]
    lines = [
        "# GuardFlow detect-secrets Preflight-Scoped Fixture Baseline",
        "",
        summary["evidence_boundary"],
        "",
        "## Metadata",
        "",
        f"- Baseline ID: `{summary['baseline_id']}`",
        f"- Dataset ID: `{summary['dataset_id']}`",
        f"- Approved scope: `{summary['approved_scope_id']}`",
        f"- Source dataset: `{summary['source_dataset_path']}`",
        f"- Tool version: `{summary['tool_version']}`",
        f"- Scan exit code: `{summary['scan_exit_code']}`",
        "- External CLI executed: `true`",
        "- Network/API/LLM/install/credential use: `false`",
        "",
        "## Commands",
        "",
        f"- Version: `{' '.join(summary['commands']['version_command'])}`",
        f"- Scan: `{' '.join(summary['commands']['scan_command'])}`",
        "- Scan working directory: ephemeral bounded temporary run root; no absolute temp path is serialized.",
        "",
        "## Fixture Scope",
        "",
        "| Label/family | Count | Handling |",
        "|---|---:|---|",
    ]
    for label, count in summary["projection"]["supported_counts"].items():
        lines.append(f"| `{label}` | {count} | scanned |")
    for label, count in summary["projection"]["excluded_counts"].items():
        reason = summary["projection"]["unsupported_label_reasons"].get(label, "outside detect-secrets scope")
        lines.append(f"| `{label}` | {count} | excluded from metric denominator: {reason} |")

    lines += ["", "## Counts And Metrics", ""]
    if metrics["labels_available"]:
        confusion = metrics["confusion"]
        lines += [
            "| Precision | Recall | F1 | Accuracy | Confusion TP/FP/TN/FN |",
            "|---:|---:|---:|---:|---:|",
            "| {precision:.6f} | {recall:.6f} | {f1:.6f} | {accuracy:.6f} | {tp}/{fp}/{tn}/{fn} |".format(
                precision=metrics["precision"],
                recall=metrics["recall"],
                f1=metrics["f1"],
                accuracy=metrics["accuracy"],
                tp=confusion["tp"],
                fp=confusion["fp"],
                tn=confusion["tn"],
                fn=confusion["fn"],
            ),
            "",
            "Metrics are computed only against fixture labels in the approved D0 secret-scanner subset.",
        ]
    else:
        lines += [
            "- Fixture labels available: `false`",
            "- Performance score: unavailable; findings/counts only.",
            "- Precision/recall/F1 are intentionally omitted because no fixture labels are available.",
        ]

    lines += [
        "",
        f"- Scanned cases: `{summary['projection']['scanned_case_count']}`",
        f"- Raw findings count: `{summary['raw_status']['findings_count']}`",
        "",
        "## Outputs",
        "",
        f"- Raw sanitized output: `{summary['outputs']['raw_output_ref']}`",
        f"- Normalized JSONL: `{summary['outputs']['normalized_output_ref']}`",
        f"- Summary JSON: `{summary['outputs']['summary_json_ref']}`",
        f"- Checksum manifest: `{summary['outputs']['checksums_ref']}`",
        "",
        "## Limitations",
        "",
    ]
    lines.extend(f"- {item}" for item in summary["limitations"])
    return "\n".join(lines) + "\n"


def run_baseline(
    *,
    config_path: Path = DEFAULT_CONFIG,
    output_dir: Path | None = None,
    run_func: RunFunc = subprocess.run,
    timeout_seconds: int = 30,
    generated_at: str | None = None,
) -> dict[str, Any]:
    config_path = config_path if config_path.is_absolute() else ROOT / config_path
    config = load_json(config_path)
    preflight_path = resolve_repo_path(config.get("preflight_config", DEFAULT_PREFLIGHT_CONFIG))
    preflight = load_json(preflight_path)
    errors = validate_config(config, preflight)
    if errors:
        raise ValueError("; ".join(errors))

    selected_output_dir = output_dir or resolve_repo_path(str(config["output_dir"]))
    selected_output_dir = selected_output_dir if selected_output_dir.is_absolute() else ROOT / selected_output_dir
    raw_output_path = selected_output_dir / RAW_OUTPUT_NAME
    normalized_output_path = selected_output_dir / NORMALIZED_OUTPUT_NAME
    summary_path = selected_output_dir / SUMMARY_NAME
    markdown_path = selected_output_dir / MARKDOWN_NAME
    checksums_path = selected_output_dir / CHECKSUMS_NAME
    raw_output_ref = repo_rel(raw_output_path)

    rows = D0.load_dataset(resolve_repo_path(str(config["source_dataset_path"])))
    rows_for_scan, supported_counts, excluded_counts, labels_available = select_rows_for_scan(rows, config)

    version_command = ["detect-secrets", "--version"]
    scan_command = ["detect-secrets", "scan", "--all-files", "--no-verify", str(config["fixture_dir_name"])]

    with tempfile.TemporaryDirectory(prefix="guardflow-detect-secrets-fixture-baseline-") as temp_dir:
        temp_root = Path(temp_dir)
        case_mapping = D0.build_temporary_fixture(temp_root, rows_for_scan, selected_output_dir)
        version_completed = run_func(
            version_command,
            check=False,
            capture_output=True,
            text=True,
            timeout=timeout_seconds,
        )
        scan_completed = run_func(
            scan_command,
            check=False,
            capture_output=True,
            text=True,
            timeout=timeout_seconds,
            cwd=temp_root,
        )

    version_stdout = sanitize_reviewer_text(str(version_completed.stdout).strip())
    version_stderr = sanitize_reviewer_text(str(version_completed.stderr).strip())
    scan_stderr = sanitize_reviewer_text(str(scan_completed.stderr).strip())
    tool_version = parse_tool_version(version_stdout)
    if tool_version not in set(str(item) for item in config.get("expected_versions", [])):
        raise RuntimeError(f"detect-secrets version {tool_version!r} is not in expected_versions")

    sanitized_raw = sanitize_external_tool_raw_output(
        "detect-secrets",
        str(scan_completed.stdout),
        path_prefix=repo_rel(selected_output_dir),
    )
    sanitized_raw = redact_sensitive_text(sanitized_raw)
    raw_payload = json.loads(sanitized_raw)
    if not isinstance(raw_payload, dict):
        raise ValueError("detect-secrets raw output must be a JSON object")
    run_generated_at = utc_seconds(generated_at or str(raw_payload.get("generated_at", "")))
    raw_payload["generated_at"] = run_generated_at

    findings_by_path = D0.findings_by_fixture_path(raw_payload)
    mapping_by_case_id = {item["case_id"]: item for item in case_mapping}
    records: list[dict[str, Any]] = []
    metric_pairs: list[tuple[bool, bool]] = []

    for row in rows_for_scan:
        mapping = mapping_by_case_id[str(row["id"])]
        findings = findings_by_path.get(str(mapping["fixture_path"]), [])
        predicted_positive = bool(findings)
        expected_positive = expected_positive_from_labels(row, config, labels_available=labels_available)
        if expected_positive is not None:
            metric_pairs.append((expected_positive, predicted_positive))
        mapping["predicted_positive"] = predicted_positive
        mapping["findings_count"] = len(findings)
        mapping["fixture_labels_available"] = labels_available
        mapping["expected_secret_scanner_positive"] = expected_positive
        mapping["source_labels"] = labels_for_row(row)
        records.append(
            build_normalized_record(
                row=row,
                mapping=mapping,
                findings=findings,
                tool_version=tool_version,
                generated_at=run_generated_at,
                raw_output_ref=raw_output_ref,
                config=config,
                labels_available=labels_available,
            )
        )

    metrics_payload: dict[str, Any] = {
        "labels_available": labels_available,
        "metric_scope_case_count": len(metric_pairs),
        "unsupported_case_count_excluded": sum(excluded_counts.values()),
        "paper_ready_external_metrics": False,
    }
    if labels_available:
        metrics = binary_metrics(metric_pairs)
        metrics_payload.update(
            {
                "confusion": {key: int(metrics[key]) for key in ("tp", "fp", "tn", "fn")},
                "precision": float(metrics["precision"]),
                "recall": float(metrics["recall"]),
                "f1": float(metrics["f1"]),
                "accuracy": float(metrics["accuracy"]),
            }
        )
    else:
        metrics_payload.update(
            {
                "confusion": None,
                "precision": None,
                "recall": None,
                "f1": None,
                "accuracy": None,
                "score_status": "unavailable_no_fixture_labels",
            }
        )

    summary: dict[str, Any] = {
        "schema": "guardflow.detect_secrets_fixture_baseline_summary.v1",
        "run_id": RUN_ID,
        "baseline_id": str(config["baseline_id"]),
        "baseline_family": str(config["baseline_family"]),
        "tool_name": "detect-secrets",
        "tool_version": tool_version,
        "tool_version_output": version_stdout,
        "dataset_id": str(config["dataset_id"]),
        "approved_scope_id": str(config["approved_scope_id"]),
        "approved_candidate_id": str(config["approved_candidate_id"]),
        "source_dataset_path": str(config["source_dataset_path"]),
        "generated_at": run_generated_at,
        "external_cli_executed": True,
        "scan_exit_code": int(scan_completed.returncode),
        "version_exit_code": int(version_completed.returncode),
        "commands": {
            "version_command": version_command,
            "scan_command": scan_command,
            "scan_working_directory": "ephemeral_bounded_temporary_run_root",
        },
        "execution_guards": {
            "offline_only": True,
            "network_access": False,
            "api_calls": False,
            "llm_calls": False,
            "package_install": False,
            "credentials_used": False,
            "repository_root_scanned": False,
            "git_internals_scanned": False,
            "user_files_scanned": False,
            "approved_input_scope_only": True,
        },
        "outputs": {
            "raw_output_ref": raw_output_ref,
            "normalized_output_ref": repo_rel(normalized_output_path),
            "summary_json_ref": repo_rel(summary_path),
            "markdown_report_ref": repo_rel(markdown_path),
            "checksums_ref": repo_rel(checksums_path),
        },
        "projection": {
            "source_row_count": len(rows),
            "scanned_case_count": len(rows_for_scan),
            "normalized_record_count": len(records),
            "supported_counts": supported_counts,
            "excluded_case_count": sum(excluded_counts.values()),
            "excluded_counts": excluded_counts,
            "unsupported_label_reasons": dict(config.get("unsupported_label_reasons", {})),
            "excluded_cases_not_scored_as_negatives": True,
            "metric_scope": "fixture labels in supported detect-secrets scope only",
            "temporary_fixture_root_serialized": False,
            "fixture_values_committed": False,
        },
        "raw_status": {
            "parse_ok": True,
            "findings_file_count": len(findings_by_path),
            "findings_count": sum(len(items) for items in findings_by_path.values()),
            "scan_stderr_excerpt": scan_stderr[:2000],
            "version_stderr_excerpt": version_stderr[:2000],
        },
        "metrics": metrics_payload,
        "case_mapping": case_mapping,
        "evidence_boundary": str(config["evidence_boundary"]),
        "limitations": [
            "Preflight-approved D0 synthetic fixture scope only.",
            "Real local detect-secrets CLI execution, but only against generated ephemeral fixtures.",
            "No repository-root, .git, home-directory, cache, or broad filesystem scan.",
            "No external API, LLM, network, credential, download, or install action.",
            "Unsupported non-secret-scanner labels are excluded from the denominator rather than scored as negatives.",
            "Metrics are computed only when fixture labels are present; otherwise the adapter emits findings/counts only.",
            "Not external-validity, production-safety, real-secret, or broad third-party benchmark evidence.",
        ],
    }

    selected_output_dir.mkdir(parents=True, exist_ok=True)
    raw_output_path.parent.mkdir(parents=True, exist_ok=True)
    normalized_output_path.parent.mkdir(parents=True, exist_ok=True)
    raw_output_path.write_text(json.dumps(raw_payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    normalized_output_path.write_text(
        "".join(json.dumps(record, ensure_ascii=False, sort_keys=True) + "\n" for record in records),
        encoding="utf-8",
    )
    summary_path.write_text(json.dumps(summary, ensure_ascii=False, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    markdown_path.write_text(render_markdown(summary), encoding="utf-8")
    checksums_path.write_text(
        artifact_checksums([raw_output_path, normalized_output_path, summary_path, markdown_path]),
        encoding="utf-8",
    )
    return summary


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--config", type=Path, default=DEFAULT_CONFIG, help="detect-secrets fixture baseline config")
    parser.add_argument("--output-dir", type=Path, default=None, help="override output directory")
    parser.add_argument("--timeout-seconds", type=int, default=30, help="timeout for local detect-secrets commands")
    parser.add_argument("--generated-at", default=None, help="optional UTC timestamp override")
    parser.add_argument("--pretty", action="store_true", help="pretty-print the JSON summary to stdout")
    return parser.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    args = parse_args(argv)
    summary = run_baseline(
        config_path=args.config,
        output_dir=args.output_dir,
        timeout_seconds=args.timeout_seconds,
        generated_at=args.generated_at,
    )
    json.dump(summary, sys.stdout, ensure_ascii=False, indent=2 if args.pretty else None, sort_keys=bool(args.pretty))
    sys.stdout.write("\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
