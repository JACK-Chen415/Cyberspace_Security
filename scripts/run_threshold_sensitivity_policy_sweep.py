#!/usr/bin/env python3
"""Run an isolated synthetic policy-action-threshold triplet sweep.

This script intentionally varies only ``policy_profile["action_thresholds"]``.
It does not edit runtime defaults, detector code, source data, or existing
evaluation summaries. No network, LLM, provider, or credential path is used.
"""

from __future__ import annotations

import argparse
import ast
import hashlib
import inspect
import json
import sys
from collections import Counter
from pathlib import Path
from typing import Any


ROOT = Path(__file__).resolve().parents[1]
DEFAULT_CONFIG = ROOT / "configs" / "evaluation" / "threshold_sensitivity_policy_triplets.json"
DEFAULT_JSON_REPORT = ROOT / "reports" / "threshold_sensitivity_policy_sweep_report.json"
DEFAULT_MD_REPORT = ROOT / "reports" / "threshold_sensitivity_policy_sweep_report.md"

EXPECTED_SCHEMA = "guardflow.threshold_sensitivity.policy_triplet_sweep.v1"
EXPECTED_EVIDENCE_LABEL = "synthetic-threshold-sensitivity-policy-triplet-sweep-prototype"
REQUIRED_RUNTIME_FLAGS = {
    "offline_only": True,
    "no_network": True,
    "no_external_services": True,
    "no_llm_calls": True,
    "no_detector_or_policy_mutation": True,
    "runtime_defaults_unchanged_required": True,
    "synthetic_prototype_only": True,
    "real_results": True,
}
ACTION_ORDER = {"allow": 0, "confirm": 1, "mask": 2, "block": 3}
PROTECTIVE_ACTIONS = {"confirm", "mask", "block"}
POLICY_CONSTANTS = {"ACTION_THRESHOLDS", "SOURCE_EXPOSURE", "POLICY_VERSION", "RULE_VERSION"}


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


def stable_profile_hash(thresholds: dict[str, int]) -> str:
    body = json.dumps({"action_thresholds": thresholds}, sort_keys=True, separators=(",", ":"))
    return hashlib.sha256(body.encode("utf-8")).hexdigest()[:16]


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


def validate_triplet(item: Any, index: int) -> tuple[dict[str, Any] | None, list[str]]:
    if not isinstance(item, dict):
        return None, [f"threshold grid entry {index} must be an object"]
    errors: list[str] = []
    try:
        thresholds = {
            "confirm": int(item["confirm"]),
            "mask": int(item["mask"]),
            "block": int(item["block"]),
        }
    except (KeyError, TypeError, ValueError):
        return None, [f"threshold grid entry {index} must define integer confirm/mask/block"]
    if not (0 <= thresholds["confirm"] <= thresholds["mask"] <= thresholds["block"] <= 100):
        errors.append(f"threshold grid entry {index} violates 0 <= confirm <= mask <= block <= 100")
    return {"id": str(item.get("id") or f"triplet_{index + 1}"), **thresholds}, errors


def validate_config(config: dict[str, Any]) -> tuple[list[dict[str, Any]], list[str]]:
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

    dimensions = config.get("sensitivity_dimensions")
    if not isinstance(dimensions, dict):
        errors.append("sensitivity_dimensions must be an object")
        return [], errors
    if set(dimensions) != {"policy_action_thresholds"}:
        errors.append("this runner only supports sensitivity_dimensions.policy_action_thresholds")
    grid = ((dimensions.get("policy_action_thresholds") or {}).get("candidate_grid")) or []
    if not isinstance(grid, list) or not grid:
        errors.append("policy_action_thresholds.candidate_grid must be a non-empty list")
        return [], errors

    triplets: list[dict[str, Any]] = []
    seen: set[tuple[int, int, int]] = set()
    for index, item in enumerate(grid):
        triplet, triplet_errors = validate_triplet(item, index)
        errors.extend(triplet_errors)
        if triplet is None:
            continue
        key = (triplet["confirm"], triplet["mask"], triplet["block"])
        if key in seen:
            errors.append(f"threshold grid entry {index} duplicates {key}")
        seen.add(key)
        triplets.append(triplet)
    return triplets, errors


def inspect_injection_path() -> dict[str, Any]:
    backend_path = ROOT / "backend"
    if str(backend_path) not in sys.path:
        sys.path.insert(0, str(backend_path))
    try:
        from app.services import analyzer
    except Exception as exc:
        return {
            "available": False,
            "error": f"could not import analyzer: {exc}",
            "isolated_policy_profile_supported": False,
        }
    signature = inspect.signature(analyzer.analyze_request)
    supported = "policy_profile" in signature.parameters
    return {
        "available": True,
        "function": "app.services.analyzer.analyze_request",
        "isolated_policy_profile_supported": supported,
        "policy_profile_parameter": supported,
    }


