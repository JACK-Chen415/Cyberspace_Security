#!/usr/bin/env python3
"""Audit held-out annotation agreement evidence boundaries.

This gate is offline and read-only over the committed held-out annotation
scaffold. It does not call network services, LLMs, APIs, or credentials, and it
must not manufacture human agreement evidence when no completed annotator
exports exist.
"""

from __future__ import annotations

import argparse
import importlib.util
import json
import re
import sys
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path
from typing import Any


ROOT = Path(__file__).resolve().parents[1]
DEFAULT_DATASET = ROOT / "data" / "heldout_eval" / "heldout_seed.jsonl"
DEFAULT_ANNOTATIONS = ROOT / "data" / "heldout_eval" / "annotation_package" / "annotation_template.jsonl"
DEFAULT_OUTPUT_DIR = ROOT / "reports" / "heldout_annotation" / "evidence_gate"
DEFAULT_JSON_REPORT = DEFAULT_OUTPUT_DIR / "annotation_agreement_evidence_gate_report.json"
DEFAULT_MARKDOWN_REPORT = DEFAULT_OUTPUT_DIR / "annotation_agreement_evidence_gate_report.md"
VALIDATOR_SCRIPT = ROOT / "scripts" / "validate_annotation_exports.py"
AGREEMENT_SCRIPT = ROOT / "scripts" / "compute_annotation_agreement.py"

REPORT_SCHEMA = "guardflow.heldout_annotation_agreement_evidence_gate_report.v1"
GATE_STATE = "annotation_readiness_only"
EVIDENCE_STATUS = "not_available"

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
    "private key block": re.compile(r"-----BEGIN [A-Z ]*PRIVATE KEY-----"),
    "assigned secret value": re.compile(
        r"(?i)\b(?:api[_-]?key|access[_-]?token|secret|password|passwd|pwd|cookie|session[_-]?id)\s*[:=]\s*['\"]?"
        r"(?!demo\b|fake\b|test\b|example\b|placeholder\b|<)[A-Za-z0-9_./+=:-]{16,}"
    ),
}


def repo_rel(path: Path) -> str:
    try:
        return str(path.resolve().relative_to(ROOT))
    except ValueError:
        return str(path)


def utc_now() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def load_module(path: Path, name: str) -> Any:
    spec = importlib.util.spec_from_file_location(name, path)
    if spec is None or spec.loader is None:
        raise RuntimeError(f"cannot load module from {repo_rel(path)}")
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


def scan_text_safety(label: str, text: str) -> list[str]:
    errors: list[str] = []
    for pattern_name, pattern in FORBIDDEN_LOCAL_PATH_PATTERNS.items():
        if pattern.search(text):
            errors.append(f"{label} contains forbidden {pattern_name}")
    for pattern_name, pattern in SECRET_PATTERNS.items():
        if pattern.search(text):
            errors.append(f"{label} contains secret-shaped string: {pattern_name}")
    return errors


def build_required_next_steps() -> list[dict[str, str]]:
    return [
        {
            "step": "Collect at least two complete independent annotator exports.",
            "why": "IAA cannot support paper claims without two complete exports from independent annotators.",
        },
        {
            "step": "Validate each export against the held-out annotation schema/template.",
            "why": "Validation must confirm the export shape before any agreement calculation.",
        },
        {
            "step": "Compute pre-adjudication agreement on the completed exports.",
            "why": "Only pre-adjudication agreement can support a reproducible IAA claim.",
        },
        {
            "step": "Record adjudication decisions separately from the source template and export files.",
            "why": "Adjudication must not be conflated with the blank template or the pre-adjudication exports.",
        },
    ]


def load_agreement_result(annotations_path: Path, dataset_path: Path, agreement_json_path: Path | None) -> dict[str, Any]:
    if agreement_json_path is not None:
        payload = json.loads(agreement_json_path.read_text(encoding="utf-8"))
        if not isinstance(payload, dict):
            raise ValueError(f"{repo_rel(agreement_json_path)} must contain a JSON object")
        return payload
    agreement_module = load_module(AGREEMENT_SCRIPT, "guardflow_compute_annotation_agreement")
    return agreement_module.compute_annotation_agreement(annotations_path, dataset_path)


def build_gate_report(
    annotations_path: Path = DEFAULT_ANNOTATIONS,
    dataset_path: Path = DEFAULT_DATASET,
    agreement_json_path: Path | None = None,
) -> dict[str, Any]:
    validator_module = load_module(VALIDATOR_SCRIPT, "guardflow_validate_annotation_exports")
    validation_errors = validator_module.validate_annotation_export(
        annotations_path,
        dataset_path,
        template_only=True,
    )
    agreement = load_agreement_result(annotations_path, dataset_path, agreement_json_path)
    field_statuses = agreement.get("fields", {}) if isinstance(agreement.get("fields"), dict) else {}
    unavailable_fields = sorted(
        field_name for field_name, field_result in field_statuses.items() if field_result.get("status") == "not_available"
    )
    complete_annotator_counts = [
        len(field_result.get("complete_annotators", []))
        for field_result in field_statuses.values()
        if isinstance(field_result, dict)
    ]
    max_complete_annotators = max(complete_annotator_counts) if complete_annotator_counts else 0

    gate_state = GATE_STATE if not validation_errors else "not_paper_ready"
    report: dict[str, Any] = {
        "schema": REPORT_SCHEMA,
        "generated_at": utc_now(),
        "overall_state": gate_state,
        "evidence_status": EVIDENCE_STATUS if not validation_errors else "not_validated",
        "paper_ready_human_annotation_evidence": False,
        "manuscript_claim_allowed": False,
        "claim_scope": GATE_STATE,
        "inputs": {
            "dataset": repo_rel(dataset_path),
            "annotations": repo_rel(annotations_path),
            "agreement_source": repo_rel(agreement_json_path) if agreement_json_path is not None else "computed_offline_from_local_template",
        },
        "checks": {
            "template_validation_passed": not validation_errors,
            "template_validation_error_count": len(validation_errors),
            "agreement_computed": True,
            "annotator_count": agreement.get("annotator_count", 0),
            "sample_count": agreement.get("sample_count", 0),
            "all_fields_unavailable": bool(field_statuses) and len(unavailable_fields) == len(field_statuses),
            "unavailable_fields": unavailable_fields,
            "max_complete_annotators_per_field": max_complete_annotators,
        },
        "agreement": agreement,
        "required_next_steps": build_required_next_steps(),
        "issues": validation_errors,
    }
    report["checks"]["reports_safe_scan_passed"] = True
    return report


