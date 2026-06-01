#!/usr/bin/env python3
"""Validate the GuardFlow threshold-sensitivity plan without running sweeps.

The script is intentionally read-only with respect to detector behavior,
runtime policy defaults, source data, and existing benchmark outputs. It parses
the plan config, inspects already-generated synthetic evaluation artifacts, and
writes a dry-run report that remains scaffold evidence only.
"""

from __future__ import annotations

import argparse
import ast
import csv
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
from typing import Any


ROOT = Path(__file__).resolve().parents[1]
DEFAULT_CONFIG = ROOT / "configs" / "evaluation" / "threshold_sensitivity.example.json"
DEFAULT_JSON_REPORT = ROOT / "reports" / "threshold_sensitivity_dry_run_report.json"
DEFAULT_MD_REPORT = ROOT / "reports" / "threshold_sensitivity_dry_run_report.md"

EXPECTED_SCHEMA = "guardflow.threshold_sensitivity.plan.v1"
EXPECTED_EVIDENCE_LABELS = {
    "synthetic-threshold-sensitivity-plan",
    "synthetic-threshold-sensitivity-dry-run-scaffold",
}
REQUIRED_RUNTIME_FLAGS = {
    "offline_only": True,
    "dry_run_only": True,
    "no_network": True,
    "no_external_services": True,
    "no_llm_calls": True,
    "no_detector_or_policy_mutation": True,
    "real_results": False,
}
OVERCLAIM_TERMS = (
    "paper-ready threshold evidence",
    "real llm benchmark",
    "production-ready",
    "production grade",
    "production-grade",
)


def resolve_repo_path(value: str | Path) -> Path:
    path = Path(value)
    return path if path.is_absolute() else ROOT / path


def repo_rel(path: Path) -> str:
    try:
        return str(path.relative_to(ROOT))
    except ValueError:
        return str(path)


def load_json(path: Path) -> dict[str, Any]:
    return json.loads(path.read_text(encoding="utf-8"))


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def parse_policy_constants(path: Path) -> dict[str, Any]:
    if not path.exists():
        return {
            "source": repo_rel(path),
            "available": False,
            "error": "policy source not found",
        }

    tree = ast.parse(path.read_text(encoding="utf-8"), filename=str(path))
    constants: dict[str, Any] = {}
    for node in tree.body:
        if not isinstance(node, ast.Assign):
            continue
        for target in node.targets:
            if isinstance(target, ast.Name) and target.id in {"ACTION_THRESHOLDS", "SOURCE_EXPOSURE", "POLICY_VERSION", "RULE_VERSION"}:
                try:
                    constants[target.id] = ast.literal_eval(node.value)
                except ValueError:
                    constants[target.id] = "<unavailable>"

    return {
        "source": repo_rel(path),
        "available": bool(constants),
        "policy_version": constants.get("POLICY_VERSION"),
        "rule_version": constants.get("RULE_VERSION"),
        "action_thresholds": constants.get("ACTION_THRESHOLDS"),
        "source_exposure": constants.get("SOURCE_EXPOSURE"),
    }


def validate_threshold_grid(grid: Any) -> list[str]:
    errors: list[str] = []
    if not isinstance(grid, list) or not grid:
        return ["policy_action_thresholds.candidate_grid must be a non-empty list"]

    seen: set[tuple[int, int, int]] = set()
    for index, item in enumerate(grid):
        if not isinstance(item, dict):
            errors.append(f"threshold grid entry {index} must be an object")
            continue
        try:
            confirm = int(item["confirm"])
            mask = int(item["mask"])
            block = int(item["block"])
        except (KeyError, TypeError, ValueError):
            errors.append(f"threshold grid entry {index} must define integer confirm/mask/block")
            continue
        if not (0 <= confirm <= mask <= block <= 100):
            errors.append(f"threshold grid entry {index} violates 0 <= confirm <= mask <= block <= 100")
        triplet = (confirm, mask, block)
        if triplet in seen:
            errors.append(f"threshold grid entry {index} duplicates {triplet}")
        seen.add(triplet)
    return errors


def validate_numeric_candidates(dimensions: dict[str, Any]) -> list[str]:
    errors: list[str] = []
    for dimension_name, dimension in dimensions.items():
        if not isinstance(dimension, dict):
            errors.append(f"{dimension_name} must be an object")
            continue
        candidate_blocks = []
        if "candidates" in dimension:
            candidate_blocks.append(("candidates", dimension["candidates"]))
        if "candidate_multipliers" in dimension:
            candidate_blocks.append(("candidate_multipliers", dimension["candidate_multipliers"]))
        for block_name, block in candidate_blocks:
            if isinstance(block, dict):
                items = block.items()
            else:
                items = [(block_name, block)]
            for key, values in items:
                if not isinstance(values, list) or not values:
                    errors.append(f"{dimension_name}.{key} must be a non-empty list")
                    continue
                for value in values:
                    if not isinstance(value, (int, float)):
                        errors.append(f"{dimension_name}.{key} contains non-numeric value {value!r}")
    return errors


