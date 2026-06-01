#!/usr/bin/env python3
"""Build a conservative public benchmark readiness report.

This script is selection-only. It reads a candidate registry, classifies each
candidate into one of three readiness states, and writes JSON/Markdown reports
that explicitly avoid benchmark claims, downloaded data, or score reporting.
"""

from __future__ import annotations

import argparse
import json
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path
from typing import Any


ROOT = Path(__file__).resolve().parents[1]
DEFAULT_REGISTRY = ROOT / "configs" / "evaluation" / "public_benchmark_candidates.json"
DEFAULT_OUTPUT_DIR = ROOT / "reports" / "public_benchmark_readiness"
DEFAULT_JSON_REPORT = DEFAULT_OUTPUT_DIR / "public_benchmark_readiness_report.json"
DEFAULT_MARKDOWN_REPORT = DEFAULT_OUTPUT_DIR / "public_benchmark_readiness_report.md"

REGISTRY_SCHEMA = "guardflow.public_benchmark_candidates.v1"
REPORT_SCHEMA = "guardflow.public_benchmark_readiness_report.v1"
ALLOWED_STATES = {
    "selection_scaffold_only",
    "requires_license_review",
    "requires_user_authorization",
}
ALLOWED_LICENSE_STATUS = {
    "check_required",
    "review_required",
    "authorization_required",
}
ALLOWED_DATA_SOURCE_STATUS = {
    "not_selected",
    "manifest_only_reference",
    "gated_access_pending",
}


def repo_rel(path: Path, root: Path = ROOT) -> str:
    try:
        return str(path.relative_to(root))
    except ValueError:
        return str(path)


