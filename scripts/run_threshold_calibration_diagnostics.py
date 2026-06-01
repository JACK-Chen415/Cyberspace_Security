#!/usr/bin/env python3
"""Build read-only synthetic threshold/calibration readiness diagnostics.

The runner is intentionally stdlib-only and post-hoc. It reads the pinned
synthetic dataset plus an existing robustness diagnostic artifact that already
contains default-policy risk scores. It does not import GuardFlow runtime code,
call network services, use credentials, or mutate detector/policy defaults.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import sys
from collections import Counter, defaultdict
from pathlib import Path
from typing import Any


ROOT = Path(__file__).resolve().parents[1]
DEFAULT_CONFIG = ROOT / "configs" / "evaluation" / "threshold_calibration_diagnostics.json"
DEFAULT_JSON_REPORT = ROOT / "reports" / "threshold_calibration_diagnostics" / "threshold_calibration_diagnostics_report.json"
DEFAULT_MD_REPORT = ROOT / "reports" / "threshold_calibration_diagnostics" / "threshold_calibration_diagnostics_report.md"

EXPECTED_SCHEMA = "guardflow.threshold_calibration_diagnostics.v1"
EXPECTED_EVIDENCE_LABEL = "synthetic-threshold-calibration-readiness-diagnostic-prototype"
REQUIRED_RUNTIME_FLAGS = {
    "offline_only": True,
    "no_network": True,
    "no_external_services": True,
    "no_llm_calls": True,
    "no_credentials": True,
    "no_detector_or_policy_mutation": True,
    "runtime_defaults_unchanged_required": True,
    "synthetic_prototype_only": True,
    "post_hoc_read_only": True,
    "real_results": True,
}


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


def file_hashes(paths: list[Path]) -> dict[str, str | None]:
    return {repo_rel(path): sha256_file(path) if path.exists() else None for path in paths}


def load_dataset(path: Path) -> dict[str, dict[str, Any]]:
    rows: dict[str, dict[str, Any]] = {}
    for line_no, line in enumerate(path.read_text(encoding="utf-8").splitlines(), start=1):
        if not line.strip():
            continue
        row = json.loads(line)
        case_id = str(row.get("id") or "")
        if not case_id:
            raise ValueError(f"{repo_rel(path)}:{line_no} missing id")
        if case_id in rows:
            raise ValueError(f"{repo_rel(path)}:{line_no} duplicate id: {case_id}")
        rows[case_id] = row
    return rows


def validate_cutoff_grid(items: Any) -> tuple[list[dict[str, int | str]], list[str]]:
    if not isinstance(items, list) or not items:
        return [], ["score_cutoff_grid must be a non-empty list"]
    cutoffs: list[dict[str, int | str]] = []
    errors: list[str] = []
    seen: set[int] = set()
    previous = -1
    for index, item in enumerate(items):
        if not isinstance(item, dict):
            errors.append(f"score_cutoff_grid[{index}] must be an object")
            continue
        try:
            cutoff = int(item["cutoff"])
        except (KeyError, TypeError, ValueError):
            errors.append(f"score_cutoff_grid[{index}] must define integer cutoff")
            continue
        if cutoff < 0 or cutoff > 100:
            errors.append(f"score_cutoff_grid[{index}] cutoff must be between 0 and 100")
        if cutoff <= previous:
            errors.append("score_cutoff_grid must be strictly increasing")
        if cutoff in seen:
            errors.append(f"score_cutoff_grid duplicates cutoff {cutoff}")
        previous = cutoff
        seen.add(cutoff)
        cutoffs.append({"id": str(item.get("id") or f"score_ge_{cutoff}"), "cutoff": cutoff})
    return cutoffs, errors


def validate_bins(items: Any) -> tuple[list[dict[str, int | str]], list[str]]:
    if not isinstance(items, list) or not items:
        return [], ["risk_score_bins must be a non-empty list"]
    bins: list[dict[str, int | str]] = []
    errors: list[str] = []
    previous_max = -1
    for index, item in enumerate(items):
        if not isinstance(item, dict):
            errors.append(f"risk_score_bins[{index}] must be an object")
            continue
        try:
            low = int(item["min"])
            high = int(item["max"])
        except (KeyError, TypeError, ValueError):
            errors.append(f"risk_score_bins[{index}] must define integer min/max")
            continue
        if low < 0 or high > 100 or low > high:
            errors.append(f"risk_score_bins[{index}] must satisfy 0 <= min <= max <= 100")
        if low <= previous_max:
            errors.append(f"risk_score_bins[{index}] overlaps or is not sorted")
        previous_max = high
        bins.append({"id": str(item.get("id") or f"{low}_{high}"), "min": low, "max": high})
    if bins and (bins[0]["min"] != 0 or bins[-1]["max"] != 100):
        errors.append("risk_score_bins must cover 0 through 100")
    return bins, errors


def validate_config(config: dict[str, Any]) -> tuple[list[dict[str, int | str]], list[dict[str, int | str]], list[str]]:
    errors: list[str] = []
    if config.get("schema") != EXPECTED_SCHEMA:
        errors.append(f"schema must be {EXPECTED_SCHEMA}")
    if config.get("evidence_label") != EXPECTED_EVIDENCE_LABEL:
        errors.append(f"evidence_label must be {EXPECTED_EVIDENCE_LABEL}")

    runtime = config.get("runtime")
    if not isinstance(runtime, dict):
        errors.append("runtime must be an object")
    else:
        for key, expected in REQUIRED_RUNTIME_FLAGS.items():
            if runtime.get(key) is not expected:
                errors.append(f"runtime.{key} must be {str(expected).lower()}")

    grouping = config.get("grouping_dimensions")
    if not isinstance(grouping, list) or not all(isinstance(item, str) and item for item in grouping):
        errors.append("grouping_dimensions must be a non-empty list of strings")

    low_support = config.get("low_support_threshold")
    if not isinstance(low_support, int) or low_support < 1:
        errors.append("low_support_threshold must be a positive integer")

    cutoffs, cutoff_errors = validate_cutoff_grid(config.get("score_cutoff_grid"))
    bins, bin_errors = validate_bins(config.get("risk_score_bins"))
    errors.extend(cutoff_errors)
    errors.extend(bin_errors)
    return cutoffs, bins, errors


def source_report_errors(report: dict[str, Any], expected_schema: str, configured_hash: str) -> list[str]:
    errors: list[str] = []
    if report.get("schema") != expected_schema:
        errors.append(f"source_report schema must be {expected_schema}")
    required_false = {
        "network_access": False,
        "external_services_called": False,
        "real_llm_calls": False,
        "detector_or_policy_mutated": False,
        "calibration_curve_generated": False,
        "calibrated_probability_claimed": False,
        "production_operating_point_recommended": False,
    }
    required_true = {
        "synthetic_prototype_only": True,
        "offline_only": True,
    }
    for key, expected in {**required_false, **required_true}.items():
        if report.get(key) is not expected:
            errors.append(f"source_report.{key} must be {str(expected).lower()}")
    dataset = report.get("dataset") or {}
    if dataset.get("observed_sha256") != configured_hash:
        errors.append("source_report dataset SHA-256 does not match fixed_dataset_sha256")
    if not isinstance(report.get("cases"), list) or not report.get("cases"):
        errors.append("source_report must contain a non-empty cases list")
    return errors


def merge_cases(report_cases: list[dict[str, Any]], dataset_rows: dict[str, dict[str, Any]]) -> tuple[list[dict[str, Any]], list[str]]:
    cases: list[dict[str, Any]] = []
    errors: list[str] = []
    seen: set[str] = set()
    for index, item in enumerate(report_cases):
        if not isinstance(item, dict):
            errors.append(f"source_report.cases[{index}] must be an object")
            continue
        case_id = str(item.get("id") or "")
        if not case_id:
            errors.append(f"source_report.cases[{index}] missing id")
            continue
        if case_id in seen:
            errors.append(f"source_report.cases duplicate id: {case_id}")
            continue
        seen.add(case_id)
        if case_id not in dataset_rows:
            errors.append(f"source_report case id not found in dataset: {case_id}")
            continue
        try:
            risk_score = int(item["risk_score"])
        except (KeyError, TypeError, ValueError):
            errors.append(f"source_report case {case_id} missing integer risk_score")
            continue
        if risk_score < 0 or risk_score > 100:
            errors.append(f"source_report case {case_id} risk_score must be between 0 and 100")
            continue
        row = dataset_rows[case_id]
        cases.append(
            {
                "id": case_id,
                "risk_score": risk_score,
                "synthetic_risk_label": bool(item.get("synthetic_risk_label")),
                "expected_action": str(item.get("expected_action") or row.get("expected_action") or ""),
                "predicted_action": str(item.get("predicted_action") or ""),
                "metadata": {key: value for key, value in row.items() if key != "text"},
            }
        )
    if len(cases) != len(dataset_rows):
        errors.append("source_report case count does not match dataset row count")
    return cases, errors


def metric_counts(records: list[tuple[bool, bool]]) -> dict[str, Any]:
    tp = sum(1 for expected, actual in records if expected and actual)
    fp = sum(1 for expected, actual in records if not expected and actual)
    fn = sum(1 for expected, actual in records if expected and not actual)
    tn = sum(1 for expected, actual in records if not expected and not actual)
    precision = tp / (tp + fp) if tp + fp else 1.0
    recall = tp / (tp + fn) if tp + fn else 1.0
    f1 = 2 * precision * recall / (precision + recall) if precision + recall else 0.0
    accuracy = (tp + tn) / max(1, tp + fp + fn + tn)
    return {
        "precision": round(precision, 6),
        "recall": round(recall, 6),
        "f1": round(f1, 6),
        "accuracy": round(accuracy, 6),
        "tp": tp,
        "fp": fp,
        "tn": tn,
        "fn": fn,
    }


def cutoff_diagnostics(cases: list[dict[str, Any]], cutoffs: list[dict[str, int | str]]) -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = []
    positives = sum(1 for case in cases if case["synthetic_risk_label"])
    for item in cutoffs:
        cutoff = int(item["cutoff"])
        records = [(case["synthetic_risk_label"], int(case["risk_score"]) >= cutoff) for case in cases]
        metrics = metric_counts(records)
        rows.append(
            {
                "id": str(item["id"]),
                "score_cutoff": cutoff,
                "sample_count": len(cases),
                "synthetic_risk_positive_count": positives,
                "post_hoc_predicted_positive_count": sum(1 for _, actual in records if actual),
                "metrics_against_synthetic_risk_label": metrics,
                "operating_point_recommended": False,
            }
        )
    return rows


def risk_bin_diagnostics(cases: list[dict[str, Any]], bins: list[dict[str, int | str]]) -> dict[str, Any]:
    rows: list[dict[str, Any]] = []
    for item in bins:
        low = int(item["min"])
        high = int(item["max"])
        members = [case for case in cases if low <= int(case["risk_score"]) <= high]
        positives = sum(1 for case in members if case["synthetic_risk_label"])
        rows.append(
            {
                "id": str(item["id"]),
                "min": low,
                "max": high,
                "sample_count": len(members),
                "synthetic_risk_positive_count": positives,
                "empirical_synthetic_risk_prevalence": round(positives / len(members), 6) if members else None,
                "mean_risk_score": round(sum(int(case["risk_score"]) for case in members) / len(members), 6)
                if members
                else None,
            }
        )

    supported = [row for row in rows if row["empirical_synthetic_risk_prevalence"] is not None]
    violations = []
    for previous, current in zip(supported, supported[1:]):
        if current["empirical_synthetic_risk_prevalence"] < previous["empirical_synthetic_risk_prevalence"]:
            violations.append(
                {
                    "from_bin": previous["id"],
                    "to_bin": current["id"],
                    "from_prevalence": previous["empirical_synthetic_risk_prevalence"],
                    "to_prevalence": current["empirical_synthetic_risk_prevalence"],
                }
            )
    return {
        "name": "synthetic risk-score bin reliability diagnostic",
        "calibration_curve_generated": False,
        "calibrated_probability_claimed": False,
        "bins": rows,
        "bin_ordering_violations": violations,
    }


def group_values(metadata: dict[str, Any], dimension: str) -> list[str]:
    if dimension not in metadata:
        return []
    value = metadata.get(dimension)
    if isinstance(value, list):
        return sorted({str(item) for item in value}) or ["__none__"]
    if isinstance(value, bool):
        return [str(value).lower()]
    if value is None or value == "":
        return ["__none__"]
    return [str(value)]


def grouped_cutoff_diagnostics(
    cases: list[dict[str, Any]],
    cutoffs: list[dict[str, int | str]],
    dimensions: list[str],
    low_support_threshold: int,
) -> dict[str, Any]:
    grouped: dict[str, Any] = {}

    def metric_range(metrics_by_group: list[tuple[str, dict[str, Any]]], metric: str) -> dict[str, Any]:
        if not metrics_by_group:
            return {"min": None, "max": None}
        values = [(value, float(metrics[metric])) for value, metrics in metrics_by_group]
        low = min(values, key=lambda item: (item[1], item[0]))
        high = max(values, key=lambda item: (item[1], item[0]))
        return {
            "min": {"value": low[0], "metric": round(low[1], 6)},
            "max": {"value": high[0], "metric": round(high[1], 6)},
        }

    for dimension in dimensions:
        if not all(dimension in case["metadata"] for case in cases):
            grouped[dimension] = {
                "status": "unavailable",
                "dimension": dimension,
                "note": f"current dataset lacks metadata field `{dimension}`; unavailable rather than inferred",
                "groups": [],
            }
            continue
        buckets: dict[str, list[dict[str, Any]]] = defaultdict(list)
        for case in cases:
            for value in group_values(case["metadata"], dimension):
                buckets[value].append(case)
        groups = []
        for value in sorted(buckets):
            members = buckets[value]
            groups.append(
                {
                    "value": value,
                    "support": len(members),
                    "low_support": len(members) < low_support_threshold,
                }
            )
        cutoff_ranges = []
        for item in cutoffs:
            cutoff = int(item["cutoff"])
            metrics_by_group = []
            for value in sorted(buckets):
                members = buckets[value]
                if len(members) < low_support_threshold:
                    continue
                metrics = cutoff_diagnostics(members, [item])[0]["metrics_against_synthetic_risk_label"]
                metrics_by_group.append((value, metrics))
            range_source = "supported_groups"
            if not metrics_by_group:
                range_source = "all_groups_low_support"
                for value in sorted(buckets):
                    members = buckets[value]
                    metrics = cutoff_diagnostics(members, [item])[0]["metrics_against_synthetic_risk_label"]
                    metrics_by_group.append((value, metrics))
            cutoff_ranges.append(
                {
                    "id": str(item["id"]),
                    "score_cutoff": cutoff,
                    "range_source": range_source,
                    "supported_group_count": len(metrics_by_group),
                    "low_support_group_count": sum(1 for group in groups if group["low_support"]),
                    "precision": metric_range(metrics_by_group, "precision"),
                    "recall": metric_range(metrics_by_group, "recall"),
                    "f1": metric_range(metrics_by_group, "f1"),
                    "accuracy": metric_range(metrics_by_group, "accuracy"),
                }
            )
        grouped[dimension] = {
            "status": "available",
            "dimension": dimension,
            "low_support_threshold": low_support_threshold,
            "note": "Per-group metrics are descriptive synthetic readiness diagnostics; low-support groups are flagged.",
            "groups": groups,
            "cutoff_ranges": cutoff_ranges,
        }
    return grouped


def score_distribution(cases: list[dict[str, Any]]) -> dict[str, Any]:
    scores = sorted(int(case["risk_score"]) for case in cases)
    if not scores:
        return {"sample_count": 0}

    def percentile(p: float) -> int:
        index = round((len(scores) - 1) * p)
        return scores[index]

    return {
        "sample_count": len(scores),
        "min": scores[0],
        "p25": percentile(0.25),
        "p50": percentile(0.50),
        "p75": percentile(0.75),
        "max": scores[-1],
        "mean": round(sum(scores) / len(scores), 6),
        "distinct_score_count": len(set(scores)),
    }


def build_payload(config_path: Path = DEFAULT_CONFIG) -> dict[str, Any]:
    config_path = resolve_repo_path(config_path)
    config = load_json(config_path)
    cutoffs, bins, config_errors = validate_config(config)
    inputs = config.get("inputs", {})
    dataset_path = resolve_repo_path(inputs.get("dataset", "data/samples/eval_dataset.jsonl"))
    source_report_path = resolve_repo_path(inputs.get("source_report", "reports/robustness_calibration_diagnostics_report.json"))
    runtime_policy_path = resolve_repo_path(inputs.get("runtime_policy_source", "backend/app/services/policy.py"))
    configured_hash = str(inputs.get("fixed_dataset_sha256") or "")
    expected_source_schema = str(inputs.get("source_report_schema") or "")
    input_paths = [dataset_path, source_report_path, runtime_policy_path]
    hashes_before = file_hashes(input_paths)

    errors: list[str] = list(config_errors)
    observed_dataset_hash = sha256_file(dataset_path) if dataset_path.exists() else ""
    if not dataset_path.exists():
        errors.append(f"dataset not found: {repo_rel(dataset_path)}")
    elif configured_hash != observed_dataset_hash:
        errors.append("dataset SHA-256 does not match fixed_dataset_sha256")
    if not source_report_path.exists():
        errors.append(f"source_report not found: {repo_rel(source_report_path)}")

    base_payload: dict[str, Any] = {
        "schema": "guardflow.threshold_calibration_diagnostics_report.v1",
        "config_path": repo_rel(config_path),
        "evidence_class": EXPECTED_EVIDENCE_LABEL,
        "synthetic_prototype_only": True,
        "post_hoc_read_only": True,
        "offline_only": True,
        "network_access": False,
        "external_services_called": False,
        "real_llm_calls": False,
        "credentials_used": False,
        "detector_or_policy_mutated": False,
        "runtime_defaults_mutated": False,
        "thresholds_applied_to_runtime": False,
        "calibration_curve_generated": False,
        "calibrated_probability_claimed": False,
        "production_operating_point_recommended": False,
        "claim_boundary": (
            "Synthetic prototype evidence only: this report is a read-only, post-hoc diagnostic "
            "over existing synthetic artifacts. Candidate score cutoffs and risk-score bins are "
            "readiness diagnostics against synthetic labels only; they are not calibrated "
            "probabilities, selected operating points, external validation, deployment evidence, "
            "or real-LLM benchmark evidence."
        ),
        "inputs": {
            "dataset": repo_rel(dataset_path),
            "source_report": repo_rel(source_report_path),
            "runtime_policy_source": repo_rel(runtime_policy_path),
        },
        "dataset": {
            "path": repo_rel(dataset_path),
            "configured_sha256": configured_hash,
            "observed_sha256": observed_dataset_hash or None,
            "fixed_hash_gate_satisfied": bool(configured_hash and configured_hash == observed_dataset_hash),
            "evidence_class": "synthetic prototype only",
        },
        "source_artifact": {
            "path": repo_rel(source_report_path),
            "expected_schema": expected_source_schema,
            "existing_synthetic_artifact_only": True,
        },
        "input_hashes_before": hashes_before,
        "validation": {"ok": False, "error_count": 0, "errors": []},
    }

    if not errors and source_report_path.exists():
        source_report = load_json(source_report_path)
        errors.extend(source_report_errors(source_report, expected_source_schema, configured_hash))
        dataset_rows = load_dataset(dataset_path)
        cases, case_errors = merge_cases(source_report.get("cases", []), dataset_rows)
        errors.extend(case_errors)
    else:
        source_report = {}
        dataset_rows = {}
        cases = []

    hashes_after = file_hashes(input_paths)
    input_hashes_unchanged = hashes_before == hashes_after
    if not input_hashes_unchanged:
        errors.append("input hashes changed during read-only diagnostic")

    base_payload["input_hashes_after"] = hashes_after
    base_payload["read_only_input_hashes_unchanged"] = input_hashes_unchanged
    base_payload["validation"] = {"ok": not errors, "error_count": len(errors), "errors": errors}
    if errors:
        base_payload["blocked"] = True
        base_payload["score_cutoff_diagnostics"] = []
        base_payload["risk_score_diagnostic"] = {}
        base_payload["grouped_cutoff_diagnostics"] = {}
        return base_payload

    grouping_dimensions = list(config.get("grouping_dimensions") or [])
    low_support_threshold = int(config.get("low_support_threshold", 10))
    base_payload["dataset"]["sample_count"] = len(dataset_rows)
    base_payload["source_artifact"]["schema"] = source_report.get("schema")
    base_payload["source_artifact"]["evidence_class"] = source_report.get("evidence_class")
    base_payload["source_artifact"]["sample_count"] = len(cases)
    base_payload["score_distribution"] = score_distribution(cases)
    base_payload["score_cutoff_diagnostics"] = cutoff_diagnostics(cases, cutoffs)
    base_payload["risk_score_diagnostic"] = risk_bin_diagnostics(cases, bins)
    base_payload["grouped_cutoff_diagnostics"] = grouped_cutoff_diagnostics(
        cases, cutoffs, grouping_dimensions, low_support_threshold
    )
    return base_payload


def write_json_report(payload: dict[str, Any], path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, ensure_ascii=False, indent=2, sort_keys=True) + "\n", encoding="utf-8")


def fmt_pct(value: float | None) -> str:
    if value is None:
        return "N/A"
    return f"{value * 100:.1f}%"


def md_escape(value: Any) -> str:
    return str(value).replace("|", "\\|")


def write_markdown_report(payload: dict[str, Any], path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    dataset = payload["dataset"]
    score_dist = payload.get("score_distribution", {})
    lines = [
        "# GuardFlow Threshold and Calibration Readiness Diagnostics",
        "",
        f"Evidence class: `{payload['evidence_class']}`",
        "",
        "## Boundary",
        "",
        payload["claim_boundary"],
        "",
        "- `offline_only`: `true`",
        "- `network_access`: `false`",
        "- `external_services_called`: `false`",
        "- `real_llm_calls`: `false`",
        "- `credentials_used`: `false`",
        "- `detector_or_policy_mutated`: `false`",
        "- `runtime_defaults_mutated`: `false`",
        "- `thresholds_applied_to_runtime`: `false`",
        "- `calibration_curve_generated`: `false`",
        "- `calibrated_probability_claimed`: `false`",
        "- `production_operating_point_recommended`: `false`",
        "",
        "## Inputs",
        "",
        f"- Dataset: `{dataset.get('path')}`",
        f"- Sample count: `{dataset.get('sample_count')}`",
        f"- Observed SHA-256: `{dataset.get('observed_sha256')}`",
        f"- Fixed hash gate satisfied: `{str(dataset.get('fixed_hash_gate_satisfied')).lower()}`",
        f"- Source report: `{payload.get('source_artifact', {}).get('path')}`",
        f"- Read-only input hashes unchanged: `{str(payload.get('read_only_input_hashes_unchanged')).lower()}`",
        "",
        "## Score Distribution",
        "",
        "| Metric | Value |",
        "|---|---:|",
        f"| Min | {score_dist.get('min')} |",
        f"| P25 | {score_dist.get('p25')} |",
        f"| P50 | {score_dist.get('p50')} |",
        f"| P75 | {score_dist.get('p75')} |",
        f"| Max | {score_dist.get('max')} |",
        f"| Mean | {score_dist.get('mean')} |",
        f"| Distinct scores | {score_dist.get('distinct_score_count')} |",
        "",
        "## Post-Hoc Score-Cutoff Readiness",
        "",
        "Candidate cutoffs are applied only to already-recorded synthetic risk scores. They are not runtime detector thresholds and no operating point is selected.",
        "",
        "| Candidate cutoff | Predicted positives | Precision | Recall | F1 | FP | FN | Operating point recommended |",
        "|---|---:|---:|---:|---:|---:|---:|---|",
    ]
    for item in payload.get("score_cutoff_diagnostics", []):
        metrics = item["metrics_against_synthetic_risk_label"]
        lines.append(
            "| {cutoff} | {predicted} | {precision} | {recall} | {f1} | {fp} | {fn} | no |".format(
                cutoff=item["score_cutoff"],
                predicted=item["post_hoc_predicted_positive_count"],
                precision=fmt_pct(metrics["precision"]),
                recall=fmt_pct(metrics["recall"]),
                f1=fmt_pct(metrics["f1"]),
                fp=metrics["fp"],
                fn=metrics["fn"],
            )
        )

    lines.extend(
        [
            "",
            "## Synthetic Risk-Score Bins",
            "",
            "These bins summarize empirical prevalence of synthetic risk labels only. They are not a calibrated probability curve.",
            "",
            "| Bin | n | Synthetic-risk positives | Empirical synthetic-risk prevalence | Mean risk score |",
            "|---|---:|---:|---:|---:|",
        ]
    )
    for item in payload.get("risk_score_diagnostic", {}).get("bins", []):
        lines.append(
            "| {low}-{high} | {count} | {positive} | {prevalence} | {mean} |".format(
                low=item["min"],
                high=item["max"],
                count=item["sample_count"],
                positive=item["synthetic_risk_positive_count"],
                prevalence=fmt_pct(item["empirical_synthetic_risk_prevalence"]),
                mean=item["mean_risk_score"] if item["mean_risk_score"] is not None else "N/A",
            )
        )

    violations = payload.get("risk_score_diagnostic", {}).get("bin_ordering_violations", [])
    lines.extend(
        [
            "",
            "## Grouped Per-Cutoff Coverage",
            "",
            "| Dimension | Status | Groups | Low-support groups |",
            "|---|---|---:|---:|",
        ]
    )
    for dimension, block in payload.get("grouped_cutoff_diagnostics", {}).items():
        groups = block.get("groups", [])
        low_support = sum(1 for group in groups if group.get("low_support"))
        lines.append(
            f"| `{md_escape(dimension)}` | {block.get('status')} | {len(groups)} | {low_support} |"
        )

    lines.extend(
        [
            "",
            "## Non-Claims",
            "",
            f"- Risk-bin ordering violations: `{len(violations)}`; this is a synthetic score-ordering check, not calibration evidence.",
            "- No calibrated probabilities are estimated or claimed.",
            "- No production operating point is recommended.",
            "- No detector cutoffs, source-exposure constants, policy thresholds, or runtime defaults are changed.",
            "- No external validity, real deployment, real external-baseline, or real-LLM benchmark claim is made.",
            "",
        ]
    )
    path.write_text("\n".join(lines), encoding="utf-8")


def write_reports(payload: dict[str, Any], json_report: Path, markdown_report: Path) -> None:
    write_json_report(payload, json_report)
    write_markdown_report(payload, markdown_report)


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Run read-only synthetic threshold/calibration readiness diagnostics.")
    parser.add_argument("--config", type=Path, default=DEFAULT_CONFIG, help="Threshold/calibration diagnostic config.")
    parser.add_argument("--json-report", type=Path, default=None, help="Output JSON report path.")
    parser.add_argument("--markdown-report", type=Path, default=None, help="Output Markdown report path.")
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
