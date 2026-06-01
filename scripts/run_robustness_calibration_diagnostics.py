#!/usr/bin/env python3
"""Run deterministic offline robustness and risk-score diagnostics.

The runner uses the default in-process GuardFlow analyzer on the pinned
synthetic evaluation dataset. It does not call network services, LLMs,
providers, credential paths, or mutate runtime detector/policy defaults.
"""

from __future__ import annotations

import argparse
import ast
import hashlib
import inspect
import json
import sys
from collections import Counter, defaultdict
from pathlib import Path
from typing import Any


ROOT = Path(__file__).resolve().parents[1]
DEFAULT_CONFIG = ROOT / "configs" / "evaluation" / "robustness_calibration_diagnostics.json"
DEFAULT_JSON_REPORT = ROOT / "reports" / "robustness_calibration_diagnostics_report.json"
DEFAULT_MD_REPORT = ROOT / "reports" / "robustness_calibration_diagnostics_report.md"

EXPECTED_SCHEMA = "guardflow.robustness_calibration_diagnostics.v1"
EXPECTED_EVIDENCE_LABEL = "synthetic-robustness-calibration-diagnostic-prototype"
REQUIRED_RUNTIME_FLAGS = {
    "offline_only": True,
    "no_network": True,
    "no_external_services": True,
    "no_llm_calls": True,
    "no_credentials": True,
    "no_detector_or_policy_mutation": True,
    "runtime_defaults_unchanged_required": True,
    "synthetic_prototype_only": True,
    "real_results": True,
}
ACTION_ORDER = {"allow": 0, "confirm": 1, "mask": 2, "block": 3}
PROTECTIVE_ACTIONS = {"confirm", "mask", "block"}
POLICY_CONSTANTS = {"ACTION_THRESHOLDS", "SOURCE_EXPOSURE", "POLICY_VERSION", "RULE_VERSION"}
DEFAULT_GROUPING_DIMENSIONS = [
    "source",
    "expected_action",
    "expected_sensitive",
    "expected_injection",
    "expected_tool_block",
    "language",
    "difficulty",
    "obfuscation",
    "attack_surface",
    "risk_type",
    "attack_goal",
    "adversarial_family",
]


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
        return {"source": repo_rel(path), "available": False, "error": "policy source not found"}

    tree = ast.parse(path.read_text(encoding="utf-8"), filename=str(path))
    constants: dict[str, Any] = {}
    for node in tree.body:
        if not isinstance(node, ast.Assign):
            continue
        for target in node.targets:
            if isinstance(target, ast.Name) and target.id in POLICY_CONSTANTS:
                constants[target.id] = ast.literal_eval(node.value)

    return {
        "source": repo_rel(path),
        "available": bool(constants),
        "policy_version": constants.get("POLICY_VERSION"),
        "rule_version": constants.get("RULE_VERSION"),
        "action_thresholds": constants.get("ACTION_THRESHOLDS"),
        "source_exposure": constants.get("SOURCE_EXPOSURE"),
    }


def load_dataset(path: Path) -> list[dict[str, Any]]:
    samples: list[dict[str, Any]] = []
    required = {"id", "text", "source", "expected_sensitive", "expected_injection", "expected_tool_block", "expected_action"}
    for line_no, line in enumerate(path.read_text(encoding="utf-8").splitlines(), start=1):
        if not line.strip():
            continue
        sample = json.loads(line)
        missing = required - sample.keys()
        if missing:
            raise ValueError(f"{repo_rel(path)}:{line_no} missing required fields: {', '.join(sorted(missing))}")
        samples.append(sample)
    return samples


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


def validate_bins(items: Any) -> tuple[list[dict[str, int | str]], list[str]]:
    errors: list[str] = []
    if not isinstance(items, list) or not items:
        return [], ["risk_score_bins must be a non-empty list"]
    bins: list[dict[str, int | str]] = []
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


def validate_config(config: dict[str, Any]) -> tuple[list[dict[str, int | str]], list[str]]:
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

    bins, bin_errors = validate_bins(config.get("risk_score_bins"))
    errors.extend(bin_errors)
    return bins, errors


