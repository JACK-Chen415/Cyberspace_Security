#!/usr/bin/env python3
"""Local/offline external baseline CLI probe for GuardFlow.

The probe checks supported local tools and, when present, runs only against a
generated synthetic fixture. It never scans the project repository.
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
BACKEND = ROOT / "backend"
DEFAULT_CONFIG = ROOT / "configs" / "evaluation" / "external_baseline_probe.json"
DEFAULT_ARTIFACT_ROOT = ROOT / "reports" / "external_baselines" / "detect_secrets_probe"
DEFAULT_MARKDOWN_REPORT = ROOT / "reports" / "external_baseline_probe_report.md"
if str(BACKEND) not in sys.path:
    sys.path.insert(0, str(BACKEND))

from app.evaluation.external_baselines import (  # noqa: E402
    render_external_tool_probe_markdown,
    run_external_tool_probe,
)


def load_config(path: Path | None) -> dict[str, object]:
    if path is None:
        return {
            "schema": "guardflow.external_baseline_probe.config.v1",
            "runtime": {
                "offline_only": True,
                "no_network": True,
                "scan_scope": "synthetic_fixture_only",
                "install_dependencies": False,
            },
            "outputs": {
                "artifact_root": str(DEFAULT_ARTIFACT_ROOT),
                "markdown_report": str(DEFAULT_MARKDOWN_REPORT.relative_to(ROOT)),
            },
        }
    return json.loads(path.read_text(encoding="utf-8"))


def config_artifact_root(config: dict[str, object]) -> Path:
    outputs = config.get("outputs", {})
    if not isinstance(outputs, dict):
        return DEFAULT_ARTIFACT_ROOT
    raw_path = Path(str(outputs.get("artifact_root", DEFAULT_ARTIFACT_ROOT)))
    return raw_path if raw_path.is_absolute() else ROOT / raw_path


def config_markdown_report_path(config: dict[str, object]) -> Path:
    outputs = config.get("outputs", {})
    if not isinstance(outputs, dict):
        return DEFAULT_MARKDOWN_REPORT
    raw_path = outputs.get("markdown_report", str(DEFAULT_MARKDOWN_REPORT.relative_to(ROOT)))
    path = Path(str(raw_path))
    return path if path.is_absolute() else ROOT / path


def write_markdown_report(payload: dict[str, object], path: Path) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(render_external_tool_probe_markdown(payload), encoding="utf-8")
    return path


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--config",
        type=Path,
        default=DEFAULT_CONFIG,
        help="path to the external baseline probe config JSON",
    )
    parser.add_argument(
        "--artifact-root",
        type=Path,
        default=None,
        help="directory for synthetic fixture and raw probe output; defaults to config or /tmp",
    )
    parser.add_argument(
        "--write-report",
        action="store_true",
        help="write a Markdown probe report",
    )
    parser.add_argument(
        "--report-md",
        type=Path,
        default=None,
        help="override Markdown report path when --write-report is set",
    )
    parser.add_argument(
        "--pretty",
        action="store_true",
        help="pretty-print the JSON probe payload",
    )
    parser.add_argument(
        "--no-execute",
        action="store_true",
        help="detect installed tools and collect versions, but skip offline synthetic fixture execution",
    )
    parser.add_argument(
        "--timeout-seconds",
        type=int,
        default=30,
        help="timeout for each local command",
    )
    return parser.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    args = parse_args(argv)
    config = load_config(args.config)
    artifact_root = args.artifact_root or config_artifact_root(config)
    payload = run_external_tool_probe(
        artifact_root=artifact_root,
        execute_installed=not args.no_execute,
        timeout_seconds=args.timeout_seconds,
    )
    payload["config"] = config

    if args.write_report:
        report_path = args.report_md or config_markdown_report_path(config)
        write_markdown_report(payload, report_path)
        payload["markdown_report"] = str(report_path.relative_to(ROOT) if report_path.is_relative_to(ROOT) else report_path.name)

    json.dump(payload, sys.stdout, indent=2 if args.pretty else None, sort_keys=bool(args.pretty))
    sys.stdout.write("\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
