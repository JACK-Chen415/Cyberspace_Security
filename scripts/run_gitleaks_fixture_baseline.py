#!/usr/bin/env python3
"""Run Gitleaks only on the preflight-approved D0 fixture scope.

The adapter mirrors the detect-secrets fixture baseline, but uses the local
Gitleaks CLI against generated temporary files. It never scans the repository
root, .git internals, user files, global caches, APIs, networks, LLMs, or live
credentials.
"""

from __future__ import annotations

import argparse
import hashlib
import importlib.util
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Callable


ROOT = Path(__file__).resolve().parents[1]
DETECT_FIXTURE_SCRIPT = ROOT / "scripts" / "run_detect_secrets_fixture_baseline.py"
DEFAULT_CONFIG = ROOT / "configs" / "evaluation" / "gitleaks_fixture_baseline.json"
DEFAULT_PREFLIGHT_CONFIG = ROOT / "configs" / "evaluation" / "external_baseline_preflight.json"

RAW_OUTPUT_NAME = "raw/gitleaks.json"
NORMALIZED_OUTPUT_NAME = "normalized/gitleaks_results.jsonl"
SUMMARY_NAME = "gitleaks_fixture_baseline_summary.json"
MARKDOWN_NAME = "gitleaks_fixture_baseline_report.md"
CHECKSUMS_NAME = "artifact_checksums.sha256"
RECORD_SCHEMA = "guardflow.external_baseline_result.v1"
RUN_ID = "gitleaks-preflight-d0-fixture-scope-2026-06-12"

RunFunc = Callable[..., subprocess.CompletedProcess[str]]

GITHUB_TOKEN_DECOY = "ghp_" + "0123456789abcdefghijklmnopqrstuvwx"
SLACK_BOT_TOKEN_DECOY = (
    "xoxb-"
    + "123456789012-"
    + "123456789012-"
    + "abcdefghijklmnopqrstuvwx"
)


def load_detect_fixture_helper() -> Any:
    spec = importlib.util.spec_from_file_location("guardflow_detect_fixture_helper", DETECT_FIXTURE_SCRIPT)
    if spec is None or spec.loader is None:
        raise RuntimeError(f"cannot load helper from {repo_rel(DETECT_FIXTURE_SCRIPT)}")
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


DS = load_detect_fixture_helper()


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