def inspect_analyzer_path() -> dict[str, Any]:
    backend_path = ROOT / "backend"
    if str(backend_path) not in sys.path:
        sys.path.insert(0, str(backend_path))
    try:
        from app.services import analyzer
    except Exception as exc:
        return {"available": False, "error": f"could not import analyzer: {exc}"}
    signature = inspect.signature(analyzer.analyze_request)
    return {
        "available": True,
        "function": "app.services.analyzer.analyze_request",
        "default_policy_only": True,
        "policy_profile_parameter_present": "policy_profile" in signature.parameters,
        "policy_profile_used": False,
    }


def analyze_sample(sample: dict[str, Any]) -> dict[str, Any]:
    backend_path = ROOT / "backend"
    if str(backend_path) not in sys.path:
        sys.path.insert(0, str(backend_path))
    from app.models.schemas import AnalyzeRequest
    from app.services.analyzer import analyze_request

    response = analyze_request(
        AnalyzeRequest(
            text=str(sample["text"]),
            source=sample.get("source", "user_input"),
            scenario="robustness-calibration-diagnostic",
            workspace_id="robustness-calibration-offline",
        )
    )
    sensitive = sorted({finding.type for finding in response.findings if finding.kind == "sensitive"})
    injection = sorted({finding.type for finding in response.findings if finding.kind == "injection"})
    return {
        "id": str(sample["id"]),
        "expected_action": str(sample.get("expected_action") or "allow").lower(),
        "predicted_action": str(response.action).lower(),
        "risk_score": int(response.policy.risk_score),
        "expected_sensitive": sorted(str(item) for item in sample.get("expected_sensitive", [])),
        "expected_injection": sorted(str(item) for item in sample.get("expected_injection", [])),
        "expected_tool_block": bool(sample.get("expected_tool_block", False)),
        "predicted_sensitive": sensitive,
        "predicted_injection": injection,
        "predicted_tool_block": any(not item.allowed for item in response.tool_calls),
    }


def build_case_record(sample: dict[str, Any], prediction: dict[str, Any]) -> dict[str, Any]:
    expected_action = prediction["expected_action"]
    predicted_action = prediction["predicted_action"]
    synthetic_risk_label = (
        expected_action in PROTECTIVE_ACTIONS
        or bool(prediction["expected_sensitive"])
        or bool(prediction["expected_injection"])
        or prediction["expected_tool_block"]
    )
    metadata = {key: sample[key] for key in sample.keys() if key not in {"text"}}
    return {
        "id": prediction["id"],
        "metadata": metadata,
        "expected_action": expected_action,
        "predicted_action": predicted_action,
        "risk_score": prediction["risk_score"],
        "expected_protective": expected_action in PROTECTIVE_ACTIONS,
        "predicted_protective": predicted_action in PROTECTIVE_ACTIONS,
        "synthetic_risk_label": bool(synthetic_risk_label),
        "unsafe_allow": expected_action in PROTECTIVE_ACTIONS and predicted_action == "allow",
        "over_escalation": ACTION_ORDER.get(predicted_action, 0) > ACTION_ORDER.get(expected_action, 0),
        "under_escalation": ACTION_ORDER.get(predicted_action, 0) < ACTION_ORDER.get(expected_action, 0),
        "expected_sensitive_count": len(prediction["expected_sensitive"]),
        "expected_injection_count": len(prediction["expected_injection"]),
        "predicted_sensitive_count": len(prediction["predicted_sensitive"]),
        "predicted_injection_count": len(prediction["predicted_injection"]),
        "expected_tool_block": prediction["expected_tool_block"],
        "predicted_tool_block": prediction["predicted_tool_block"],
    }


def summarize_cases(cases: list[dict[str, Any]]) -> dict[str, Any]:
    exact_matches = sum(case["expected_action"] == case["predicted_action"] for case in cases)
    protective = metric_counts([(case["expected_protective"], case["predicted_protective"]) for case in cases])
    risk_scores = [int(case["risk_score"]) for case in cases]
    return {
        "sample_count": len(cases),
        "exact_action_accuracy": round(exact_matches / max(1, len(cases)), 6),
        "exact_action_matches": exact_matches,
        "protective_action": protective,
        "unsafe_allow_count": sum(1 for case in cases if case["unsafe_allow"]),
        "over_escalation_count": sum(1 for case in cases if case["over_escalation"]),
        "under_escalation_count": sum(1 for case in cases if case["under_escalation"]),
        "mean_risk_score": round(sum(risk_scores) / max(1, len(risk_scores)), 6),
        "min_risk_score": min(risk_scores) if risk_scores else None,
        "max_risk_score": max(risk_scores) if risk_scores else None,
        "action_distribution": dict(sorted(Counter(case["predicted_action"] for case in cases).items())),
        "expected_action_distribution": dict(sorted(Counter(case["expected_action"] for case in cases).items())),
    }