def validate_config(config: dict[str, Any]) -> list[str]:
    errors: list[str] = []
    if config.get("schema") != EXPECTED_SCHEMA:
        errors.append(f"schema must be {EXPECTED_SCHEMA}")
    if config.get("evidence_label") not in EXPECTED_EVIDENCE_LABELS:
        errors.append("evidence_label must identify plan or dry-run scaffold evidence")

    runtime = config.get("runtime")
    if not isinstance(runtime, dict):
        errors.append("runtime must be an object")
    else:
        for key, expected in REQUIRED_RUNTIME_FLAGS.items():
            if runtime.get(key) is not expected:
                errors.append(f"runtime.{key} must be {str(expected).lower()}")

    dimensions = config.get("sensitivity_dimensions")
    if not isinstance(dimensions, dict) or not dimensions:
        errors.append("sensitivity_dimensions must be a non-empty object")
    else:
        policy_thresholds = dimensions.get("policy_action_thresholds") or {}
        errors.extend(validate_threshold_grid(policy_thresholds.get("candidate_grid")))
        errors.extend(validate_numeric_candidates(dimensions))

    text = json.dumps(config, ensure_ascii=False).lower()
    errors.extend(f"overclaim term present in config: {term}" for term in OVERCLAIM_TERMS if term in text)
    return errors


def inspect_evaluation_summary(path: Path) -> dict[str, Any]:
    if not path.exists():
        return {"path": repo_rel(path), "available": False, "error": "evaluation summary not found"}

    summary = load_json(path)
    modes = [result.get("mode") for result in summary.get("results", []) if isinstance(result, dict)]
    full_guardflow = next((result for result in summary.get("results", []) if result.get("mode") == "full_guardflow"), None)
    full_metrics: dict[str, Any] = {}
    if isinstance(full_guardflow, dict):
        for family in ("risk", "sensitive", "injection", "leakage"):
            metrics = full_guardflow.get(family)
            if isinstance(metrics, dict):
                full_metrics[family] = {
                    key: metrics.get(key) for key in ("precision", "recall", "f1", "accuracy") if key in metrics
                }
        full_metrics["latency_ms"] = {
            "avg": full_guardflow.get("avg_latency_ms"),
            "p50": full_guardflow.get("p50_latency_ms"),
            "p95": full_guardflow.get("p95_latency_ms"),
        }

    return {
        "path": repo_rel(path),
        "available": True,
        "dataset": summary.get("dataset"),
        "sample_count": summary.get("sample_count"),
        "prototype_only": summary.get("prototype_only"),
        "not_production_generalizable": summary.get("not_production_generalizable"),
        "mode_count": len(modes),
        "modes": modes,
        "has_full_guardflow": full_guardflow is not None,
        "full_guardflow_current_metrics": full_metrics,
        "bootstrap_metadata": summary.get("bootstrap"),
    }


def inspect_bootstrap(path: Path) -> dict[str, Any]:
    if not path.exists():
        return {"path": repo_rel(path), "available": False, "error": "bootstrap intervals not found"}

    rows: list[dict[str, str]] = []
    with path.open(newline="", encoding="utf-8") as handle:
        reader = csv.DictReader(handle)
        rows = list(reader)

    full_rows = [row for row in rows if row.get("mode") == "full_guardflow"]
    metric_families = sorted({row.get("metric_family", "") for row in rows if row.get("metric_family")})
    return {
        "path": repo_rel(path),
        "available": True,
        "row_count": len(rows),
        "full_guardflow_row_count": len(full_rows),
        "metric_families": metric_families,
        "has_uncertainty_for_full_guardflow": bool(full_rows),
    }


def inspect_dataset(dataset_path: Path, configured_hash: str | None) -> dict[str, Any]:
    if not dataset_path.exists():
        return {
            "path": repo_rel(dataset_path),
            "available": False,
            "configured_sha256": configured_hash,
            "fixed_hash_gate_satisfied": False,
            "error": "dataset not found",
        }

    observed_hash = sha256_file(dataset_path)
    line_count = sum(1 for line in dataset_path.read_text(encoding="utf-8").splitlines() if line.strip())
    return {
        "path": repo_rel(dataset_path),
        "available": True,
        "nonempty_line_count": line_count,
        "observed_sha256": observed_hash,
        "configured_sha256": configured_hash,
        "fixed_hash_gate_satisfied": bool(configured_hash and configured_hash == observed_hash),
    }


