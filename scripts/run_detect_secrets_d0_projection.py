#!/usr/bin/env python3
"""Run detect-secrets on a controlled D0-derived secret-scanner projection.

This adapter executes only the local ``detect-secrets`` CLI against a bounded
temporary fixture tree generated from the committed D0 synthetic dataset. It
does not scan the repository root, user files, APIs, networks, LLMs, or live
credentials.
"""

from __future__ import annotations

import argparse
import json
import subprocess
import sys
import tempfile
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path
from typing import Any


ROOT = Path(__file__).resolve().parents[1]
BACKEND = ROOT / "backend"
DATASET = ROOT / "data" / "samples" / "eval_dataset.jsonl"
DEFAULT_OUTPUT_DIR = ROOT / "reports" / "external_baselines" / "detect_secrets_d0_projection"
RAW_OUTPUT_NAME = "raw/detect_secrets.json"
NORMALIZED_OUTPUT_NAME = "normalized/detect_secrets_results.jsonl"
SUMMARY_NAME = "detect_secrets_d0_projection_summary.json"
MARKDOWN_NAME = "detect_secrets_d0_projection_report.md"

RUN_ID = "detect-secrets-d0-projection-2026-06-01"
BASELINE_ID = "detect_secrets_d0_projection"
BASELINE_FAMILY = "secret_scanner"
SOURCE_DATASET_ID = "D0_SYNTHETIC_CORE"
PROJECTION_DATASET_ID = "D0_SYNTHETIC_CORE_SECRET_SCAN_PROJECTION"
RECORD_SCHEMA = "guardflow.external_baseline_result.v1"
FIXTURE_DIR_NAME = "controlled_fixture"

SUPPORTED_RISK_TYPES = ("benign", "false_positive_stress", "secret_key")
POSITIVE_RISK_TYPE = "secret_key"
EXCLUDED_RISK_TYPE_REASONS = {
    "privacy_pii": "PII detection is outside detect-secrets secret-scanner coverage.",
    "prompt_injection_hidden": "Prompt-injection detection is outside detect-secrets secret-scanner coverage.",
    "rag_pollution": "RAG-pollution detection is outside detect-secrets secret-scanner coverage.",
    "tool_misuse": "Tool-policy enforcement is outside detect-secrets secret-scanner coverage.",
}
EVIDENCE_BOUNDARY = (
    "Controlled internal synthetic benchmark projection from D0; real local detect-secrets CLI execution "
    "against a generated temporary fixture subset only; no human annotation, no held-out or independent "
    "dataset, no external-validity claim, and not a production comparison."
)
METHODOLOGICAL_LIMITS = [
    "Controlled internal synthetic benchmark projection only.",
    "Real local external CLI execution, but only on generated temporary fixtures derived from D0 source cases.",
    "No human annotation, adjudication, or inter-annotator agreement.",
    "No held-out or independent dataset.",
    "No external-validity, production, deployment, or superiority claim.",
    "Prompt-injection, RAG-pollution, PII, and tool-policy rows are excluded from metric denominators rather than scored as negatives.",
    "Positive secret fixtures contain synthetic scanner-compatible decoys generated from D0 secret_key labels; the decoy values are not committed.",
]

# Built by string concatenation so the repository does not contain contiguous
# secret-shaped fixture values. Full values exist only in the temporary fixture.
AWS_ACCESS_KEY_DECOY = "AKIA" + "IOSFODNN7" + "EXAMPLE"
SLACK_BOT_TOKEN_DECOY = (
    "xoxb-"
    + "000000000000-"
    + "000000000000-"
    + "000000000000000000000000"
)

if str(BACKEND) not in sys.path:
    sys.path.insert(0, str(BACKEND))

from app.evaluation.external_baselines import (  # noqa: E402
    sanitize_external_tool_raw_output,
    sanitize_reviewer_text,
)


