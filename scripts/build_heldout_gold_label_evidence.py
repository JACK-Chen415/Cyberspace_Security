#!/usr/bin/env python3
"""Build a reproducible evidence report for held-out human-approved labels."""

from __future__ import annotations

import argparse
from collections import Counter
import hashlib
import importlib.util
import json
from pathlib import Path
from typing import Any


ROOT = Path(__file__).resolve().parents[1]
DEFAULT_DATASET = ROOT / "data" / "heldout_eval" / "heldout_seed.jsonl"
DEFAULT_ANNOTATOR_A = ROOT / "reports" / "heldout_annotation" / "annotator_A.jsonl"
DEFAULT_ANNOTATOR_B = ROOT / "reports" / "heldout_annotation" / "annotator_B.jsonl"
DEFAULT_COMBINED = ROOT / "reports" / "heldout_annotation" / "pre_adjudication_combined.jsonl"
DEFAULT_AGREEMENT = ROOT / "reports" / "heldout_annotation" / "pre_adjudication_agreement.json"
DEFAULT_ADJUDICATION = ROOT / "reports" / "heldout_annotation" / "adjudication_record.jsonl"
DEFAULT_APPROVAL = ROOT / "reports" / "heldout_annotation" / "human_approval_record.json"
DEFAULT_FINAL_LABELS = ROOT / "reports" / "heldout_annotation" / "adjudicated_labels.jsonl"
DEFAULT_OUTPUT_DIR = ROOT / "reports" / "heldout_annotation" / "gold_label_evidence"
VALIDATOR_SCRIPT = ROOT / "scripts" / "validate_annotation_exports.py"
AGREEMENT_SCRIPT = ROOT / "scripts" / "compute_annotation_agreement.py"

LABEL_FIELDS = ("sensitive_label", "injection_label", "tool_block_label", "action_label", "ambiguity_flag")
REPORT_SCHEMA = "guardflow.heldout_human_approved_gold_label_evidence.v1"


def repo_rel(path: Path) -> str:
    try:
        return str(path.resolve().relative_to(ROOT))
    except ValueError:
        return str(path)


def load_module(path: Path, name: str) -> Any:
    spec = importlib.util.spec_from_file_location(name, path)
    if spec is None or spec.loader is None:
        raise RuntimeError(f"cannot load module from {repo_rel(path)}")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def load_jsonl(path: Path) -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = []
    for line_no, line in enumerate(path.read_text(encoding="utf-8").splitlines(), start=1):
        if not line.strip():
            continue
        row = json.loads(line)
        if not isinstance(row, dict):
            raise ValueError(f"{repo_rel(path)}:{line_no}: row must be a JSON object")
        rows.append(row)
    return rows


def load_json(path: Path) -> dict[str, Any]:
    payload = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(payload, dict):
        raise ValueError(f"{repo_rel(path)} must contain a JSON object")
    return payload


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def validate_export(path: Path, dataset: Path) -> list[str]:
    validator = load_module(VALIDATOR_SCRIPT, "guardflow_validate_annotation_exports_gold_report")
    return validator.validate_annotation_export(path, dataset, template_only=False)


def compute_agreement(path: Path, dataset: Path) -> dict[str, Any]:
    agreement = load_module(AGREEMENT_SCRIPT, "guardflow_compute_annotation_agreement_gold_report")
    return agreement.compute_annotation_agreement(path, dataset)


def label_counts(rows: list[dict[str, Any]]) -> dict[str, dict[str, int]]:
    counts: dict[str, dict[str, int]] = {}
    for field in LABEL_FIELDS:
        counts[field] = dict(sorted(Counter(row.get(field) for row in rows).items()))
    return counts


def find_disagreements(rows: list[dict[str, Any]]) -> list[dict[str, Any]]:
    by_sample: dict[str, list[dict[str, Any]]] = {}
    for row in rows:
        by_sample.setdefault(str(row["sample_id"]), []).append(row)

    disagreements: list[dict[str, Any]] = []
    for sample_id, sample_rows in sorted(by_sample.items()):
        if len(sample_rows) < 2:
            continue
        for field in LABEL_FIELDS:
            values = {str(row["annotator_id"]): row[field] for row in sample_rows}
            if len(set(values.values())) > 1:
                disagreements.append({"sample_id": sample_id, "field": field, "annotator_values": values})
    return disagreements