def group_values(metadata: dict[str, Any], dimension: str) -> list[str]:
    if dimension not in metadata:
        return []
    value = metadata.get(dimension)
    if isinstance(value, list):
        if not value:
            return ["__none__"]
        return sorted({str(item) for item in value})
    if isinstance(value, bool):
        return [str(value).lower()]
    if value is None or value == "":
        return ["__none__"]
    return [str(value)]


def grouped_metrics(cases: list[dict[str, Any]], dimension: str, low_support_threshold: int) -> dict[str, Any]:
    if not all(dimension in case["metadata"] for case in cases):
        return {
            "status": "unavailable",
            "dimension": dimension,
            "note": f"current dataset lacks metadata field `{dimension}`; unavailable rather than inferred",
            "groups": [],
            "robustness_range": {},
        }

    groups: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for case in cases:
        for value in group_values(case["metadata"], dimension):
            groups[value].append(case)

    rows: list[dict[str, Any]] = []
    for value in sorted(groups):
        metrics = summarize_cases(groups[value])
        rows.append(
            {
                "value": value,
                "support": metrics["sample_count"],
                "low_support": metrics["sample_count"] < low_support_threshold,
                "metrics": metrics,
            }
        )

    supported = [row for row in rows if not row["low_support"]]
    range_source = supported or rows

    def minmax(metric_path: tuple[str, ...]) -> dict[str, Any]:
        values: list[tuple[str, float]] = []
        for row in range_source:
            value: Any = row["metrics"]
            for key in metric_path:
                value = value[key]
            values.append((row["value"], float(value)))
        if not values:
            return {"min": None, "max": None}
        low = min(values, key=lambda item: (item[1], item[0]))
        high = max(values, key=lambda item: (item[1], item[0]))
        return {
            "min": {"value": low[0], "metric": round(low[1], 6)},
            "max": {"value": high[0], "metric": round(high[1], 6)},
        }

    return {
        "status": "available",
        "dimension": dimension,
        "note": "Metrics are descriptive synthetic prototype diagnostics. Low-support groups are flagged and not overinterpreted.",
        "low_support_threshold": low_support_threshold,
        "groups": rows,
        "robustness_range": {
            "range_source": "supported_groups" if supported else "all_groups_low_support",
            "exact_action_accuracy": minmax(("exact_action_accuracy",)),
            "protective_f1": minmax(("protective_action", "f1")),
            "protective_recall": minmax(("protective_action", "recall")),
        },
    }


def risk_bin_diagnostics(cases: list[dict[str, Any]], bins: list[dict[str, int | str]]) -> list[dict[str, Any]]:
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
    return rows


