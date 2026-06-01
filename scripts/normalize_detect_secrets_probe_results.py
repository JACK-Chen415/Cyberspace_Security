#!/usr/bin/env python3
"""Normalize the detect-secrets synthetic probe output into GuardFlow JSONL.

This runner does not execute detect-secrets. It only transforms the existing
local synthetic probe raw JSON into the external-baseline result contract.
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
BACKEND = ROOT / "backend"
DEFAULT_RAW_OUTPUT = ROOT / "reports" / "external_baselines" / "detect_secrets_probe" / "raw" / "detect_secrets.json"
DEFAULT_OUTPUT = (
    ROOT
    / "reports"
    / "external_baselines"
    / "detect_secrets_probe"
    / "normalized"
    / "detect_secrets_results.jsonl"
)
if str(BACKEND) not in sys.path:
    sys.path.insert(0, str(BACKEND))

from app.evaluation.external_baselines import (  # noqa: E402
    reviewer_path,
    write_normalized_detect_secrets_probe_result,
)


def resolve_repo_path(path: Path) -> Path:
    return path if path.is_absolute() else ROOT / path


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--raw-output",
        type=Path,
        default=DEFAULT_RAW_OUTPUT,
        help="detect-secrets raw JSON from the synthetic probe",
    )
    parser.add_argument(
        "--output",
        type=Path,
        default=DEFAULT_OUTPUT,
        help="normalized JSONL output path",
    )
    parser.add_argument(
        "--generated-at",
        default=None,
        help="optional UTC timestamp override; defaults to raw JSON generated_at when present",
    )
    parser.add_argument("--pretty", action="store_true", help="print a pretty JSON summary to stdout")
    return parser.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    args = parse_args(argv)
    raw_output = resolve_repo_path(args.raw_output)
    output = resolve_repo_path(args.output)
    record = write_normalized_detect_secrets_probe_result(
        raw_output_path=raw_output,
        output_path=output,
        generated_at=args.generated_at,
    )
    summary = {
        "normalized_output": reviewer_path(output),
        "raw_output": reviewer_path(raw_output),
        "record_count": 1,
        "baseline_id": record["baseline_id"],
        "dataset_id": record["dataset_id"],
        "case_id": record["case_id"],
        "synthetic_fixture_only": True,
        "no_network_access": True,
        "no_real_llm_calls": True,
        "paper_ready_external_metrics": False,
        "result_claim": "synthetic_smoke_only",
    }
    json.dump(summary if args.pretty else {"normalized_output": summary["normalized_output"]}, sys.stdout, indent=2 if args.pretty else None)
    sys.stdout.write("\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