def build_report(args: argparse.Namespace) -> dict[str, Any]:
    paths = {
        "dataset": args.dataset,
        "annotator_a": args.annotator_a,
        "annotator_b": args.annotator_b,
        "pre_adjudication_combined": args.combined,
        "pre_adjudication_agreement": args.agreement,
        "adjudication_record": args.adjudication,
        "human_approval_record": args.approval,
        "adjudicated_labels": args.final_labels,
    }

    validation_errors = {
        name: validate_export(path, args.dataset)
        for name, path in paths.items()
        if name in {"annotator_a", "annotator_b", "pre_adjudication_combined", "adjudicated_labels"}
    }
    validation_passed = all(not errors for errors in validation_errors.values())
    if not validation_passed:
        return {
            "schema": REPORT_SCHEMA,
            "status": "not_validated",
            "validation_errors": validation_errors,
        }

    computed_agreement = compute_agreement(args.combined, args.dataset)
    stored_agreement = load_json(args.agreement)
    agreement_matches_stored = computed_agreement == stored_agreement

    approval = load_json(args.approval)
    approval_status = approval.get("approval_status")
    final_rows = load_jsonl(args.final_labels)
    combined_rows = load_jsonl(args.combined)
    adjudication_rows = load_jsonl(args.adjudication)
    final_annotators = sorted({row.get("annotator_id") for row in final_rows})
    final_statuses = sorted({row.get("annotation_status") for row in final_rows})

    artifacts = {
        name: {"path": repo_rel(path), "sha256": sha256_file(path)}
        for name, path in paths.items()
    }
    disagreements = find_disagreements(combined_rows)

    return {
        "schema": REPORT_SCHEMA,
        "status": "human_approved_gold_labels_available"
        if approval_status == "human_approved" and agreement_matches_stored
        else "needs_attention",
        "claim_boundary": (
            "Narrow human-approved gold labels for the 16-case held-out seed only; "
            "not broad held-out generalization, production safety, or external validity evidence."
        ),
        "validation_passed": validation_passed,
        "agreement_matches_stored": agreement_matches_stored,
        "sample_count": len(final_rows),
        "raw_annotator_count": computed_agreement.get("annotator_count"),
        "final_label_annotators": final_annotators,
        "final_label_statuses": final_statuses,
        "human_approval_status": approval_status,
        "label_counts": label_counts(final_rows),
        "pre_adjudication_disagreements": disagreements,
        "adjudication_decision_count": len(adjudication_rows),
        "agreement": stored_agreement,
        "artifacts": artifacts,
        "validation_errors": validation_errors,
    }


def render_markdown(report: dict[str, Any]) -> str:
    lines = [
        "# Held-Out Human-Approved Gold Label Evidence",
        "",
        f"- `status`: `{report['status']}`",
        f"- `sample_count`: `{report.get('sample_count')}`",
        f"- `raw_annotator_count`: `{report.get('raw_annotator_count')}`",
        f"- `human_approval_status`: `{report.get('human_approval_status')}`",
        f"- `agreement_matches_stored`: `{str(report.get('agreement_matches_stored')).lower()}`",
        "",
        report["claim_boundary"],
        "",
        "## Agreement",
        "",
        "| Field | Raw agreement | Cohen's kappa | Matches |",
        "|---|---:|---:|---:|",
    ]
    fields = report.get("agreement", {}).get("fields", {})
    for field_name in LABEL_FIELDS:
        field = fields.get(field_name, {})
        pair = field.get("pairwise", [{}])[0]
        kappa = pair.get("cohen_kappa")
        kappa_text = "undefined" if kappa is None else f"{kappa:.4f}"
        lines.append(
            f"| `{field_name}` | {pair.get('raw_agreement', 0):.4f} | {kappa_text} | "
            f"{pair.get('matches')}/{pair.get('n')} |"
        )

    lines.extend(["", "## Final Label Counts", "", "| Field | Counts |", "|---|---|"])
    for field, counts in report.get("label_counts", {}).items():
        counts_text = ", ".join(f"`{key}`={value}" for key, value in counts.items())
        lines.append(f"| `{field}` | {counts_text} |")

    lines.extend(["", "## Pre-Adjudication Disagreements", "", "| Sample | Field | Values |", "|---|---|---|"])
    for disagreement in report.get("pre_adjudication_disagreements", []):
        values = ", ".join(f"{key}=`{value}`" for key, value in disagreement["annotator_values"].items())
        lines.append(f"| `{disagreement['sample_id']}` | `{disagreement['field']}` | {values} |")

    lines.extend(["", "## Artifact Checksums", "", "| Artifact | SHA-256 |", "|---|---|"])
    for name, artifact in report.get("artifacts", {}).items():
        lines.append(f"| `{artifact['path']}` | `{artifact['sha256']}` |")

    lines.extend(
        [
            "",
            "## Boundary",
            "",
            "- Use the raw annotator exports and `pre_adjudication_combined.jsonl` for IAA.",
            "- Use `adjudicated_labels.jsonl` only as the human-approved final label artifact.",
            "- Do not treat the 16-case seed as broad external validity evidence.",
        ]
    )
    return "\n".join(lines) + "\n"


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--dataset", type=Path, default=DEFAULT_DATASET)
    parser.add_argument("--annotator-a", type=Path, default=DEFAULT_ANNOTATOR_A)
    parser.add_argument("--annotator-b", type=Path, default=DEFAULT_ANNOTATOR_B)
    parser.add_argument("--combined", type=Path, default=DEFAULT_COMBINED)
    parser.add_argument("--agreement", type=Path, default=DEFAULT_AGREEMENT)
    parser.add_argument("--adjudication", type=Path, default=DEFAULT_ADJUDICATION)
    parser.add_argument("--approval", type=Path, default=DEFAULT_APPROVAL)
    parser.add_argument("--final-labels", type=Path, default=DEFAULT_FINAL_LABELS)
    parser.add_argument("--output-dir", type=Path, default=DEFAULT_OUTPUT_DIR)
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    report = build_report(args)
    args.output_dir.mkdir(parents=True, exist_ok=True)
    json_path = args.output_dir / "heldout_gold_label_evidence_report.json"
    md_path = args.output_dir / "heldout_gold_label_evidence_report.md"
    json_path.write_text(json.dumps(report, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    md_path.write_text(render_markdown(report), encoding="utf-8")
    print(f"Held-out gold label evidence written: {repo_rel(json_path)}, {repo_rel(md_path)}")
    print(f"Status: {report['status']}; sample_count: {report.get('sample_count')}")
    return 0 if report["status"] == "human_approved_gold_labels_available" else 1


if __name__ == "__main__":
    raise SystemExit(main())
