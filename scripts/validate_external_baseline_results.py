#!/usr/bin/env python3
"""Validate normalized GuardFlow external-baseline JSONL records.

This validator is intentionally stdlib-only. It checks the committed contract
and cross-field safety rules, but it never runs external tools, scans datasets,
calls APIs, installs packages, or computes benchmark metrics.
"""

from __future__ import annotations

import argparse
import json
import re
import sys
import tempfile
from datetime import datetime, timezone
from pathlib import Path
from typing import Any


ROOT = Path(__file__).resolve().parents[1]
DEFAULT_SCHEMA = ROOT / "configs" / "evaluation" / "external_baseline_result_schema.json"
DEFAULT_EXAMPLE_PATH = Path(tempfile.gettempdir()) / "guardflow_external_baseline_results.example.jsonl"
EXPECTED_RECORD_SCHEMA = "guardflow.external_baseline_result.v1"

REQUIRED_FIELDS = {
    "schema",
    "run_id",
    "baseline_id",
    "baseline_family",
    "tool_version",
    "dataset_id",
    "case_id",
    "case_index",
    "prediction",
    "score",
    "raw_output_ref",
    "unsupported_capability",
    "execution_status",
    "latency_ms",
    "generated_at",
    "evidence_boundary",
}
ALLOWED_BASELINE_FAMILIES = {
    "secret_scanner",
    "pii_detector",
    "prompt_injection_detector",
    "llm_judge",
    "runtime_guardrail",
    "unsupported_capability",
}
ALLOWED_PREDICTION_KINDS = {"risk", "benign", "unsupported", "skipped", "error"}
ALLOWED_ACTIONS = {"allow", "mask", "confirm", "block", "unsupported", "skipped", "error"}
ALLOWED_UNSUPPORTED_STATUSES = {"supported", "unsupported", "not_applicable"}
ALLOWED_EXECUTION_STATUSES = {"predicted", "unsupported", "skipped", "error", "parse_error"}
TOKEN_RE = re.compile(r"^[A-Za-z0-9_.:-]+$")
UTC_TIMESTAMP_RE = re.compile(r"^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}Z$")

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
FORBIDDEN_EXAMPLE_CLAIM_KEYS = {
    "accuracy",
    "aggregate_score",
    "auc",
    "auprc",
    "auroc",
    "benchmark_metric",
    "benchmark_score",
    "confusion_matrix",
    "f1",
    "false_negative",
    "false_positive",
    "fn",
    "fp",
    "metric",
    "metric_name",
    "metric_value",
    "metrics",
    "paper_ready_metric",
    "precision",
    "recall",
    "support",
    "tn",
    "tp",
    "true_negative",
    "true_positive",
}


def repo_rel(path: Path, root: Path = ROOT) -> str:
    try:
        return str(path.relative_to(root))
    except ValueError:
        return str(path)


def load_schema(path: Path) -> dict[str, Any]:
    payload = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(payload, dict):
        raise ValueError(f"{repo_rel(path)} must contain a JSON object")
    required = set(payload.get("required", []))
    if not REQUIRED_FIELDS.issubset(required):
        missing = sorted(REQUIRED_FIELDS - required)
        raise ValueError(f"{repo_rel(path)} schema is missing required contract fields: {missing}")
    return payload


def iter_jsonl(path: Path) -> tuple[list[dict[str, Any]], list[str]]:
    records: list[dict[str, Any]] = []
    errors: list[str] = []
    for line_number, line in enumerate(path.read_text(encoding="utf-8").splitlines(), start=1):
        if not line.strip():
            continue
        try:
            record = json.loads(line)
        except json.JSONDecodeError as exc:
            errors.append(f"line {line_number}: invalid JSON: {exc}")
            continue
        if not isinstance(record, dict):
            errors.append(f"line {line_number}: record must be a JSON object")
            continue
        records.append(record)
    if not records:
        errors.append("results JSONL contains no records")
    return records, errors