def count_candidate_points(dimensions: dict[str, Any]) -> dict[str, Any]:
    policy_grid = ((dimensions.get("policy_action_thresholds") or {}).get("candidate_grid")) or []
    detector_candidates = ((dimensions.get("detector_score_cutoffs") or {}).get("candidates")) or {}
    severity_candidates = ((dimensions.get("policy_severity_weights") or {}).get("candidates")) or {}
    exposure_multipliers = ((dimensions.get("source_exposure_weights") or {}).get("candidate_multipliers")) or []
    return {
        "policy_threshold_triplets": len(policy_grid),
        "detector_score_candidate_values": {
            str(key): len(value) for key, value in detector_candidates.items() if isinstance(value, list)
        },
        "severity_weight_candidate_values": {
            str(key): len(value) for key, value in severity_candidates.items() if isinstance(value, list)
        },
        "source_exposure_multipliers": len(exposure_multipliers),
    }


def build_payload(config_path: Path = DEFAULT_CONFIG) -> dict[str, Any]:
    config = load_json(config_path)
    validation_errors = validate_config(config)
    inputs = config.get("inputs", {})
    dimensions = config.get("sensitivity_dimensions", {})

    summary_path = resolve_repo_path(inputs.get("evaluation_summary", "reports/evaluation_summary.json"))
    bootstrap_path = resolve_repo_path(inputs.get("bootstrap_confidence_intervals", "reports/bootstrap_confidence_intervals.csv"))
    policy_path = resolve_repo_path(inputs.get("runtime_policy_source", "backend/app/services/policy.py"))

    summary = inspect_evaluation_summary(summary_path)
    dataset_from_config = inputs.get("dataset")
    dataset_from_summary = summary.get("dataset") if summary.get("available") else None
    dataset_path = resolve_repo_path(dataset_from_config or dataset_from_summary or "data/samples/eval_dataset.jsonl")

    dataset = inspect_dataset(dataset_path, inputs.get("fixed_dataset_sha256"))
    bootstrap = inspect_bootstrap(bootstrap_path)
    policy_defaults = parse_policy_constants(policy_path)

    artifact_errors: list[str] = []
    if summary.get("available") and summary.get("prototype_only") is not True:
        artifact_errors.append("evaluation_summary must keep prototype_only=true")
    if summary.get("available") and summary.get("not_production_generalizable") is not True:
        artifact_errors.append("evaluation_summary must keep not_production_generalizable=true")
    if summary.get("available") and summary.get("sample_count") != dataset.get("nonempty_line_count"):
        artifact_errors.append("evaluation_summary sample_count does not match dataset nonempty line count")
    if not bootstrap.get("has_uncertainty_for_full_guardflow"):
        artifact_errors.append("bootstrap report does not include full_guardflow uncertainty rows")

    return {
        "schema": "guardflow.threshold_sensitivity.dry_run_report.v1",
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "config_path": repo_rel(config_path),
        "evidence_label": "synthetic-threshold-sensitivity-dry-run-scaffold",
        "dry_run_scaffold_only": True,
        "real_threshold_sweep_executed": False,
        "calibration_curve_generated": False,
        "benchmark_metrics_regenerated": False,
        "detector_or_policy_mutated": False,
        "external_services_called": False,
        "real_llm_calls": False,
        "network_access": False,
        "claim_boundary": (
            "This report validates a threshold-sensitivity plan and inspects existing synthetic outputs only. "
            "It is not a threshold sweep, calibration curve, or paper-ready benchmark result."
        ),
        "validation": {
            "ok": not validation_errors and not artifact_errors,
            "config_error_count": len(validation_errors),
            "config_errors": validation_errors,
            "artifact_error_count": len(artifact_errors),
            "artifact_errors": artifact_errors,
        },
        "candidate_grid_summary": count_candidate_points(dimensions),
        "dataset": dataset,
        "evaluation_summary": summary,
        "bootstrap_confidence_intervals": bootstrap,
        "current_policy_defaults": policy_defaults,
        "future_acceptance_gates": config.get("future_acceptance_gates", []),
        "paper_boundary": {
            "current_350_row_synthetic_benchmark": "prototype evidence only",
            "this_dry_run_report": "plan/dry-run scaffold evidence only",
            "real_llm_smoke_or_minieval": "non-benchmark evidence; not merged into paper metrics",
            "claim_inflation_allowed": False,
        },
    }


def write_json_report(payload: dict[str, Any], path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, ensure_ascii=False, indent=2, sort_keys=True) + "\n", encoding="utf-8")