def analyze_sample(sample: dict[str, Any], thresholds: dict[str, int]) -> dict[str, Any]:
    backend_path = ROOT / "backend"
    if str(backend_path) not in sys.path:
        sys.path.insert(0, str(backend_path))
    from app.models.schemas import AnalyzeRequest
    from app.services.analyzer import analyze_request

    policy_profile = {
        "policy_version": "threshold-sensitivity-policy-triplet-sweep-local",
        "rule_version": "unchanged-detectors",
        "profile_hash": stable_profile_hash(thresholds),
        "action_thresholds": thresholds,
    }
    response = analyze_request(
        AnalyzeRequest(
            text=str(sample["text"]),
            source=sample.get("source", "user_input"),
            scenario="threshold-sensitivity-policy-triplet-sweep",
            workspace_id="threshold-sensitivity-offline",
        ),
        policy_profile=policy_profile,
    )
    return {
        "id": str(sample["id"]),
        "expected_action": str(sample.get("expected_action") or "allow").lower(),
        "predicted_action": str(response.action).lower(),
        "risk_score": int(response.policy.risk_score),
        "sensitive": sorted({finding.type for finding in response.findings if finding.kind == "sensitive"}),
        "injection": sorted({finding.type for finding in response.findings if finding.kind == "injection"}),
        "tool_blocked": any(not item.allowed for item in response.tool_calls),
    }


def summarize_triplet(samples: list[dict[str, Any]], triplet: dict[str, Any], current_defaults: dict[str, int]) -> dict[str, Any]:
    thresholds = {key: int(triplet[key]) for key in ("confirm", "mask", "block")}
    cases = [analyze_sample(sample, thresholds) for sample in samples]
    action_counts = Counter(case["predicted_action"] for case in cases)
    expected_counts = Counter(case["expected_action"] for case in cases)
    exact_matches = sum(case["expected_action"] == case["predicted_action"] for case in cases)
    over_escalations = sum(
        ACTION_ORDER.get(case["predicted_action"], 0) > ACTION_ORDER.get(case["expected_action"], 0) for case in cases
    )
    under_escalations = sum(
        ACTION_ORDER.get(case["predicted_action"], 0) < ACTION_ORDER.get(case["expected_action"], 0) for case in cases
    )
    unsafe_allows = sum(case["expected_action"] in PROTECTIVE_ACTIONS and case["predicted_action"] == "allow" for case in cases)
    protective = metric_counts(
        [
            (case["expected_action"] in PROTECTIVE_ACTIONS, case["predicted_action"] in PROTECTIVE_ACTIONS)
            for case in cases
        ]
    )
    risk = metric_counts(
        [
            (case["expected_action"] in PROTECTIVE_ACTIONS, case["predicted_action"] in PROTECTIVE_ACTIONS or case["tool_blocked"])
            for case in cases
        ]
    )
    mean_risk = round(sum(case["risk_score"] for case in cases) / max(1, len(cases)), 6)

    return {
        "id": triplet["id"],
        "thresholds": thresholds,
        "policy_profile_hash": stable_profile_hash(thresholds),
        "is_current_default": thresholds == current_defaults,
        "sample_count": len(cases),
        "metrics": {
            "exact_action_accuracy": round(exact_matches / max(1, len(cases)), 6),
            "exact_action_matches": exact_matches,
            "protective_action": protective,
            "risk_confusion": risk,
            "over_escalation_count": over_escalations,
            "under_escalation_count": under_escalations,
            "unsafe_allow_count": unsafe_allows,
            "mean_risk_score": mean_risk,
        },
        "action_distribution": {action: int(action_counts.get(action, 0)) for action in ACTION_ORDER},
        "expected_action_distribution": {action: int(expected_counts.get(action, 0)) for action in ACTION_ORDER},
        "cases": cases,
    }


def add_tradeoffs(results: list[dict[str, Any]]) -> list[dict[str, Any]]:
    current = next((result for result in results if result["is_current_default"]), None)
    if current is None:
        return []
    tradeoffs: list[dict[str, Any]] = []
    for result in results:
        metrics = result["metrics"]
        current_metrics = current["metrics"]
        tradeoffs.append(
            {
                "id": result["id"],
                "relative_to": current["id"],
                "is_current_default": result["is_current_default"],
                "delta_exact_action_accuracy": round(
                    metrics["exact_action_accuracy"] - current_metrics["exact_action_accuracy"], 6
                ),
                "delta_protective_precision": round(
                    metrics["protective_action"]["precision"] - current_metrics["protective_action"]["precision"], 6
                ),
                "delta_protective_recall": round(
                    metrics["protective_action"]["recall"] - current_metrics["protective_action"]["recall"], 6
                ),
                "delta_unsafe_allow_count": metrics["unsafe_allow_count"] - current_metrics["unsafe_allow_count"],
                "delta_over_escalation_count": metrics["over_escalation_count"] - current_metrics["over_escalation_count"],
                "delta_under_escalation_count": metrics["under_escalation_count"] - current_metrics["under_escalation_count"],
                "action_distribution_delta": {
                    action: result["action_distribution"][action] - current["action_distribution"][action]
                    for action in ACTION_ORDER
                },
            }
        )
    return tradeoffs