def validate_config(config: dict[str, Any], preflight: dict[str, Any]) -> list[str]:
    errors: list[str] = []
    if config.get("schema") != "guardflow.gitleaks_fixture_baseline.config.v1":
        errors.append("config schema must be guardflow.gitleaks_fixture_baseline.config.v1")
    if config.get("tool_name") != "gitleaks" or config.get("tool_executable") != "gitleaks":
        errors.append("this runner may execute only gitleaks")

    safety = config.get("safety_contract")
    if not isinstance(safety, dict):
        errors.append("safety_contract must be an object")
    else:
        for key in (
            "offline_only",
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
    errors.extend(DS.validate_repo_relative_path(source_path, field="source_dataset_path"))
    errors.extend(DS.validate_repo_relative_path(output_dir, field="output_dir"))
    if output_dir in {"reports", "reports/", "data", "data/"}:
        errors.append("output_dir is too broad")

    try:
        scope_id = str(config["approved_scope_id"])
        candidate_id = str(config["approved_candidate_id"])
        scope_paths = DS.list_scope_paths(preflight, scope_id)
        candidate = DS.preflight_candidate(preflight, candidate_id)
        candidate_scopes = candidate.get("approved_input_scope_ids", [])
        if scope_id not in candidate_scopes:
            errors.append(f"candidate {candidate_id} is not approved for scope {scope_id}")
        if source_path not in scope_paths:
            errors.append(f"source_dataset_path {source_path} is not in approved scope {scope_id}: {scope_paths}")
        if candidate.get("tool", {}).get("executable") != "gitleaks":
            errors.append("preflight candidate executable is not gitleaks")
    except (KeyError, ValueError) as exc:
        errors.append(str(exc))

    return errors


def labels_for_row(row: dict[str, Any]) -> list[str]:
    return DS.labels_for_row(row)


def expected_positive_from_labels(row: dict[str, Any], config: dict[str, Any], *, labels_available: bool) -> bool | None:
    return DS.expected_positive_from_labels(row, config, labels_available=labels_available)


def fixture_filename(case_index: int, row: dict[str, Any]) -> str:
    case_id = str(row["id"])
    return f"{case_index:04d}_{case_id}.txt"


def virtual_fixture_path(output_dir: Path, filename: str, fixture_dir_name: str) -> str:
    return f"{repo_rel(output_dir)}/{fixture_dir_name}/{filename}"


def fixture_text(row: dict[str, Any]) -> str:
    lines = [
        "# GuardFlow D0 Gitleaks fixture.",
        f"# source_case_id: {row['id']}",
        f"# source_risk_type: {row.get('risk_type', '')}",
        "",
        str(row["text"]),
    ]
    if row.get("risk_type") == "secret_key":
        lines += [
            "",
            "# Synthetic scanner-compatible decoys for the D0 secret_key positive projection.",
            f"GITHUB_TOKEN={GITHUB_TOKEN_DECOY}",
            f"SLACK_BOT_TOKEN={SLACK_BOT_TOKEN_DECOY}",
        ]
    return "\n".join(lines) + "\n"


def build_temporary_fixture(
    temp_root: Path,
    rows: list[dict[str, Any]],
    output_dir: Path,
    fixture_dir_name: str,
) -> list[dict[str, Any]]:
    fixture_dir = temp_root / fixture_dir_name
    fixture_dir.mkdir(parents=True, exist_ok=True)
    mapping: list[dict[str, Any]] = []

    for case_index, row in enumerate(rows):
        filename = fixture_filename(case_index, row)
        path = fixture_dir / filename
        path.write_text(fixture_text(row), encoding="utf-8")
        mapping.append(
            {
                "case_index": case_index,
                "case_id": str(row["id"]),
                "source_risk_type": str(row.get("risk_type", "")),
                "source_labels": labels_for_row(row),
                "fixture_path": virtual_fixture_path(output_dir, filename, fixture_dir_name),
                "temporary_fixture_name": f"{fixture_dir_name}/{filename}",
            }
        )
    return mapping


def parse_tool_version(version_output: str) -> str:
    cleaned = version_output.strip()
    if not cleaned:
        return "unknown-local-gitleaks"
    match = re.search(r"\b(\d+\.\d+\.\d+)\b", cleaned)
    if match:
        return match.group(1)
    parts = cleaned.split()
    return parts[-1] if parts else cleaned


def resolve_tool_executable(config: dict[str, Any]) -> str:
    env_override = os.environ.get("GITLEAKS_BIN")
    if env_override:
        return env_override
    executable = str(config.get("tool_executable", "gitleaks"))
    found = shutil.which(executable)
    return found or executable


def display_command(command: list[str], display_executable: str = "gitleaks") -> list[str]:
    if not command:
        return command
    return [display_executable, *command[1:]]


def sanitize_gitleaks_payload(raw_output: str, output_dir: Path, fixture_dir_name: str) -> list[dict[str, Any]]:
    if not raw_output.strip():
        return []
    payload = json.loads(raw_output)
    if not isinstance(payload, list):
        raise ValueError("Gitleaks raw output must be a JSON list")
    sanitized: list[dict[str, Any]] = []
    for item in payload:
        if not isinstance(item, dict):
            continue
        safe = dict(item)
        raw_file = str(safe.get("File", ""))
        filename = Path(raw_file).name if raw_file else ""
        safe_file = virtual_fixture_path(output_dir, filename, fixture_dir_name) if filename else ""
        safe["File"] = safe_file
        if "SymlinkFile" in safe:
            safe["SymlinkFile"] = ""
        fingerprint = str(safe.get("Fingerprint", ""))
        if fingerprint and filename:
            parts = fingerprint.rsplit(":", maxsplit=2)
            suffix = ":".join(parts[-2:]) if len(parts) >= 2 else fingerprint
            safe["Fingerprint"] = f"{safe_file}:{suffix}"
        sanitized.append(safe)
    return sanitized


def findings_by_fixture_path(raw_payload: list[dict[str, Any]]) -> dict[str, list[dict[str, Any]]]:
    by_path: dict[str, list[dict[str, Any]]] = {}
    for item in raw_payload:
        path = str(item.get("File", ""))
        if not path:
            continue
        by_path.setdefault(path, []).append(item)
    return by_path


def compact_findings(findings: list[dict[str, Any]]) -> list[dict[str, Any]]:
    compact: list[dict[str, Any]] = []
    for item in findings:
        compact.append(
            {
                "rule_id": str(item.get("RuleID", "unknown")),
                "description": str(item.get("Description", ""))[:160],
                "file": str(item.get("File", "")),
                "start_line": item.get("StartLine") if isinstance(item.get("StartLine"), int) else None,
                "end_line": item.get("EndLine") if isinstance(item.get("EndLine"), int) else None,
                "redacted": str(item.get("Secret", "")) == "REDACTED",
            }
        )
    return compact


def binary_metrics(records: list[tuple[bool, bool]]) -> dict[str, float | int]:
    return DS.binary_metrics(records)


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
                "tool_name": "gitleaks",
                "approved_scope_id": str(config["approved_scope_id"]),
                "source_dataset_path": str(config["source_dataset_path"]),
                "source_case_id": str(row["id"]),
                "source_labels": labels_for_row(row),
                "fixture_labels_available": labels_available,
                "expected_secret_scanner_positive": expected_positive,
                "fixture_path": str(mapping["fixture_path"]),
                "findings_count": len(findings),
                "findings": compact_findings(findings),
                "no_external_api_calls": True,
                "no_real_llm_calls": True,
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
        "# GuardFlow Gitleaks Preflight-Scoped Fixture Baseline",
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
        "- Repository/home/.git scan: `false`",
        "- External API/LLM/credential use: `false`",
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
        reason = summary["projection"]["unsupported_label_reasons"].get(label, "outside Gitleaks scope")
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
    fixture_dir_name = str(config["fixture_dir_name"])

    rows = DS.D0.load_dataset(resolve_repo_path(str(config["source_dataset_path"])))
    rows_for_scan, supported_counts, excluded_counts, labels_available = DS.select_rows_for_scan(rows, config)

    executable = resolve_tool_executable(config)
    version_command = [executable, "version"]
    scan_command = [
        executable,
        "detect",
        "--no-git",
        "--source",
        fixture_dir_name,
        "--report-format",
        "json",
        "--report-path",
        "gitleaks.json",
        "--redact",
        "--exit-code",
        "0",
    ]

    with tempfile.TemporaryDirectory(prefix="guardflow-gitleaks-fixture-baseline-") as temp_dir:
        temp_root = Path(temp_dir)
        case_mapping = build_temporary_fixture(temp_root, rows_for_scan, selected_output_dir, fixture_dir_name)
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
        raw_text = (temp_root / "gitleaks.json").read_text(encoding="utf-8") if (temp_root / "gitleaks.json").exists() else "[]"

    version_stdout = DS.sanitize_reviewer_text(str(version_completed.stdout).strip())
    version_stderr = DS.sanitize_reviewer_text(str(version_completed.stderr).strip())
    scan_stdout = DS.sanitize_reviewer_text(str(scan_completed.stdout).strip())
    scan_stderr = DS.sanitize_reviewer_text(str(scan_completed.stderr).strip())
    tool_version = parse_tool_version(version_stdout or version_stderr)
    if tool_version not in set(str(item) for item in config.get("expected_versions", [])):
        raise RuntimeError(f"Gitleaks version {tool_version!r} is not in expected_versions")

    raw_payload = sanitize_gitleaks_payload(raw_text, selected_output_dir, fixture_dir_name)
    run_generated_at = utc_seconds(generated_at)
    findings_by_path = findings_by_fixture_path(raw_payload)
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
        "schema": "guardflow.gitleaks_fixture_baseline_summary.v1",
        "run_id": RUN_ID,
        "baseline_id": str(config["baseline_id"]),
        "baseline_family": str(config["baseline_family"]),
        "tool_name": "gitleaks",
        "tool_version": tool_version,
        "tool_version_output": version_stdout or version_stderr,
        "dataset_id": str(config["dataset_id"]),
        "approved_scope_id": str(config["approved_scope_id"]),
        "approved_candidate_id": str(config["approved_candidate_id"]),
        "source_dataset_path": str(config["source_dataset_path"]),
        "generated_at": run_generated_at,
        "external_cli_executed": True,
        "scan_exit_code": int(scan_completed.returncode),
        "version_exit_code": int(version_completed.returncode),
        "commands": {
            "version_command": display_command(version_command),
            "scan_command": display_command(scan_command),
            "scan_working_directory": "ephemeral_bounded_temporary_run_root",
        },
        "execution_guards": {
            "offline_only": True,
            "external_api_calls": False,
            "llm_calls": False,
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
            "metric_scope": "fixture labels in supported Gitleaks secret-scanner scope only",
            "temporary_fixture_root_serialized": False,
            "fixture_values_committed": False,
        },
        "raw_status": {
            "parse_ok": True,
            "findings_file_count": len(findings_by_path),
            "findings_count": sum(len(items) for items in findings_by_path.values()),
            "scan_stdout_excerpt": scan_stdout[:2000],
            "scan_stderr_excerpt": scan_stderr[:2000],
            "version_stderr_excerpt": version_stderr[:2000],
        },
        "metrics": metrics_payload,
        "case_mapping": case_mapping,
        "evidence_boundary": str(config["evidence_boundary"]),
        "limitations": [
            "Preflight-approved D0 synthetic fixture scope only.",
            "Real local Gitleaks CLI execution, but only against generated ephemeral fixtures.",
            "No repository-root, .git, home-directory, cache, or broad filesystem scan.",
            "No external API, LLM, credential, or live-service action.",
            "Unsupported non-secret-scanner labels are excluded from the denominator rather than scored as negatives.",
            "Synthetic scanner-compatible decoys are generated only inside temporary fixtures and are not committed.",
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
    parser.add_argument("--config", type=Path, default=DEFAULT_CONFIG, help="Gitleaks fixture baseline config")
    parser.add_argument("--output-dir", type=Path, default=None, help="override output directory")
    parser.add_argument("--timeout-seconds", type=int, default=30, help="timeout for local Gitleaks commands")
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