def write_markdown_report(payload: dict[str, Any], path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    validation = payload["validation"]
    dataset = payload["dataset"]
    summary = payload["evaluation_summary"]
    bootstrap = payload["bootstrap_confidence_intervals"]
    grid = payload["candidate_grid_summary"]
    policy = payload["current_policy_defaults"]

    lines = [
        "# GuardFlow Threshold-Sensitivity Dry-Run Report",
        "",
        f"Generated at: {payload['generated_at']}",
        "",
        "Status: dry-run scaffold only; no threshold sweep executed.",
        "",
        "## Boundary",
        "",
        payload["claim_boundary"],
        "",
        "- `real_threshold_sweep_executed`: `false`",
        "- `calibration_curve_generated`: `false`",
        "- `benchmark_metrics_regenerated`: `false`",
        "- `detector_or_policy_mutated`: `false`",
        "- `external_services_called`: `false`",
        "- `real_llm_calls`: `false`",
        "- `network_access`: `false`",
        "",
        "## Validation",
        "",
        f"- Overall dry-run validation OK: `{str(validation['ok']).lower()}`",
        f"- Config errors: `{validation['config_error_count']}`",
        f"- Artifact errors: `{validation['artifact_error_count']}`",
        "",
        "## Existing Synthetic Outputs Inspected",
        "",
        f"- Dataset: `{dataset.get('path')}`",
        f"- Dataset lines: `{dataset.get('nonempty_line_count')}`",
        f"- Observed dataset SHA-256: `{dataset.get('observed_sha256')}`",
        f"- Fixed hash gate satisfied: `{str(dataset.get('fixed_hash_gate_satisfied')).lower()}`",
        f"- Evaluation summary: `{summary.get('path')}`",
        f"- Summary sample count: `{summary.get('sample_count')}`",
        f"- Prototype-only flag: `{str(summary.get('prototype_only')).lower()}`",
        f"- Not production-generalizable flag: `{str(summary.get('not_production_generalizable')).lower()}`",
        f"- Bootstrap CI report: `{bootstrap.get('path')}`",
        f"- Bootstrap rows: `{bootstrap.get('row_count')}`",
        f"- Full GuardFlow CI rows: `{bootstrap.get('full_guardflow_row_count')}`",
        "",
        "## Candidate Grid Summary",
        "",
        f"- Policy threshold triplets: `{grid['policy_threshold_triplets']}`",
        f"- Detector score candidate values: `{grid['detector_score_candidate_values']}`",
        f"- Severity weight candidate values: `{grid['severity_weight_candidate_values']}`",
        f"- Source exposure multipliers: `{grid['source_exposure_multipliers']}`",
        "",
        "## Current Runtime Defaults Observed Read-Only",
        "",
        f"- Policy source: `{policy.get('source')}`",
        f"- Policy version: `{policy.get('policy_version')}`",
        f"- Rule version: `{policy.get('rule_version')}`",
        f"- Action thresholds: `{policy.get('action_thresholds')}`",
        "",
        "## Future Gates",
        "",
    ]
    lines.extend(f"- {gate}" for gate in payload.get("future_acceptance_gates", []))
    lines.extend(
        [
            "",
            "## Evidence Boundary",
            "",
            "This report is `synthetic-threshold-sensitivity-dry-run-scaffold` evidence only. It must not be cited as threshold-sweep, calibration, external-baseline, real-LLM, or deployment evidence.",
            "",
        ]
    )
    path.write_text("\n".join(lines), encoding="utf-8")


def write_reports(payload: dict[str, Any], json_report: Path, markdown_report: Path) -> None:
    write_json_report(payload, json_report)
    write_markdown_report(payload, markdown_report)


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Validate threshold-sensitivity plan and inspect existing synthetic reports.")
    parser.add_argument("--config", type=Path, default=DEFAULT_CONFIG, help="Threshold-sensitivity plan config.")
    parser.add_argument("--json-report", type=Path, default=None, help="Output JSON dry-run report path.")
    parser.add_argument("--markdown-report", type=Path, default=None, help="Output Markdown dry-run report path.")
    parser.add_argument("--no-write", action="store_true", help="Print JSON payload only; do not write report files.")
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    config_path = resolve_repo_path(args.config)
    payload = build_payload(config_path)
    if args.no_write:
        print(json.dumps(payload, ensure_ascii=False, indent=2, sort_keys=True))
        return 0 if payload["validation"]["ok"] else 1

    config = load_json(config_path)
    outputs = config.get("outputs", {})
    json_report = resolve_repo_path(args.json_report or outputs.get("json_report", DEFAULT_JSON_REPORT))
    markdown_report = resolve_repo_path(args.markdown_report or outputs.get("markdown_report", DEFAULT_MD_REPORT))
    write_reports(payload, json_report, markdown_report)
    print(f"wrote {repo_rel(json_report)}")
    print(f"wrote {repo_rel(markdown_report)}")
    return 0 if payload["validation"]["ok"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