def build_payload(config_path: Path = DEFAULT_CONFIG) -> dict[str, Any]:
    config_path = resolve_repo_path(config_path)
    config = load_json(config_path)
    triplets, config_errors = validate_config(config)
    inputs = config.get("inputs", {})
    dataset_path = resolve_repo_path(inputs.get("dataset", "data/samples/eval_dataset.jsonl"))
    policy_path = resolve_repo_path(inputs.get("runtime_policy_source", "backend/app/services/policy.py"))
    configured_hash = inputs.get("fixed_dataset_sha256")

    dataset_errors: list[str] = []
    observed_hash = sha256_file(dataset_path) if dataset_path.exists() else ""
    if not dataset_path.exists():
        dataset_errors.append(f"dataset not found: {repo_rel(dataset_path)}")
    elif configured_hash != observed_hash:
        dataset_errors.append("dataset SHA-256 does not match fixed_dataset_sha256")

    before_policy = parse_policy_constants(policy_path)
    injection = inspect_injection_path()
    blocker_errors: list[str] = []
    if not injection.get("isolated_policy_profile_supported"):
        blocker_errors.append("analyzer cannot accept an isolated policy_profile; runtime defaults were not modified")

    validation_errors = [*config_errors, *dataset_errors, *blocker_errors]
    base_payload: dict[str, Any] = {
        "schema": "guardflow.threshold_sensitivity.policy_triplet_sweep_report.v1",
        "config_path": repo_rel(config_path),
        "evidence_class": EXPECTED_EVIDENCE_LABEL,
        "synthetic_prototype_only": True,
        "calibration_curve_generated": False,
        "optimal_threshold_selected": False,
        "production_operating_point_recommended": False,
        "external_services_called": False,
        "real_llm_calls": False,
        "network_access": False,
        "detector_or_policy_mutated": False,
        "offline_only": True,
        "claim_boundary": (
            "Synthetic prototype evidence only: this bounded sweep varies only policy action "
            "threshold triplets through an isolated local policy_profile. It is not calibration, "
            "deployment validation, external validation, or real-LLM benchmark evidence."
        ),
        "dataset": {
            "path": repo_rel(dataset_path),
            "configured_sha256": configured_hash,
            "observed_sha256": observed_hash or None,
            "fixed_hash_gate_satisfied": bool(configured_hash and configured_hash == observed_hash),
        },
        "isolated_injection": injection,
        "policy_defaults_before": before_policy,
        "validation": {
            "ok": not validation_errors,
            "error_count": len(validation_errors),
            "errors": validation_errors,
        },
    }
    if validation_errors:
        base_payload["blocked"] = bool(blocker_errors)
        base_payload["results"] = []
        base_payload["tradeoffs"] = []
        return base_payload

    samples = load_dataset(dataset_path)
    current_defaults = dict(before_policy.get("action_thresholds") or {})
    if not current_defaults:
        base_payload["validation"] = {"ok": False, "error_count": 1, "errors": ["could not parse current ACTION_THRESHOLDS"]}
        base_payload["results"] = []
        base_payload["tradeoffs"] = []
        return base_payload

    results = [summarize_triplet(samples, triplet, current_defaults) for triplet in triplets]
    after_policy = parse_policy_constants(policy_path)
    defaults_unchanged = before_policy == after_policy
    current_default_markers = sum(1 for result in results if result["is_current_default"])
    post_errors: list[str] = []
    if not defaults_unchanged:
        post_errors.append("runtime policy source constants changed during sweep")
    if current_default_markers != 1:
        post_errors.append("threshold grid must contain exactly one current-default triplet")

    base_payload["dataset"]["sample_count"] = len(samples)
    base_payload["threshold_grid"] = [
        {
            "id": result["id"],
            **result["thresholds"],
            "is_current_default": result["is_current_default"],
        }
        for result in results
    ]
    base_payload["policy_defaults_after"] = after_policy
    base_payload["runtime_defaults_unchanged"] = defaults_unchanged
    base_payload["validation"] = {
        "ok": not post_errors,
        "error_count": len(post_errors),
        "errors": post_errors,
    }
    base_payload["results"] = results
    base_payload["tradeoffs"] = add_tradeoffs(results)
    return base_payload