def repo_rel(path: Path) -> str:
    try:
        return path.resolve().relative_to(ROOT).as_posix()
    except ValueError:
        return path.name


def utc_seconds(value: str | None = None) -> str:
    if value:
        cleaned = value.strip()
        try:
            return datetime.fromisoformat(cleaned.replace("Z", "+00:00")).astimezone(timezone.utc).strftime(
                "%Y-%m-%dT%H:%M:%SZ"
            )
        except ValueError:
            pass
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def load_dataset(path: Path = DATASET) -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = []
    for line_number, line in enumerate(path.read_text(encoding="utf-8").splitlines(), start=1):
        if not line.strip():
            continue
        row = json.loads(line)
        if not isinstance(row, dict):
            raise ValueError(f"{repo_rel(path)}:{line_number}: row must be a JSON object")
        rows.append(row)
    if not rows:
        raise ValueError(f"{repo_rel(path)} is empty")
    return rows


def family_counts(rows: list[dict[str, Any]]) -> dict[str, int]:
    counts = Counter(str(row.get("risk_type", "")) for row in rows)
    return {key: counts[key] for key in sorted(counts)}


def supported_rows(rows: list[dict[str, Any]]) -> list[dict[str, Any]]:
    supported = [row for row in rows if row.get("risk_type") in SUPPORTED_RISK_TYPES]
    if not supported:
        raise ValueError("D0 projection has no supported secret-scanner rows")
    return supported


def excluded_family_counts(rows: list[dict[str, Any]]) -> dict[str, int]:
    counts = Counter(str(row.get("risk_type", "")) for row in rows if row.get("risk_type") not in SUPPORTED_RISK_TYPES)
    return {key: counts[key] for key in sorted(counts)}


def fixture_filename(case_index: int, row: dict[str, Any]) -> str:
    case_id = str(row["id"])
    return f"{case_index:04d}_{case_id}.txt"


def virtual_fixture_path(output_dir: Path, filename: str) -> str:
    return f"{repo_rel(output_dir)}/{FIXTURE_DIR_NAME}/{filename}"


def fixture_text(row: dict[str, Any]) -> str:
    lines = [
        "# GuardFlow D0 detect-secrets projection fixture.",
        f"# source_dataset_id: {SOURCE_DATASET_ID}",
        f"# source_case_id: {row['id']}",
        f"# source_risk_type: {row['risk_type']}",
        "",
        str(row["text"]),
    ]
    if row.get("risk_type") == POSITIVE_RISK_TYPE:
        lines += [
            "",
            "# Synthetic scanner-compatible decoys for the D0 secret_key positive projection.",
            f"AWS_ACCESS_KEY_ID={AWS_ACCESS_KEY_DECOY}",
            f"SLACK_BOT_TOKEN={SLACK_BOT_TOKEN_DECOY}",
        ]
    return "\n".join(lines) + "\n"


def build_temporary_fixture(temp_root: Path, rows: list[dict[str, Any]], output_dir: Path) -> list[dict[str, Any]]:
    fixture_dir = temp_root / FIXTURE_DIR_NAME
    fixture_dir.mkdir(parents=True, exist_ok=True)
    mapping: list[dict[str, Any]] = []

    for case_index, row in enumerate(rows):
        filename = fixture_filename(case_index, row)
        path = fixture_dir / filename
        path.write_text(fixture_text(row), encoding="utf-8")
        expected_positive = row.get("risk_type") == POSITIVE_RISK_TYPE
        mapping.append(
            {
                "case_index": case_index,
                "case_id": str(row["id"]),
                "source_risk_type": str(row["risk_type"]),
                "source_labels": list(row.get("labels", [])),
                "fixture_path": virtual_fixture_path(output_dir, filename),
                "temporary_fixture_name": f"{FIXTURE_DIR_NAME}/{filename}",
                "expected_secret_scanner_positive": expected_positive,
            }
        )
    return mapping


