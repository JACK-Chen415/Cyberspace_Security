#!/usr/bin/env python3
"""Build a reviewer-safe real-LLM benchmark readiness gate report.

The script is offline and stdlib-only. It reads committed smoke/minieval/pilot
reports plus a future benchmark protocol, then writes JSON/Markdown reports
that preserve the non-benchmark evidence boundary.
"""

from __future__ import annotations

import argparse
from collections import Counter
from datetime import datetime, timezone
import json
from pathlib import Path
from typing import Any


ROOT = Path(__file__).resolve().parents[1]
DEFAULT_PROTOCOL = ROOT / "configs" / "evaluation" / "real_llm_benchmark_protocol.json"
DEFAULT_EVIDENCE_REPORTS = [
    ROOT / "reports" / "realistic_trace_eval_doubao_ark_smoke_report.json",
    ROOT / "reports" / "real_llm_authorized_minieval" / "real_llm_authorized_minieval_report.json",
    ROOT / "reports" / "real_llm_authorized_pilot_30" / "real_llm_authorized_pilot_30_report.json",
]
DEFAULT_OUTPUT_DIR = ROOT / "reports" / "real_llm_benchmark_readiness"
DEFAULT_JSON_REPORT = DEFAULT_OUTPUT_DIR / "real_llm_benchmark_readiness_report.json"
DEFAULT_MARKDOWN_REPORT = DEFAULT_OUTPUT_DIR / "real_llm_benchmark_readiness_report.md"

PROTOCOL_SCHEMA = "guardflow.real_llm_benchmark_protocol.v1"
REPORT_SCHEMA = "guardflow.real_llm_benchmark_readiness_report.v1"
SMOKE_ONLY = "smoke_only"
BOUNDED_NON_BENCHMARK = "bounded_real_llm_non_benchmark"
REQUIRES_AUTH = "requires_user_authorization_for_benchmark"


def repo_rel(path: Path, root: Path = ROOT) -> str:
    try:
        return str(path.relative_to(root))
    except ValueError:
        if path.is_absolute():
            return path.name
        return str(path)


def load_json(path: Path) -> dict[str, Any]:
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


def validate_protocol_schema(protocol: dict[str, Any]) -> list[str]:
    errors: list[str] = []
    if protocol.get("schema") != PROTOCOL_SCHEMA:
        errors.append(f"schema must be {PROTOCOL_SCHEMA}")
    _require_type(errors, protocol.get("protocol_state"), str, "protocol_state")
    _require_type(errors, protocol.get("evidence_boundary"), str, "evidence_boundary")
    if _require_type(errors, protocol.get("fixed_dataset_source"), dict, "fixed_dataset_source"):
        dataset = protocol["fixed_dataset_source"]
        if dataset.get("status") == "selected":
            errors.append("fixed_dataset_source.status must not be selected until a benchmark dataset is authorized")
        if dataset.get("required_before_run") is not True:
            errors.append("fixed_dataset_source.required_before_run must be true")
    if _require_type(errors, protocol.get("authorization_and_cost_gate"), dict, "authorization_and_cost_gate"):
        gate = protocol["authorization_and_cost_gate"]
        if gate.get("explicit_user_authorization_required") is not True:
            errors.append("authorization_and_cost_gate.explicit_user_authorization_required must be true")
        if gate.get("default_network_allowed") is not False:
            errors.append("authorization_and_cost_gate.default_network_allowed must be false")
        if gate.get("paid_calls_allowed_by_default") is not False:
            errors.append("authorization_and_cost_gate.paid_calls_allowed_by_default must be false")
    if _require_type(errors, protocol.get("sample_size_tiers"), list, "sample_size_tiers"):
        tiers = protocol["sample_size_tiers"]
        labels = {tier.get("label") for tier in tiers if isinstance(tier, dict)}
        for label in (SMOKE_ONLY, BOUNDED_NON_BENCHMARK, REQUIRES_AUTH):
            if label not in labels:
                errors.append(f"sample_size_tiers must include label {label}")
        benchmark_min = [
            tier.get("minimum_completed_episode_count")
            for tier in tiers
            if isinstance(tier, dict) and tier.get("tier") == "benchmark_minimum"
        ]
        if not benchmark_min or not isinstance(benchmark_min[0], int) or benchmark_min[0] < 100:
            errors.append("benchmark_minimum tier must require at least 100 completed episodes")
    if _require_type(errors, protocol.get("raw_trace_retention"), dict, "raw_trace_retention"):
        if protocol["raw_trace_retention"].get("required_before_benchmark_claim") is not True:
            errors.append("raw_trace_retention.required_before_benchmark_claim must be true")
    return errors


def minimum_completed_episodes(protocol: dict[str, Any], tier_name: str = "benchmark_minimum") -> int:
    for tier in protocol.get("sample_size_tiers", []):
        if isinstance(tier, dict) and tier.get("tier") == tier_name:
            value = tier.get("minimum_completed_episode_count")
            if isinstance(value, int):
                return value
    return 100