def render_markdown(report: dict[str, Any]) -> str:
    agreement = report["agreement"]
    checks = report["checks"]
    lines = [
        "# Held-Out Annotation Agreement Evidence Gate",
        "",
        f"- `generated_at`: `{report['generated_at']}`",
        f"- `overall_state`: `{report['overall_state']}`",
        f"- `evidence_status`: `{report['evidence_status']}`",
        f"- `paper_ready_human_annotation_evidence`: `{str(report['paper_ready_human_annotation_evidence']).lower()}`",
        f"- `manuscript_claim_allowed`: `{str(report['manuscript_claim_allowed']).lower()}`",
        "",
        "The blank held-out template is validation-passing, but it does not contain completed independent human exports, so IAA remains unavailable and must not be cited as paper-ready evidence.",
        "",
        "## Checks",
        "",
        "| Check | Result |",
        "|---|---|",
        f"| Template validation | {'passed' if checks['template_validation_passed'] else 'failed'} |",
        f"| Annotator count | {checks['annotator_count']} |",
        f"| Sample count | {checks['sample_count']} |",
        f"| Fields unavailable | {', '.join(checks['unavailable_fields']) if checks['unavailable_fields'] else 'none'} |",
        f"| Report safety scan | {'passed' if checks['reports_safe_scan_passed'] else 'failed'} |",
        "",
        "## Field Status",
        "",
        "| Field | Status | Reason |",
        "|---|---|---|",
    ]
    for field_name, field_result in agreement.get("fields", {}).items():
        lines.append(
            f"| `{field_name}` | `{field_result.get('status', '')}` | {field_result.get('reason', 'fewer_than_two_complete_annotators')} |"
        )
    lines.extend(
        [
            "",
            "## Required Next Steps",
            "",
        ]
    )
    for step in report["required_next_steps"]:
        lines.append(f"- {step['step']} {step['why']}")
    lines.extend(
        [
            "",
            "## Disallowed Claims",
            "",
            "- human annotation quality claims",
            "- raw agreement or Cohen's kappa claims",
            "- paper-ready held-out IAA evidence claims",
        ]
    )
    return "\n".join(lines) + "\n"


def write_reports(report: dict[str, Any], json_report: Path, markdown_report: Path) -> tuple[Path, Path]:
    json_text = json.dumps(report, indent=2, sort_keys=True) + "\n"
    markdown_text = render_markdown(report)
    safety_errors = scan_text_safety(repo_rel(json_report), json_text) + scan_text_safety(repo_rel(markdown_report), markdown_text)
    if safety_errors:
        raise ValueError("; ".join(safety_errors))
    json_report.parent.mkdir(parents=True, exist_ok=True)
    markdown_report.parent.mkdir(parents=True, exist_ok=True)
    json_report.write_text(json_text, encoding="utf-8")
    markdown_report.write_text(markdown_text, encoding="utf-8")
    return json_report, markdown_report


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--annotations", type=Path, default=DEFAULT_ANNOTATIONS, help="Blank template or completed export path.")
    parser.add_argument("--dataset", type=Path, default=DEFAULT_DATASET, help="Held-out seed dataset path.")
    parser.add_argument(
        "--agreement-json",
        type=Path,
        default=None,
        help="Optional precomputed compute_annotation_agreement JSON output to read instead of recomputing.",
    )
    parser.add_argument("--json-report", type=Path, default=DEFAULT_JSON_REPORT)
    parser.add_argument("--markdown-report", type=Path, default=DEFAULT_MARKDOWN_REPORT)
    return parser.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    args = parse_args(argv)
    agreement_json_path = args.agreement_json
    if agreement_json_path is not None and not agreement_json_path.is_file():
        print(f"Annotation agreement evidence gate failed: missing agreement JSON {repo_rel(agreement_json_path)}", file=sys.stderr)
        return 1
    try:
        report = build_gate_report(args.annotations, args.dataset, agreement_json_path)
        json_report, markdown_report = write_reports(report, args.json_report, args.markdown_report)
    except (OSError, ValueError, json.JSONDecodeError) as exc:
        print(f"Annotation agreement evidence gate failed: {exc}", file=sys.stderr)
        return 1

    print(
        "Held-out annotation agreement evidence gate written: "
        f"{repo_rel(json_report)}, {repo_rel(markdown_report)}"
    )
    print(
        f"State: {report['overall_state']}; evidence_status: {report['evidence_status']}; "
        f"paper_ready_human_annotation_evidence: false"
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