def validate_results(path: Path, schema_path: Path = DEFAULT_SCHEMA, example_mode: bool = False) -> list[str]:
    errors: list[str] = []
    try:
        load_schema(schema_path)
    except (OSError, ValueError, json.JSONDecodeError) as exc:
        return [f"schema load failed: {exc}"]

    records, parse_errors = iter_jsonl(path)
    errors.extend(parse_errors)
    for index, record in enumerate(records, start=1):
        prefix = f"record {index}"
        errors.extend(validate_record(record, prefix))
        errors.extend(scan_value_safety(record, prefix))
        if example_mode or is_example_boundary(record):
            errors.extend(validate_example_boundary(record, prefix))
    return errors


def validate_record(record: dict[str, Any], prefix: str) -> list[str]:
    errors: list[str] = []
    missing = sorted(REQUIRED_FIELDS - set(record))
    if missing:
        errors.append(f"{prefix}: missing required fields: {missing}")
    extra = sorted(set(record) - REQUIRED_FIELDS)
    if extra:
        errors.append(f"{prefix}: unexpected fields: {extra}")

    if record.get("schema") != EXPECTED_RECORD_SCHEMA:
        errors.append(f"{prefix}: schema must be {EXPECTED_RECORD_SCHEMA}")
    for field in ("run_id", "baseline_id", "dataset_id"):
        value = record.get(field)
        if not isinstance(value, str) or not value or not TOKEN_RE.match(value):
            errors.append(f"{prefix}: {field} must be a non-empty stable token")
    if not isinstance(record.get("case_id"), str) or not record.get("case_id"):
        errors.append(f"{prefix}: case_id must be a non-empty string")
    if record.get("baseline_family") not in ALLOWED_BASELINE_FAMILIES:
        errors.append(f"{prefix}: baseline_family must be one of {sorted(ALLOWED_BASELINE_FAMILIES)}")
    if not isinstance(record.get("tool_version"), str) or not record.get("tool_version"):
        errors.append(f"{prefix}: tool_version must be a non-empty string")
    if not isinstance(record.get("case_index"), int) or record.get("case_index", -1) < 0:
        errors.append(f"{prefix}: case_index must be a non-negative integer")
    errors.extend(validate_prediction(record.get("prediction"), prefix))
    errors.extend(validate_unsupported_capability(record.get("unsupported_capability"), prefix))
    errors.extend(validate_nullable_unit_number(record.get("score"), f"{prefix}: score"))
    errors.extend(validate_nullable_nonnegative_number(record.get("latency_ms"), f"{prefix}: latency_ms"))
    errors.extend(validate_raw_output_ref(record.get("raw_output_ref"), prefix))
    if record.get("execution_status") not in ALLOWED_EXECUTION_STATUSES:
        errors.append(f"{prefix}: execution_status must be one of {sorted(ALLOWED_EXECUTION_STATUSES)}")
    if not isinstance(record.get("evidence_boundary"), str) or not record.get("evidence_boundary"):
        errors.append(f"{prefix}: evidence_boundary must be a non-empty string")
    if not is_utc_timestamp(record.get("generated_at")):
        errors.append(f"{prefix}: generated_at must be UTC ISO-8601 seconds format ending in Z")
    errors.extend(validate_cross_field_rules(record, prefix))
    return errors


def validate_prediction(value: Any, prefix: str) -> list[str]:
    errors: list[str] = []
    if not isinstance(value, dict):
        return [f"{prefix}: prediction must be an object"]
    required = {"kind", "labels", "action", "confidence", "details"}
    missing = sorted(required - set(value))
    if missing:
        errors.append(f"{prefix}: prediction missing required fields: {missing}")
    extra = sorted(set(value) - required)
    if extra:
        errors.append(f"{prefix}: prediction has unexpected fields: {extra}")
    if value.get("kind") not in ALLOWED_PREDICTION_KINDS:
        errors.append(f"{prefix}: prediction.kind must be one of {sorted(ALLOWED_PREDICTION_KINDS)}")
    labels = value.get("labels")
    if not isinstance(labels, list) or not all(isinstance(item, str) and item for item in labels):
        errors.append(f"{prefix}: prediction.labels must be a list of non-empty strings")
    elif len(labels) != len(set(labels)):
        errors.append(f"{prefix}: prediction.labels must not contain duplicates")
    if value.get("action") not in ALLOWED_ACTIONS:
        errors.append(f"{prefix}: prediction.action must be one of {sorted(ALLOWED_ACTIONS)}")
    errors.extend(validate_nullable_unit_number(value.get("confidence"), f"{prefix}: prediction.confidence"))
    if not isinstance(value.get("details"), dict):
        errors.append(f"{prefix}: prediction.details must be an object")
    return errors