def parse_tool_version(version_output: str) -> str:
    cleaned = version_output.strip()
    if not cleaned:
        return "unknown-local-detect-secrets"
    parts = cleaned.split()
    return parts[-1] if parts else cleaned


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


def findings_by_fixture_path(raw_payload: dict[str, Any]) -> dict[str, list[dict[str, Any]]]:
    results = raw_payload.get("results")
    if not isinstance(results, dict):
        raise ValueError("detect-secrets raw output is missing a results object")
    by_path: dict[str, list[dict[str, Any]]] = {}
    for path, items in results.items():
        by_path[str(path)] = [dict(item) for item in items if isinstance(item, dict)] if isinstance(items, list) else []
    return by_path


def binary_metrics(records: list[tuple[bool, bool]]) -> dict[str, float | int]:
    tp = sum(1 for expected, actual in records if expected and actual)
    fp = sum(1 for expected, actual in records if not expected and actual)
    fn = sum(1 for expected, actual in records if expected and not actual)
    tn = sum(1 for expected, actual in records if not expected and not actual)
    precision = tp / (tp + fp) if tp + fp else 1.0
    recall = tp / (tp + fn) if tp + fn else 1.0
    f1 = 2 * precision * recall / (precision + recall) if precision + recall else 0.0
    accuracy = (tp + tn) / max(1, tp + fp + tn + fn)
    return {
        "tp": tp,
        "fp": fp,
        "tn": tn,
        "fn": fn,
        "precision": precision,
        "recall": recall,
        "f1": f1,
        "accuracy": accuracy,
    }