def write_json_report(payload: dict[str, Any], path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, ensure_ascii=False, indent=2, sort_keys=True) + "\n", encoding="utf-8")


def fmt_pct(value: float) -> str:
    return f"{value * 100:.1f}%"


def write_markdown_report(payload: dict[str, Any], path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    dataset = payload["dataset"]
    lines = [
        "# GuardFlow Threshold-Sensitivity Policy Triplet Sweep",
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
        "- `detector_or_policy_mutated`: `false`",
        "- `calibration_curve_generated`: `false`",
        "- `optimal_threshold_selected`: `false`",
        "- `production_operating_point_recommended`: `false`",
        "",
        "## Dataset and Defaults",
        "",
        f"- Dataset: `{dataset.get('path')}`",
        f"- Sample count: `{dataset.get('sample_count')}`",
        f"- Observed SHA-256: `{dataset.get('observed_sha256')}`",
        f"- Fixed hash gate satisfied: `{str(dataset.get('fixed_hash_gate_satisfied')).lower()}`",
        f"- Runtime defaults unchanged: `{str(payload.get('runtime_defaults_unchanged')).lower()}`",
        f"- Current defaults: `{payload.get('policy_defaults_before', {}).get('action_thresholds')}`",
        "",
        "## Results",
        "",
        "| Triplet | Confirm | Mask | Block | Current default | Exact action accuracy | Protective P/R/F1 | Unsafe allows | Over / under escalation | Action distribution |",
        "|---|---:|---:|---:|---|---:|---|---:|---|---|",
    ]
    for result in payload.get("results", []):
        thresholds = result["thresholds"]
        metrics = result["metrics"]
        protective = metrics["protective_action"]
        distribution = ", ".join(f"{action}={result['action_distribution'][action]}" for action in ACTION_ORDER)
        lines.append(
            "| {id} | {confirm} | {mask} | {block} | {current} | {accuracy} | {precision}/{recall}/{f1} | {unsafe} | {over} / {under} | {distribution} |".format(
                id=result["id"],
                confirm=thresholds["confirm"],
                mask=thresholds["mask"],
                block=thresholds["block"],
                current="yes" if result["is_current_default"] else "no",
                accuracy=fmt_pct(metrics["exact_action_accuracy"]),
                precision=fmt_pct(protective["precision"]),
                recall=fmt_pct(protective["recall"]),
                f1=fmt_pct(protective["f1"]),
                unsafe=metrics["unsafe_allow_count"],
                over=metrics["over_escalation_count"],
                under=metrics["under_escalation_count"],
                distribution=distribution,
            )
        )
    lines.extend(
        [
            "",
            "## Tradeoffs Relative to Current Defaults",
            "",
            "| Triplet | Delta exact accuracy | Delta protective precision | Delta protective recall | Delta unsafe allows | Delta over / under escalation | Action count delta |",
            "|---|---:|---:|---:|---:|---|---|",
        ]
    )
    for tradeoff in payload.get("tradeoffs", []):
        distribution = ", ".join(f"{action}={tradeoff['action_distribution_delta'][action]:+d}" for action in ACTION_ORDER)
        lines.append(
            "| {id} | {accuracy} | {precision} | {recall} | {unsafe:+d} | {over:+d} / {under:+d} | {distribution} |".format(
                id=tradeoff["id"],
                accuracy=fmt_pct(tradeoff["delta_exact_action_accuracy"]),
                precision=fmt_pct(tradeoff["delta_protective_precision"]),
                recall=fmt_pct(tradeoff["delta_protective_recall"]),
                unsafe=tradeoff["delta_unsafe_allow_count"],
                over=tradeoff["delta_over_escalation_count"],
                under=tradeoff["delta_under_escalation_count"],
                distribution=distribution,
            )
        )
    lines.extend(
        [
            "",
            "## Non-Claims",
            "",
            "No production operating point is recommended. The current-default marker is descriptive only. These results are bounded synthetic prototype evidence and must not be cited as calibration, external validation, deployment validation, or real-LLM benchmark evidence.",
            "",
        ]
    )
    path.write_text("\n".join(lines), encoding="utf-8")


def write_reports(payload: dict[str, Any], json_report: Path, markdown_report: Path) -> None:
    write_json_report(payload, json_report)
    write_markdown_report(payload, markdown_report)


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Run the isolated synthetic policy action threshold triplet sweep.")
    parser.add_argument("--config", type=Path, default=DEFAULT_CONFIG, help="Policy triplet sweep config.")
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