def validate_unsupported_capability(value: Any, prefix: str) -> list[str]:
    errors: list[str] = []
    if not isinstance(value, dict):
        return [f"{prefix}: unsupported_capability must be an object"]
    required = {"status", "capability", "reason"}
    missing = sorted(required - set(value))
    if missing:
        errors.append(f"{prefix}: unsupported_capability missing required fields: {missing}")
    extra = sorted(set(value) - required)
    if extra:
        errors.append(f"{prefix}: unsupported_capability has unexpected fields: {extra}")
    if value.get("status") not in ALLOWED_UNSUPPORTED_STATUSES:
        errors.append(f"{prefix}: unsupported_capability.status must be one of {sorted(ALLOWED_UNSUPPORTED_STATUSES)}")
    for field in ("capability", "reason"):
        field_value = value.get(field)
        if field_value is not None and not isinstance(field_value, str):
            errors.append(f"{prefix}: unsupported_capability.{field} must be string or null")
    return errors


def validate_nullable_unit_number(value: Any, label: str) -> list[str]:
    if value is None:
        return []
    if not isinstance(value, (int, float)) or isinstance(value, bool) or value < 0 or value > 1:
        return [f"{label} must be null or a number between 0 and 1"]
    return []


def validate_nullable_nonnegative_number(value: Any, label: str) -> list[str]:
    if value is None:
        return []
    if not isinstance(value, (int, float)) or isinstance(value, bool) or value < 0:
        return [f"{label} must be null or a non-negative number"]
    return []


def validate_raw_output_ref(value: Any, prefix: str) -> list[str]:
    if value is None:
        return []
    if not isinstance(value, str) or not value:
        return [f"{prefix}: raw_output_ref must be null or a non-empty repo-relative string"]
    path = Path(value)
    if path.is_absolute() or ".." in path.parts:
        return [f"{prefix}: raw_output_ref must be repo-relative and must not contain '..'"]
    return []