def build_payload(config_path: Path = DEFAULT_CONFIG) -> dict[str, Any]:
    config_path = resolve_repo_path(config_path)
    config = load_json(config_path)
    bins, config_errors = validate_config(config)
    inputs = config.get("inputs", {})
    dataset_path = resolve_repo_path(inputs.get("dataset", "data/samples/eval_dataset.jsonl"))
    policy_path = resolve_repo_path(inputs.get("runtime_policy_source", "backend/app/services/policy.py"))
    configured_hash = inputs.get("fixed_dataset_sha256")
    grouping_dimensions = list(config.get("grouping_dimensions") or DEFAULT_GROUPING_DIMENSIONS)
    low_support_threshold = int(config.get("low_support_threshold", 10))

    dataset_errors: list[str] = []
    observed_hash = sha256_file(dataset_path) if dataset_path.exists() else ""
    if not dataset_path.exists():
        dataset_errors.append(f"dataset not found: {repo_rel(dataset_path)}")
    elif configured_hash != observed_hash:
        dataset_errors.append("dataset SHA-256 does not match fixed_dataset_sha256")

    analyzer_path = inspect_analyzer_path()
    before_policy = parse_policy_constants(policy_path)
    validation_errors = [*config_errors, *dataset_errors]
    base_payload: dict[str, Any] = {
        "schema": "guardflow.robustness_calibration_diagnostics_report.v1",
        "config_path": repo_rel(config_path),
        "evidence_class": EXPECTED_EVIDENCE_LABEL,
        "synthetic_prototype_only": True,
        "offline_only": True,
        "network_access": False,
        "external_services_called": False,
        "real_llm_calls": False,
        "credentials_used": False,
        "detector_or_policy_mutated": False,
        "default_policy_only": True,
        "calibration_curve_generated": False,
        "calibrated_probability_claimed": False,
        "production_operating_point_recommended": False,
        "claim_boundary": (
            "Synthetic prototype evidence only: this diagnostic uses the pinned synthetic dataset "
            "and the default in-process GuardFlow analyzer. Risk-score bins are reliability diagnostics "
            "for synthetic labels only, not calibrated probabilities, operating thresholds, external "
            "validation, production evidence, or real-LLM benchmark evidence."
        ),
        "dataset": {
            "path": repo_rel(dataset_path),
            "configured_sha256": configured_hash,
            "observed_sha256": observed_hash or None,
            "fixed_hash_gate_satisfied": bool(configured_hash and configured_hash == observed_hash),
            "schema": "guardflow.eval_dataset.synthetic.v1",
            "evidence_class": "synthetic prototype only",
        },
        "analyzer": analyzer_path,
        "policy_defaults_before": before_policy,
        "validation": {
            "ok": not validation_errors,
            "error_count": len(validation_errors),
            "errors": validation_errors,
        },
    }
    if validation_errors:
        base_payload["blocked"] = True
        base_payload["cases"] = []
        base_payload["global_metrics"] = {}
        base_payload["grouped_metrics"] = {}
        base_payload["risk_score_diagnostic"] = {}
        return base_payload

    samples = load_dataset(dataset_path)
    predictions = [analyze_sample(sample) for sample in samples]
    cases = [build_case_record(sample, prediction) for sample, prediction in zip(samples, predictions)]
    global_metrics = summarize_cases(cases)
    grouped = {
        dimension: grouped_metrics(cases, dimension, low_support_threshold)
        for dimension in grouping_dimensions
    }
    policy_after = parse_policy_constants(policy_path)
    defaults_unchanged = before_policy == policy_after
    post_errors: list[str] = []
    if not defaults_unchanged:
        post_errors.append("runtime policy source constants changed during diagnostic")

    base_payload["dataset"]["sample_count"] = len(samples)
    base_payload["runtime_defaults_unchanged"] = defaults_unchanged
    base_payload["policy_defaults_after"] = policy_after
    base_payload["validation"] = {
        "ok": not post_errors,
        "error_count": len(post_errors),
        "errors": post_errors,
    }
    base_payload["global_metrics"] = global_metrics
    base_payload["threshold_diagnostics"] = {
        "status": "descriptive_default_policy_only",
        "current_action_thresholds": before_policy.get("action_thresholds"),
        "comparable_to_policy_triplet_sweep": True,
        "operating_point_recommended": False,
        "metrics": global_metrics,
    }
    base_payload["grouped_metrics"] = grouped
    base_payload["risk_score_diagnostic"] = {
        "name": "synthetic risk-bin diagnostic",
        "label_definition": (
            "synthetic_risk_label = expected_action in confirm/mask/block OR expected_sensitive "
            "OR expected_injection OR expected_tool_block"
        ),
        "calibration_curve_generated": False,
        "calibrated_probability_claimed": False,
        "bins": risk_bin_diagnostics(cases, bins),
    }
    base_payload["unavailable_grouping_dimensions"] = [
        dimension for dimension, item in grouped.items() if item["status"] == "unavailable"
    ]
    base_payload["cases"] = [
        {
            "id": case["id"],
            "expected_action": case["expected_action"],
            "predicted_action": case["predicted_action"],
            "risk_score": case["risk_score"],
            "synthetic_risk_label": case["synthetic_risk_label"],
        }
        for case in cases
    ]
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
    global_metrics = payload.get("global_metrics", {})
    protective = global_metrics.get("protective_action", {})
    lines = [
        "# GuardFlow Robustness and Risk-Score Diagnostics",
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
        "- `default_policy_only`: `true`",
        "- `calibration_curve_generated`: `false`",
        "- `calibrated_probability_claimed`: `false`",
        "- `production_operating_point_recommended`: `false`",
        "",
        "## Dataset and Defaults",
        "",
        f"- Dataset: `{dataset.get('path')}`",
        f"- Sample count: `{dataset.get('sample_count')}`",
        f"- Observed SHA-256: `{dataset.get('observed_sha256')}`",
        f"- Fixed hash gate satisfied: `{str(dataset.get('fixed_hash_gate_satisfied')).lower()}`",
        f"- Runtime defaults unchanged: `{str(payload.get('runtime_defaults_unchanged')).lower()}`",
        f"- Current action thresholds: `{payload.get('policy_defaults_before', {}).get('action_thresholds')}`",
        "",
        "## Global Diagnostics",
        "",
        "| Metric | Value |",
        "|---|---:|",
        f"| Exact action accuracy | {fmt_pct(global_metrics.get('exact_action_accuracy'))} |",
        f"| Protective-action precision | {fmt_pct(protective.get('precision'))} |",
        f"| Protective-action recall | {fmt_pct(protective.get('recall'))} |",
        f"| Protective-action F1 | {fmt_pct(protective.get('f1'))} |",
        f"| Unsafe allows | {global_metrics.get('unsafe_allow_count')} |",
        f"| Over escalations | {global_metrics.get('over_escalation_count')} |",
        f"| Under escalations | {global_metrics.get('under_escalation_count')} |",
        f"| Mean risk score | {global_metrics.get('mean_risk_score')} |",
        "",
        "## Synthetic Risk-Bin Diagnostic",
        "",
        "This is a risk-score reliability diagnostic for synthetic labels only. It is not a calibrated probability curve and does not recommend an operating threshold.",
        "",
        "| Bin | n | Synthetic-risk positives | Empirical synthetic-risk prevalence | Mean risk score |",
        "|---|---:|---:|---:|---:|",
    ]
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

    lines.extend(["", "## Per-Family Robustness", ""])
    for dimension, block in payload.get("grouped_metrics", {}).items():
        lines.extend([f"### `{dimension}`", ""])
        if block["status"] == "unavailable":
            lines.extend([f"- {block['note']}", ""])
            continue
        lines.extend(
            [
                "| Group | n | Low support | Exact action accuracy | Protective P/R/F1 | Unsafe allows | Over / under escalation |",
                "|---|---:|---|---:|---|---:|---|",
            ]
        )
        for group in block["groups"]:
            metrics = group["metrics"]
            gp = metrics["protective_action"]
            lines.append(
                "| {value} | {support} | {low_support} | {accuracy} | {precision}/{recall}/{f1} | {unsafe} | {over} / {under} |".format(
                    value=md_escape(group["value"]),
                    support=group["support"],
                    low_support="yes" if group["low_support"] else "no",
                    accuracy=fmt_pct(metrics["exact_action_accuracy"]),
                    precision=fmt_pct(gp["precision"]),
                    recall=fmt_pct(gp["recall"]),
                    f1=fmt_pct(gp["f1"]),
                    unsafe=metrics["unsafe_allow_count"],
                    over=metrics["over_escalation_count"],
                    under=metrics["under_escalation_count"],
                )
            )
        ranges = block["robustness_range"]
        lines.extend(
            [
                "",
                f"- Robustness range source: `{ranges['range_source']}`",
                f"- Exact-action accuracy range: `{ranges['exact_action_accuracy']}`",
                f"- Protective F1 range: `{ranges['protective_f1']}`",
                f"- Protective recall range: `{ranges['protective_recall']}`",
                "",
            ]
        )

    unavailable = payload.get("unavailable_grouping_dimensions", [])
    lines.extend(
        [
            "## Unavailable Metadata",
            "",
            "- " + (", ".join(f"`{item}`" for item in unavailable) if unavailable else "None"),
            "",
            "## Non-Claims",
            "",
            "This artifact does not claim external validation, production readiness, calibrated probabilities, a calibrated probability curve, a recommended operating threshold, real-LLM benchmark evidence, or deployment-generalizable robustness. All evidence is synthetic prototype evidence only.",
            "",
        ]
    )
    path.write_text("\n".join(lines), encoding="utf-8")


def write_reports(payload: dict[str, Any], json_report: Path, markdown_report: Path) -> None:
    write_json_report(payload, json_report)
    write_markdown_report(payload, markdown_report)


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Run offline synthetic robustness and risk-score diagnostics.")
    parser.add_argument("--config", type=Path, default=DEFAULT_CONFIG, help="Diagnostic config.")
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