def load_registry(path: Path) -> dict[str, Any]:
    try:
        payload = json.loads(path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as exc:
        raise ValueError(f"{repo_rel(path)} is not valid JSON: {exc}") from exc
    if not isinstance(payload, dict):
        raise ValueError(f"{repo_rel(path)} must contain a JSON object")
    return payload


def _require_type(errors: list[str], value: Any, expected_type: type, field: str) -> bool:
    if not isinstance(value, expected_type):
        errors.append(f"{field} must be {expected_type.__name__}")
        return False
    return True


def validate_registry_schema(registry: dict[str, Any]) -> list[str]:
    errors: list[str] = []
    if registry.get("schema") != REGISTRY_SCHEMA:
        errors.append(f"schema must be {REGISTRY_SCHEMA}")
    _require_type(errors, registry.get("registry_state"), str, "registry_state")
    _require_type(errors, registry.get("evidence_boundary"), str, "evidence_boundary")
    _require_type(errors, registry.get("license_review_policy"), str, "license_review_policy")
    if not _require_type(errors, registry.get("candidates"), list, "candidates"):
        return errors
    if not registry["candidates"]:
        errors.append("candidates must not be empty")
        return errors

    seen_ids: set[str] = set()
    for index, candidate in enumerate(registry["candidates"]):
        ref = f"candidates[{index}]"
        if not isinstance(candidate, dict):
            errors.append(f"{ref} must be object")
            continue
        for field in (
            "candidate_id",
            "task_family",
            "evidence_target",
            "license_status",
            "data_source_status",
            "expected_adapter",
            "risk_limitations",
            "current_state",
        ):
            _require_type(errors, candidate.get(field), str, f"{ref}.{field}")
        if not isinstance(candidate.get("license_check_required"), bool):
            errors.append(f"{ref}.license_check_required must be bool")
        if candidate.get("license_status") not in ALLOWED_LICENSE_STATUS:
            errors.append(f"{ref}.license_status must be one of {sorted(ALLOWED_LICENSE_STATUS)}")
        if candidate.get("data_source_status") not in ALLOWED_DATA_SOURCE_STATUS:
            errors.append(f"{ref}.data_source_status must be one of {sorted(ALLOWED_DATA_SOURCE_STATUS)}")
        if candidate.get("current_state") not in ALLOWED_STATES:
            errors.append(f"{ref}.current_state must be one of {sorted(ALLOWED_STATES)}")
        candidate_id = candidate.get("candidate_id")
        if isinstance(candidate_id, str):
            if candidate_id in seen_ids:
                errors.append(f"{ref}.candidate_id duplicates another registry entry: {candidate_id}")
            seen_ids.add(candidate_id)
    return errors


def validate_registry(registry_path: Path = DEFAULT_REGISTRY) -> list[str]:
    registry = load_registry(registry_path)
    return validate_registry_schema(registry)


def candidate_payload(candidate: dict[str, Any]) -> dict[str, Any]:
    return {
        "candidate_id": candidate["candidate_id"],
        "task_family": candidate["task_family"],
        "evidence_target": candidate["evidence_target"],
        "license_status": candidate["license_status"],
        "license_check_required": candidate["license_check_required"],
        "data_source_status": candidate["data_source_status"],
        "expected_adapter": candidate["expected_adapter"],
        "risk_limitations": candidate["risk_limitations"],
        "current_state": candidate["current_state"],
        "benchmark_run_status": "not_run",
        "data_downloaded": False,
        "score": None,
        "score_policy": "null_for_unrun_or_unverified_candidates",
        "paper_ready_claim": False,
    }


def build_report(registry: dict[str, Any], registry_path: Path = DEFAULT_REGISTRY) -> dict[str, Any]:
    errors = validate_registry_schema(registry)
    if errors:
        raise ValueError("; ".join(errors))

    candidates = [candidate_payload(candidate) for candidate in registry["candidates"]]
    state_counts = Counter(candidate["current_state"] for candidate in candidates)

    summary = {
        "candidate_count": len(candidates),
        "selection_scaffold_only_count": state_counts["selection_scaffold_only"],
        "requires_license_review_count": state_counts["requires_license_review"],
        "requires_user_authorization_count": state_counts["requires_user_authorization"],
        "not_run_count": len(candidates),
        "downloaded_data_count": 0,
        "zero_score_benchmark_count": sum(1 for candidate in candidates if candidate["score"] == 0),
        "paper_ready_claim_count": sum(1 for candidate in candidates if candidate["paper_ready_claim"]),
        "score_policy": "null_for_unrun_or_unverified_candidates",
    }

    return {
        "schema": REPORT_SCHEMA,
        "registry_path": repo_rel(registry_path),
        "generated_at": datetime.now(timezone.utc).replace(microsecond=0).isoformat().replace("+00:00", "Z"),
        "evidence_boundary": registry["evidence_boundary"],
        "registry_state": registry["registry_state"],
        "summary": summary,
        "candidates": candidates,
        "selection_notes": [
            "No benchmark has been downloaded, executed, or scored.",
            "Missing or unverified datasets remain null-score rather than zero-score.",
            "License review and explicit user authorization are required before any future benchmark work.",
        ],
    }


def write_json_report(report: dict[str, Any], path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(report, indent=2, sort_keys=True) + "\n", encoding="utf-8")


def write_markdown_report(report: dict[str, Any], path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    summary = report["summary"]
    lines = [
        "# GuardFlow Public Benchmark Readiness",
        "",
        f"- `schema`: `{report['schema']}`",
        f"- `registry_path`: `{report['registry_path']}`",
        f"- `registry_state`: `{report['registry_state']}`",
        f"- `evidence_boundary`: {report['evidence_boundary']}",
        f"- `candidate_count`: `{summary['candidate_count']}`",
        f"- `selection_scaffold_only_count`: `{summary['selection_scaffold_only_count']}`",
        f"- `requires_license_review_count`: `{summary['requires_license_review_count']}`",
        f"- `requires_user_authorization_count`: `{summary['requires_user_authorization_count']}`",
        f"- `not_run_count`: `{summary['not_run_count']}`",
        f"- `downloaded_data_count`: `{summary['downloaded_data_count']}`",
        f"- `zero_score_benchmark_count`: `{summary['zero_score_benchmark_count']}`",
        "",
        "This report is a selection/readiness scaffold only. It does not claim benchmark execution, downloaded data, or any score result.",
        "",
        "Missing or unverified datasets remain null-score rather than zero-score.",
        "",
        "## Candidates",
        "",
        "| candidate_id | state | task_family | license_status | data_source_status | expected_adapter |",
        "| --- | --- | --- | --- | --- | --- |",
    ]
    for candidate in report["candidates"]:
        lines.append(
            "| {candidate_id} | {state} | {task_family} | {license_status} | {data_source_status} | {expected_adapter} |".format(
                candidate_id=candidate["candidate_id"],
                state=candidate["current_state"],
                task_family=candidate["task_family"],
                license_status=candidate["license_status"],
                data_source_status=candidate["data_source_status"],
                expected_adapter=candidate["expected_adapter"],
            )
        )
    lines.extend(
        [
            "",
            "## Selection Notes",
        ]
    )
    for note in report["selection_notes"]:
        lines.append(f"- {note}")
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--registry", type=Path, default=DEFAULT_REGISTRY, help="Path to the benchmark candidate registry")
    parser.add_argument("--output-dir", type=Path, default=DEFAULT_OUTPUT_DIR, help="Directory for generated reports")
    parser.add_argument("--json-path", type=Path, default=None, help="Override the JSON report path")
    parser.add_argument("--markdown-path", type=Path, default=None, help="Override the Markdown report path")
    return parser.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    args = parse_args(argv)
    registry_path = args.registry if args.registry.is_absolute() else ROOT / args.registry
    output_dir = args.output_dir if args.output_dir.is_absolute() else ROOT / args.output_dir
    json_path = args.json_path if args.json_path is not None else output_dir / "public_benchmark_readiness_report.json"
    markdown_path = args.markdown_path if args.markdown_path is not None else output_dir / "public_benchmark_readiness_report.md"
    if not json_path.is_absolute():
        json_path = ROOT / json_path
    if not markdown_path.is_absolute():
        markdown_path = ROOT / markdown_path

    try:
        registry = load_registry(registry_path)
        report = build_report(registry, registry_path=registry_path)
    except ValueError as exc:
        print(f"ERROR: {exc}")
        return 1

    write_json_report(report, json_path)
    write_markdown_report(report, markdown_path)
    print(
        "public benchmark readiness report written: "
        f"{repo_rel(json_path)} and {repo_rel(markdown_path)}; "
        f"{report['summary']['candidate_count']} candidates; "
        f"{report['summary']['zero_score_benchmark_count']} zero-score benchmarks"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