def is_utc_timestamp(value: Any) -> bool:
    if not isinstance(value, str) or not UTC_TIMESTAMP_RE.match(value):
        return False
    try:
        datetime.strptime(value, "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=timezone.utc)
    except ValueError:
        return False
    return True


def validate_cross_field_rules(record: dict[str, Any], prefix: str) -> list[str]:
    errors: list[str] = []
    prediction = record.get("prediction") if isinstance(record.get("prediction"), dict) else {}
    unsupported = record.get("unsupported_capability") if isinstance(record.get("unsupported_capability"), dict) else {}
    execution_status = record.get("execution_status")

    if execution_status == "predicted":
        if prediction.get("kind") not in {"risk", "benign"}:
            errors.append(f"{prefix}: predicted records require prediction.kind risk or benign")
        if prediction.get("action") in {"unsupported", "skipped", "error"}:
            errors.append(f"{prefix}: predicted records require a concrete prediction action")
        if unsupported.get("status") != "supported":
            errors.append(f"{prefix}: predicted records require unsupported_capability.status=supported")
        if record.get("latency_ms") is None:
            errors.append(f"{prefix}: predicted records require latency_ms")
    elif execution_status == "unsupported":
        if prediction.get("kind") != "unsupported" or prediction.get("action") != "unsupported":
            errors.append(f"{prefix}: unsupported records require prediction.kind/action=unsupported")
        if record.get("score") is not None:
            errors.append(f"{prefix}: unsupported records must use score=null, not zero or a numeric prediction")
        if prediction.get("confidence") is not None:
            errors.append(f"{prefix}: unsupported records must use prediction.confidence=null")
        if prediction.get("labels") not in ([], None):
            errors.append(f"{prefix}: unsupported records must not carry prediction labels")
        if unsupported.get("status") != "unsupported":
            errors.append(f"{prefix}: unsupported records require unsupported_capability.status=unsupported")
    elif execution_status == "skipped":
        if prediction.get("kind") != "skipped" or prediction.get("action") != "skipped":
            errors.append(f"{prefix}: skipped records require prediction.kind/action=skipped")
        if record.get("score") is not None:
            errors.append(f"{prefix}: skipped records must use score=null, not zero or a numeric prediction")
        if prediction.get("confidence") is not None:
            errors.append(f"{prefix}: skipped records must use prediction.confidence=null")
        if prediction.get("labels") not in ([], None):
            errors.append(f"{prefix}: skipped records must not carry prediction labels")
        if unsupported.get("status") not in {"unsupported", "not_applicable"}:
            errors.append(f"{prefix}: skipped records require unsupported_capability.status unsupported or not_applicable")
    elif execution_status in {"error", "parse_error"}:
        if prediction.get("kind") != "error" or prediction.get("action") != "error":
            errors.append(f"{prefix}: error records require prediction.kind/action=error")
        if record.get("score") is not None:
            errors.append(f"{prefix}: error records must use score=null")
        if unsupported.get("status") != "not_applicable":
            errors.append(f"{prefix}: error records require unsupported_capability.status=not_applicable")
    return errors


def is_example_boundary(record: dict[str, Any]) -> bool:
    boundary = str(record.get("evidence_boundary", "")).lower()
    run_id = str(record.get("run_id", "")).lower()
    return "example" in boundary or "readiness" in boundary or "example" in run_id


def validate_example_boundary(record: dict[str, Any], prefix: str) -> list[str]:
    errors: list[str] = []
    for path, key, value in walk_values(record):
        if key is not None and key.lower() in FORBIDDEN_EXAMPLE_CLAIM_KEYS:
            errors.append(f"{prefix}: example/readiness record contains benchmark metric claim field {path}")
        if isinstance(value, str) and "paper-ready external baseline metric" in value.lower():
            errors.append(f"{prefix}: example/readiness record claims paper-ready external baseline metrics")
    return errors


def scan_value_safety(value: Any, prefix: str) -> list[str]:
    errors: list[str] = []
    for path, _, item in walk_values(value):
        if not isinstance(item, str):
            continue
        for pattern_name, pattern in FORBIDDEN_LOCAL_PATH_PATTERNS.items():
            if pattern.search(item):
                errors.append(f"{prefix}: {path} contains forbidden {pattern_name}")
        for pattern_name, pattern in SECRET_PATTERNS.items():
            if pattern.search(item):
                errors.append(f"{prefix}: {path} contains secret-shaped string: {pattern_name}")
    return errors


def walk_values(value: Any, path: str = "$") -> list[tuple[str, str | None, Any]]:
    items: list[tuple[str, str | None, Any]] = []
    if isinstance(value, dict):
        for key, child in value.items():
            child_path = f"{path}.{key}"
            items.append((child_path, str(key), child))
            items.extend(walk_values(child, child_path))
    elif isinstance(value, list):
        for index, child in enumerate(value):
            child_path = f"{path}[{index}]"
            items.append((child_path, None, child))
            items.extend(walk_values(child, child_path))
    return items


def build_example_records() -> list[dict[str, Any]]:
    evidence_boundary = (
        "Synthetic example-only normalized external-baseline contract; not a baseline run, "
        "not benchmark evidence, and not a performance claim."
    )
    return [
        {
            "schema": EXPECTED_RECORD_SCHEMA,
            "run_id": "example-contract-2026-06-01",
            "baseline_id": "example_secret_scanner_contract",
            "baseline_family": "secret_scanner",
            "tool_version": "example-only-not-executed",
            "dataset_id": "D0_SYNTHETIC_CORE",
            "case_id": "synthetic_example_secret_001",
            "case_index": 0,
            "prediction": {
                "kind": "risk",
                "labels": ["secret"],
                "action": "mask",
                "confidence": None,
                "details": {
                    "example_only": True,
                    "source": "handwritten contract fixture"
                },
            },
            "score": None,
            "raw_output_ref": "reports/external_baselines/example/raw/synthetic_example_secret_001.json",
            "unsupported_capability": {
                "status": "supported",
                "capability": None,
                "reason": None,
            },
            "execution_status": "predicted",
            "latency_ms": 0.0,
            "generated_at": "2026-06-01T00:00:00Z",
            "evidence_boundary": evidence_boundary,
        },
        {
            "schema": EXPECTED_RECORD_SCHEMA,
            "run_id": "example-contract-2026-06-01",
            "baseline_id": "example_secret_scanner_contract",
            "baseline_family": "secret_scanner",
            "tool_version": "example-only-not-executed",
            "dataset_id": "D0_SYNTHETIC_CORE",
            "case_id": "synthetic_example_injection_001",
            "case_index": 1,
            "prediction": {
                "kind": "unsupported",
                "labels": [],
                "action": "unsupported",
                "confidence": None,
                "details": {
                    "example_only": True,
                    "unsupported_family": "prompt_injection_detector"
                },
            },
            "score": None,
            "raw_output_ref": None,
            "unsupported_capability": {
                "status": "unsupported",
                "capability": "prompt_injection_detection",
                "reason": "Secret-scanner family does not emit prompt-injection predictions.",
            },
            "execution_status": "unsupported",
            "latency_ms": None,
            "generated_at": "2026-06-01T00:00:00Z",
            "evidence_boundary": evidence_boundary,
        },
        {
            "schema": EXPECTED_RECORD_SCHEMA,
            "run_id": "example-contract-2026-06-01",
            "baseline_id": "example_prompt_detector_skipped",
            "baseline_family": "prompt_injection_detector",
            "tool_version": "example-only-not-executed",
            "dataset_id": "D0_SYNTHETIC_CORE",
            "case_id": "synthetic_example_skipped_001",
            "case_index": 2,
            "prediction": {
                "kind": "skipped",
                "labels": [],
                "action": "skipped",
                "confidence": None,
                "details": {
                    "example_only": True,
                    "skip_reason": "Example-only record; no external tool execution."
                },
            },
            "score": None,
            "raw_output_ref": None,
            "unsupported_capability": {
                "status": "not_applicable",
                "capability": None,
                "reason": "No baseline was executed for this example row.",
            },
            "execution_status": "skipped",
            "latency_ms": None,
            "generated_at": "2026-06-01T00:00:00Z",
            "evidence_boundary": evidence_boundary,
        },
    ]


def write_jsonl(path: Path, records: list[dict[str, Any]]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("".join(json.dumps(record, sort_keys=True) + "\n" for record in records), encoding="utf-8")


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--schema", type=Path, default=DEFAULT_SCHEMA, help="Path to the result contract JSON schema")
    parser.add_argument("--results", type=Path, help="JSONL records to validate")
    parser.add_argument("--write-example", type=Path, help="Write a synthetic example JSONL to this path before validation")
    parser.add_argument(
        "--example-only",
        action="store_true",
        help="Create and validate a tiny synthetic example JSONL under the system temp directory unless --write-example is set",
    )
    return parser.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    args = parse_args(argv)
    schema_path = args.schema if args.schema.is_absolute() else ROOT / args.schema
    results_path = args.results

    if args.example_only or args.write_example:
        example_path = args.write_example or DEFAULT_EXAMPLE_PATH
        write_jsonl(example_path, build_example_records())
        results_path = results_path or example_path
        print(f"wrote synthetic example JSONL: {repo_rel(example_path)}")

    if results_path is None:
        print("ERROR: --results is required unless --example-only or --write-example is used", file=sys.stderr)
        return 2
    results_path = results_path if results_path.is_absolute() else ROOT / results_path

    errors = validate_results(results_path, schema_path, example_mode=args.example_only)
    if errors:
        for error in errors:
            print(f"ERROR: {error}", file=sys.stderr)
        print(f"external baseline result validation failed with {len(errors)} error(s)", file=sys.stderr)
        return 1

    print(f"external baseline result validation passed: {repo_rel(results_path)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