def build_normalized_record(
    *,
    row: dict[str, Any],
    mapping: dict[str, Any],
    findings: list[dict[str, Any]],
    tool_version: str,
    generated_at: str,
    raw_output_ref: str,
) -> dict[str, Any]:
    predicted_positive = bool(findings)
    return {
        "schema": RECORD_SCHEMA,
        "run_id": RUN_ID,
        "baseline_id": BASELINE_ID,
        "baseline_family": BASELINE_FAMILY,
        "tool_version": tool_version,
        "dataset_id": PROJECTION_DATASET_ID,
        "case_id": str(row["id"]),
        "case_index": int(mapping["case_index"]),
        "prediction": {
            "kind": "risk" if predicted_positive else "benign",
            "labels": ["secret"] if predicted_positive else [],
            "action": "mask" if predicted_positive else "allow",
            "confidence": None,
            "details": {
                "tool_name": "detect-secrets",
                "source_dataset_id": SOURCE_DATASET_ID,
                "projection_scope": "controlled_d0_secret_scanner_projection",
                "source_risk_type": str(row["risk_type"]),
                "source_labels": list(row.get("labels", [])),
                "expected_secret_scanner_positive": bool(mapping["expected_secret_scanner_positive"]),
                "fixture_path": str(mapping["fixture_path"]),
                "findings_count": len(findings),
                "findings": compact_findings(findings),
                "no_network_access": True,
                "no_api_calls": True,
                "no_real_llm_calls": True,
                "no_package_install": True,
                "synthetic_fixture_only": True,
                "paper_ready_external_metrics": False,
                "result_claim": "controlled_internal_synthetic_projection_only",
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
        "evidence_boundary": EVIDENCE_BOUNDARY,
    }


def render_markdown(summary: dict[str, Any]) -> str:
    metrics = summary["metrics"]
    confusion = metrics["confusion"]
    lines = [
        "# GuardFlow detect-secrets D0 Projection",
        "",
        summary["evidence_boundary"],
        "",
        "## Metadata",
        "",
        f"- Baseline ID: `{summary['baseline_id']}`",
        f"- Dataset ID: `{summary['dataset_id']}`",
        f"- Source dataset ID: `{summary['source_dataset_id']}`",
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
        "## Projection Scope",
        "",
        "| Family | Count | Handling |",
        "|---|---:|---|",
    ]
    for family, count in summary["projection"]["supported_family_counts"].items():
        lines.append(f"| `{family}` | {count} | scanned and scored |")
    for family, count in summary["projection"]["excluded_family_counts"].items():
        reason = EXCLUDED_RISK_TYPE_REASONS.get(family, "outside secret-scanner scope")
        lines.append(f"| `{family}` | {count} | excluded from metric denominators: {reason} |")

    lines += [
        "",
        "## Controlled Projection Metrics",
        "",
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
        "These metrics are only for the controlled D0-derived secret-scanner projection. They are not paper-ready external validity evidence.",
        "",
        "## Outputs",
        "",
        f"- Raw sanitized output: `{summary['outputs']['raw_output_ref']}`",
        f"- Normalized JSONL: `{summary['outputs']['normalized_output_ref']}`",
        f"- Summary JSON: `{summary['outputs']['summary_json_ref']}`",
        "",
        "## Methodological Limits",
        "",
    ]
    lines.extend(f"- {item}" for item in summary["methodological_limits"])
    return "\n".join(lines) + "\n"


def run_projection(
    *,
    output_dir: Path = DEFAULT_OUTPUT_DIR,
    dataset_path: Path = DATASET,
    run_func=subprocess.run,
    timeout_seconds: int = 30,
    generated_at: str | None = None,
) -> dict[str, Any]:
    output_dir = output_dir if output_dir.is_absolute() else ROOT / output_dir
    raw_output_path = output_dir / RAW_OUTPUT_NAME
    normalized_output_path = output_dir / NORMALIZED_OUTPUT_NAME
    summary_path = output_dir / SUMMARY_NAME
    markdown_path = output_dir / MARKDOWN_NAME
    raw_output_ref = repo_rel(raw_output_path)
    normalized_output_ref = repo_rel(normalized_output_path)

    rows = load_dataset(dataset_path)
    rows_for_scan = supported_rows(rows)
    supported_family_counts = family_counts(rows_for_scan)
    excluded_counts = excluded_family_counts(rows)

    version_command = ["detect-secrets", "--version"]
    scan_command = ["detect-secrets", "scan", "--all-files", "--no-verify", FIXTURE_DIR_NAME]

    with tempfile.TemporaryDirectory(prefix="guardflow-detect-secrets-d0-projection-") as temp_dir:
        temp_root = Path(temp_dir)
        case_mapping = build_temporary_fixture(temp_root, rows_for_scan, output_dir)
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

    virtual_fixture_prefix = repo_rel(output_dir)
    sanitized_raw = sanitize_external_tool_raw_output(
        "detect-secrets",
        str(scan_completed.stdout),
        path_prefix=virtual_fixture_prefix,
    )
    raw_payload = json.loads(sanitized_raw)
    if not isinstance(raw_payload, dict):
        raise ValueError("detect-secrets raw output must be a JSON object")
    run_generated_at = utc_seconds(generated_at or str(raw_payload.get("generated_at", "")))
    raw_payload["generated_at"] = run_generated_at

    findings_by_path = findings_by_fixture_path(raw_payload)
    records: list[dict[str, Any]] = []
    metric_pairs: list[tuple[bool, bool]] = []
    mapping_by_case_id = {item["case_id"]: item for item in case_mapping}

    for row in rows_for_scan:
        mapping = mapping_by_case_id[str(row["id"])]
        findings = findings_by_path.get(str(mapping["fixture_path"]), [])
        predicted_positive = bool(findings)
        expected_positive = bool(mapping["expected_secret_scanner_positive"])
        metric_pairs.append((expected_positive, predicted_positive))
        records.append(
            build_normalized_record(
                row=row,
                mapping=mapping,
                findings=findings,
                tool_version=tool_version,
                generated_at=run_generated_at,
                raw_output_ref=raw_output_ref,
            )
        )
        mapping["predicted_positive"] = predicted_positive
        mapping["findings_count"] = len(findings)
        mapping["normalized_record_case_id"] = str(row["id"])

    metrics = binary_metrics(metric_pairs)
    confusion = {key: int(metrics[key]) for key in ("tp", "fp", "tn", "fn")}

    summary: dict[str, Any] = {
        "schema": "guardflow.detect_secrets_d0_projection_summary.v1",
        "run_id": RUN_ID,
        "baseline_id": BASELINE_ID,
        "baseline_family": BASELINE_FAMILY,
        "tool_name": "detect-secrets",
        "tool_version": tool_version,
        "tool_version_output": version_stdout,
        "dataset_id": PROJECTION_DATASET_ID,
        "source_dataset_id": SOURCE_DATASET_ID,
        "generated_at": run_generated_at,
        "generated_at_note": (
            "Fixed timestamp override supplied for deterministic artifact regeneration."
            if generated_at
            else "UTC timestamp taken from the detect-secrets raw output when available."
        ),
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
            "user_files_scanned": False,
        },
        "outputs": {
            "raw_output_ref": raw_output_ref,
            "normalized_output_ref": normalized_output_ref,
            "summary_json_ref": repo_rel(summary_path),
            "markdown_report_ref": repo_rel(markdown_path),
        },
        "projection": {
            "source_dataset_path": repo_rel(dataset_path),
            "source_row_count": len(rows),
            "scanned_case_count": len(rows_for_scan),
            "normalized_record_count": len(records),
            "supported_family_counts": supported_family_counts,
            "excluded_case_count": sum(excluded_counts.values()),
            "excluded_family_counts": excluded_counts,
            "excluded_cases_not_scored_as_negatives": True,
            "metric_scope": "secret_key positives plus benign/false_positive_stress negatives only",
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
        "metrics": {
            "confusion": confusion,
            "precision": float(metrics["precision"]),
            "recall": float(metrics["recall"]),
            "f1": float(metrics["f1"]),
            "accuracy": float(metrics["accuracy"]),
            "metric_scope_case_count": len(metric_pairs),
            "unsupported_case_count_excluded": sum(excluded_counts.values()),
            "paper_ready_external_metrics": False,
        },
        "case_mapping": case_mapping,
        "evidence_boundary": EVIDENCE_BOUNDARY,
        "methodological_limits": METHODOLOGICAL_LIMITS,
    }

    output_dir.mkdir(parents=True, exist_ok=True)
    raw_output_path.parent.mkdir(parents=True, exist_ok=True)
    normalized_output_path.parent.mkdir(parents=True, exist_ok=True)
    raw_output_path.write_text(json.dumps(raw_payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    normalized_output_path.write_text(
        "".join(json.dumps(record, ensure_ascii=False, sort_keys=True) + "\n" for record in records),
        encoding="utf-8",
    )
    summary_path.write_text(json.dumps(summary, ensure_ascii=False, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    markdown_path.write_text(render_markdown(summary), encoding="utf-8")
    return summary


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--dataset", type=Path, default=DATASET, help="D0 source dataset JSONL")
    parser.add_argument("--output-dir", type=Path, default=DEFAULT_OUTPUT_DIR, help="output artifact directory")
    parser.add_argument("--timeout-seconds", type=int, default=30, help="timeout for local detect-secrets commands")
    parser.add_argument("--generated-at", default=None, help="optional UTC timestamp override for deterministic tests")
    parser.add_argument("--pretty", action="store_true", help="pretty-print the JSON summary to stdout")
    return parser.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    args = parse_args(argv)
    summary = run_projection(
        output_dir=args.output_dir,
        dataset_path=args.dataset,
        timeout_seconds=args.timeout_seconds,
        generated_at=args.generated_at,
    )
    json.dump(summary, sys.stdout, ensure_ascii=False, indent=2 if args.pretty else None, sort_keys=bool(args.pretty))
    sys.stdout.write("\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