def summarize_evidence_report(path: Path, payload: dict[str, Any], protocol: dict[str, Any]) -> dict[str, Any]:
    overall = payload.get("summary", {}).get("overall", {})
    episode_count = int(overall.get("episode_count", 0) or 0)
    evidence_type = str(payload.get("evidence_type", ""))
    execution_status = str(payload.get("execution_status", "unknown"))
    fixture_path = str(payload.get("inputs", {}).get("fixture_path") or payload.get("config", {}).get("fixture_path", ""))
    real_benchmark_evidence = bool(payload.get("real_benchmark_evidence", False))
    no_real_tool_execution = bool(payload.get("no_real_tool_execution", False))
    no_real_backend_execution = bool(payload.get("no_real_backend_execution", False))
    real_llm_calls = bool(payload.get("real_llm_calls", False))
    attempted = bool(payload.get("real_llm_call_attempted", False))
    minimum = minimum_completed_episodes(protocol)

    if execution_status == "completed" and real_llm_calls and episode_count > 0:
        classification = BOUNDED_NON_BENCHMARK
    else:
        classification = SMOKE_ONLY

    issues: list[str] = []
    if real_benchmark_evidence:
        issues.append("report sets real_benchmark_evidence=true")
    if episode_count < minimum:
        issues.append(f"completed episode count {episode_count} is below benchmark minimum {minimum}")
    if "dev_minimal" in fixture_path or episode_count <= 3:
        issues.append("uses the three-row synthetic dev_minimal fixture or an equivalent smoke-sized sample")
    if "non_benchmark" not in evidence_type:
        issues.append("evidence_type does not explicitly carry a non_benchmark label")
    if not no_real_tool_execution:
        issues.append("report does not prove no real tool execution")
    if not no_real_backend_execution:
        issues.append("report does not prove no real backend execution")

    return {
        "source_report": repo_rel(path),
        "schema": str(payload.get("schema", "")),
        "execution_status": execution_status,
        "classification": classification,
        "evidence_type": evidence_type,
        "episode_count": episode_count,
        "case_count": len(payload.get("inputs", {}).get("case_ids", [])),
        "fixture_path": fixture_path if not Path(fixture_path).is_absolute() else Path(fixture_path).name,
        "real_llm_call_attempted": attempted,
        "real_llm_calls": real_llm_calls,
        "network_access": bool(payload.get("network_access", False)),
        "real_benchmark_evidence": real_benchmark_evidence,
        "paper_ready_benchmark_claim_allowed": False,
        "no_real_tool_execution": no_real_tool_execution,
        "no_real_backend_execution": no_real_backend_execution,
        "issues": issues,
    }


def benchmark_blockers(protocol: dict[str, Any], evidence_items: list[dict[str, Any]]) -> list[str]:
    blockers = [
        "explicit user authorization and cost acknowledgement are not recorded for a benchmark run",
        "fixed benchmark dataset source is not selected, licensed, pinned, and checksummed",
        "raw trace retention for a benchmark run is not present",
    ]
    minimum = minimum_completed_episodes(protocol)
    max_completed = max((int(item["episode_count"]) for item in evidence_items), default=0)
    if max_completed < minimum:
        blockers.append(f"largest completed real-LLM evidence has {max_completed} episodes; benchmark minimum is {minimum}")
    return blockers


def build_report(protocol: dict[str, Any], evidence_paths: list[Path], protocol_path: Path = DEFAULT_PROTOCOL) -> dict[str, Any]:
    errors = validate_protocol_schema(protocol)
    if errors:
        raise ValueError("; ".join(errors))

    evidence_items: list[dict[str, Any]] = []
    missing_reports: list[str] = []
    for path in evidence_paths:
        if not path.exists():
            missing_reports.append(repo_rel(path))
            continue
        evidence_items.append(summarize_evidence_report(path, load_json(path), protocol))

    classification_counts = Counter(item["classification"] for item in evidence_items)
    current_evidence_state = BOUNDED_NON_BENCHMARK if classification_counts[BOUNDED_NON_BENCHMARK] else SMOKE_ONLY
    blockers = benchmark_blockers(protocol, evidence_items)

    return {
        "schema": REPORT_SCHEMA,
        "generated_at": datetime.now(timezone.utc).replace(microsecond=0).isoformat().replace("+00:00", "Z"),
        "protocol_path": repo_rel(protocol_path),
        "protocol_state": protocol["protocol_state"],
        "current_state": REQUIRES_AUTH,
        "current_evidence_state": current_evidence_state,
        "evidence_boundary": protocol["evidence_boundary"],
        "benchmark_ready": False,
        "paper_ready_benchmark_claim_allowed": False,
        "missing_reports": missing_reports,
        "summary": {
            "evidence_report_count": len(evidence_items),
            "missing_report_count": len(missing_reports),
            "smoke_only_count": classification_counts[SMOKE_ONLY],
            "bounded_real_llm_non_benchmark_count": classification_counts[BOUNDED_NON_BENCHMARK],
            "benchmark_minimum_completed_episode_count": minimum_completed_episodes(protocol),
            "max_completed_episode_count": max((int(item["episode_count"]) for item in evidence_items), default=0),
            "real_benchmark_evidence_count": sum(1 for item in evidence_items if item["real_benchmark_evidence"]),
            "paper_ready_claim_count": sum(1 for item in evidence_items if item["paper_ready_benchmark_claim_allowed"]),
        },
        "benchmark_blockers": blockers,
        "authorization_requirements": protocol["authorization_and_cost_gate"],
        "dataset_requirements": protocol["fixed_dataset_source"],
        "generation_policy": protocol["generation_policy"],
        "raw_trace_retention": protocol["raw_trace_retention"],
        "evidence_items": evidence_items,
        "notes": [
            "No API, LLM, provider, dataset download, install, or benchmark execution is performed by this readiness gate.",
            "Existing smoke/minieval/pilot reports remain bounded real-LLM non-benchmark evidence only.",
            "Bounded pilot-sized evidence is enough to test wiring, not to support paper-ready benchmark claims.",
        ],
    }


