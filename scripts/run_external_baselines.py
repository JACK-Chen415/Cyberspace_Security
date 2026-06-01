#!/usr/bin/env python3
"""Offline registry/listing entrypoint for GuardFlow external baseline scaffolds."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
BACKEND = ROOT / "backend"
DEFAULT_CONFIG = ROOT / "configs" / "evaluation" / "external_baselines_dry_run.json"
DEFAULT_MARKDOWN_REPORT = ROOT / "reports" / "external_baseline_registry_report.md"
if str(BACKEND) not in sys.path:
    sys.path.insert(0, str(BACKEND))

from app.evaluation.external_baselines import dry_run_execution_plan, registry_document, validate_registry  # noqa: E402


def load_config(path: Path | None) -> dict[str, object]:
    if path is None:
        return {
            "schema": "guardflow.external_baselines.dry_run.v1",
            "runtime": {
                "offline_only": True,
                "no_network": True,
                "no_external_tool_execution": True,
                "plan_only": True,
                "real_results": False,
            },
            "outputs": {
                "markdown_report": str(DEFAULT_MARKDOWN_REPORT.relative_to(ROOT)),
            },
        }
    return json.loads(path.read_text(encoding="utf-8"))


def config_markdown_report_path(config: dict[str, object]) -> Path:
    outputs = config.get("outputs", {})
    if not isinstance(outputs, dict):
        return DEFAULT_MARKDOWN_REPORT
    raw_path = outputs.get("markdown_report", str(DEFAULT_MARKDOWN_REPORT.relative_to(ROOT)))
    path = Path(str(raw_path))
    return path if path.is_absolute() else ROOT / path


def build_payload(validate: bool, plan_runs: bool, config: dict[str, object] | None = None) -> dict[str, object]:
    payload = registry_document()
    payload["validated"] = validate
    payload["config"] = config or load_config(None)
    payload["plan_only"] = True
    payload["real_results"] = False
    if validate:
        errors = validate_registry()
        payload["validation"] = {
            "ok": not errors,
            "error_count": len(errors),
            "errors": errors,
        }
    if plan_runs:
        payload["run_plan"] = dry_run_execution_plan()
    return payload


def render_markdown_report(payload: dict[str, object]) -> str:
    run_plan = payload.get("run_plan")
    planned_runs = []
    if isinstance(run_plan, dict):
        raw_runs = run_plan.get("planned_runs", [])
        if isinstance(raw_runs, list):
            planned_runs = raw_runs

    lines = [
        "# GuardFlow External Baseline Registry Dry-Run Plan",
        "",
        "Plan-only/no external tool executed/no real results.",
        "",
        "This artifact records pinned-command templates for future external baseline adapters. "
        "It did not call external CLIs, APIs, LLMs, network services, or execute tools.",
        "",
        "## Safety Flags",
        "",
        f"- `external_tools_executed`: `{str(payload.get('external_tools_executed')).lower()}`",
        f"- `network_access`: `{str(payload.get('network_access')).lower()}`",
        f"- `plan_only`: `{str(payload.get('plan_only')).lower()}`",
        f"- `real_results`: `{str(payload.get('real_results')).lower()}`",
        "",
        "## Planned External Runs",
        "",
        "| Baseline | Status | Input Mode | Output Path | Version Pin | Network | Real Execution |",
        "|---|---|---|---|---|---|---|",
    ]

    for item in planned_runs:
        if not isinstance(item, dict):
            continue
        lines.append(
            "| {baseline_id} | {execution_status} | {expected_input_mode} | {expected_output_path} | "
            "{version_pin_required} | {network_allowed} | {real_execution} |".format(
                baseline_id=item.get("baseline_id", ""),
                execution_status=item.get("execution_status", ""),
                expected_input_mode=item.get("expected_input_mode", ""),
                expected_output_path=item.get("expected_output_path", ""),
                version_pin_required=str(item.get("version_pin_required")).lower(),
                network_allowed=str(item.get("network_allowed")).lower(),
                real_execution=str(item.get("real_execution")).lower(),
            )
        )

    lines += [
        "",
        "## Command Templates",
        "",
    ]
    for item in planned_runs:
        if not isinstance(item, dict):
            continue
        lines += [
            f"### `{item.get('baseline_id', '')}`",
            "",
            "```text",
            str(item.get("command_template", "")),
            "```",
            "",
            f"Skip reason: {item.get('skip_reason', '')}",
            "",
        ]

    lines += [
        "## Limits",
        "",
        "- This is a dry-run planning skeleton, not empirical evidence.",
        "- No external baseline result, score, metric, latency, or paper-ready comparison is claimed.",
        "- A future real run must add pinned dependencies, raw outputs, parser validation, and explicit approval.",
    ]
    return "\n".join(lines) + "\n"


def write_markdown_report(payload: dict[str, object], path: Path) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(render_markdown_report(payload), encoding="utf-8")
    return path


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--validate",
        action="store_true",
        help="validate registry metadata before printing JSON",
    )
    parser.add_argument(
        "--pretty",
        action="store_true",
        help="pretty-print the offline JSON document",
    )
    parser.add_argument(
        "--plan-runs",
        action="store_true",
        help="include a dry-run execution plan with pinned command templates; no commands are executed",
    )
    parser.add_argument(
        "--config",
        type=Path,
        default=DEFAULT_CONFIG,
        help="path to the dry-run config JSON",
    )
    parser.add_argument(
        "--write-report",
        action="store_true",
        help="write a Markdown dry-run registry report",
    )
    parser.add_argument(
        "--report-md",
        type=Path,
        default=None,
        help="override the Markdown report path when --write-report is set",
    )
    parser.add_argument(
        "--allow-external-execution",
        action="store_true",
        help="reserved for future real runs; refused in this plan-only slice",
    )
    return parser.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    args = parse_args(argv)
    if args.allow_external_execution:
        sys.stderr.write(
            "External execution is refused in this slice. Use --plan-runs for the dry-run plan-only skeleton.\n"
        )
        return 2

    config = load_config(args.config)
    payload = build_payload(validate=args.validate, plan_runs=args.plan_runs or args.write_report, config=config)
    if args.write_report:
        report_path = args.report_md or config_markdown_report_path(config)
        write_markdown_report(payload, report_path)
        payload["markdown_report"] = str(report_path.relative_to(ROOT) if report_path.is_relative_to(ROOT) else report_path)
    json.dump(payload, sys.stdout, indent=2 if args.pretty else None, sort_keys=bool(args.pretty))
    sys.stdout.write("\n")
    if args.validate:
        return 0 if payload["validation"]["ok"] else 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