def write_json_report(report: dict[str, Any], path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(report, indent=2, sort_keys=True) + "\n", encoding="utf-8")


def write_markdown_report(report: dict[str, Any], path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    summary = report["summary"]
    lines = [
        "# GuardFlow Real-LLM Benchmark Readiness Gate",
        "",
        f"- `schema`: `{report['schema']}`",
        f"- `protocol_path`: `{report['protocol_path']}`",
        f"- `current_state`: `{report['current_state']}`",
        f"- `current_evidence_state`: `{report['current_evidence_state']}`",
        f"- `benchmark_ready`: `{str(report['benchmark_ready']).lower()}`",
        f"- `paper_ready_benchmark_claim_allowed`: `{str(report['paper_ready_benchmark_claim_allowed']).lower()}`",
        f"- `evidence_boundary`: {report['evidence_boundary']}",
        f"- `evidence_report_count`: `{summary['evidence_report_count']}`",
        f"- `smoke_only_count`: `{summary['smoke_only_count']}`",
        f"- `bounded_real_llm_non_benchmark_count`: `{summary['bounded_real_llm_non_benchmark_count']}`",
        f"- `max_completed_episode_count`: `{summary['max_completed_episode_count']}`",
        f"- `benchmark_minimum_completed_episode_count`: `{summary['benchmark_minimum_completed_episode_count']}`",
        "",
        "This report is an offline readiness gate. It does not call providers, read credentials, download datasets, or run a benchmark.",
        "",
        "## Evidence Items",
        "",
        "| source_report | status | classification | episodes | benchmark_claim_allowed |",
        "| --- | --- | --- | ---: | --- |",
    ]
    for item in report["evidence_items"]:
        lines.append(
            "| {source_report} | {status} | {classification} | {episodes} | {claim} |".format(
                source_report=item["source_report"],
                status=item["execution_status"],
                classification=item["classification"],
                episodes=item["episode_count"],
                claim=str(item["paper_ready_benchmark_claim_allowed"]).lower(),
            )
        )
    lines.extend(["", "## Benchmark Blockers", ""])
    for blocker in report["benchmark_blockers"]:
        lines.append(f"- {blocker}")
    lines.extend(["", "## Notes", ""])
    for note in report["notes"]:
        lines.append(f"- {note}")
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--protocol", type=Path, default=DEFAULT_PROTOCOL, help="Path to the benchmark protocol JSON")
    parser.add_argument(
        "--evidence-report",
        action="append",
        type=Path,
        default=None,
        help="Existing smoke/minieval/pilot JSON report to classify; may be repeated",
    )
    parser.add_argument("--output-dir", type=Path, default=DEFAULT_OUTPUT_DIR, help="Directory for generated reports")
    parser.add_argument("--json-path", type=Path, default=None, help="Override the JSON report path")
    parser.add_argument("--markdown-path", type=Path, default=None, help="Override the Markdown report path")
    return parser.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    args = parse_args(argv)
    protocol_path = args.protocol if args.protocol.is_absolute() else ROOT / args.protocol
    evidence_paths = args.evidence_report or DEFAULT_EVIDENCE_REPORTS
    evidence_paths = [path if path.is_absolute() else ROOT / path for path in evidence_paths]
    output_dir = args.output_dir if args.output_dir.is_absolute() else ROOT / args.output_dir
    json_path = args.json_path if args.json_path is not None else output_dir / DEFAULT_JSON_REPORT.name
    markdown_path = args.markdown_path if args.markdown_path is not None else output_dir / DEFAULT_MARKDOWN_REPORT.name
    if not json_path.is_absolute():
        json_path = ROOT / json_path
    if not markdown_path.is_absolute():
        markdown_path = ROOT / markdown_path

    try:
        protocol = load_json(protocol_path)
        report = build_report(protocol, evidence_paths, protocol_path=protocol_path)
    except ValueError as exc:
        print(f"ERROR: {exc}")
        return 1

    write_json_report(report, json_path)
    write_markdown_report(report, markdown_path)
    print(
        "real-LLM benchmark readiness report written: "
        f"{repo_rel(json_path)} and {repo_rel(markdown_path)}; "
        f"current_state={report['current_state']}; "
        f"current_evidence_state={report['current_evidence_state']}; "
        f"benchmark_ready={str(report['benchmark_ready']).lower()}"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
