#!/usr/bin/env python3
"""Check paper-facing metric and evidence-boundary consistency."""

from __future__ import annotations

import json
import re
import sys
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
SUMMARY = ROOT / "reports" / "evaluation_summary.json"
REPORT = ROOT / "reports" / "evaluation_report.md"
AUDIT = ROOT / "docs" / "MANUSCRIPT_METRIC_CONSISTENCY_AUDIT.md"
EVIDENCE_MATRIX = ROOT / "docs" / "PAPER_EVIDENCE_MATRIX.md"

REQUIRED_EVIDENCE_TYPES = (
    "synthetic internal",
    "local mock",
    "recorded replay",
    "external real cli smoke",
    "external baseline plan-only",
    "held-out seed not human annotated",
    "real llm skipped",
    "real llm smoke non-benchmark",
    "real llm smoke/minieval non-benchmark",
)

OVERCLAIM_MARKERS = (
    "production-ready",
    "production grade",
    "production-grade",
    "journal ready",
    "journal-ready",
    "publication-ready",
    "paper-ready held-out evidence",
    "paper-ready external metrics",
    "real llm benchmark",
    "real external baseline evidence",
    "human-annotated held-out result",
)


def markdown_cells(line: str) -> list[str]:
    if not line.startswith("|"):
        return []
    return [cell.strip() for cell in line.strip().strip("|").split("|")]


def table_rows(path: Path) -> list[list[str]]:
    return [cells for line in path.read_text(encoding="utf-8").splitlines() if (cells := markdown_cells(line))]


def first_number(cell: str) -> float:
    match = re.search(r"\d+(?:\.\d+)?", cell)
    if not match:
        raise ValueError(f"missing numeric value in cell: {cell!r}")
    return float(match.group(0))


def all_numbers(cell: str) -> list[float]:
    return [float(value) for value in re.findall(r"\d+(?:\.\d+)?", cell)]


def load_full_guardflow(summary_path: Path = SUMMARY) -> dict:
    summary = json.loads(summary_path.read_text(encoding="utf-8"))
    for result in summary["results"]:
        if result["mode"] == "full_guardflow":
            return result
    raise ValueError("missing full_guardflow result in evaluation summary")


def rounded_latency_triplet(result: dict) -> list[float]:
    return [
        round(float(result["avg_latency_ms"]), 2),
        round(float(result["p50_latency_ms"]), 2),
        round(float(result["p95_latency_ms"]), 2),
    ]


def check_report_latency(result: dict, report_path: Path = REPORT) -> list[str]:
    errors: list[str] = []
    expected = rounded_latency_triplet(result)
    full_rows = [cells for cells in table_rows(report_path) if cells and cells[0] == "full_guardflow"]
    internal_rows = [cells for cells in full_rows if len(cells) >= 9 and cells[-1] == "in-process"]
    if not internal_rows:
        return ["missing full_guardflow internal-ablation row in evaluation report"]

    row = internal_rows[0]
    actual = [first_number(row[5]), first_number(row[6]), first_number(row[7])]
    if actual != expected:
        errors.append(f"evaluation report latency row {actual} != JSON rounded values {expected}")

    ci_rows = [cells for cells in full_rows if len(cells) == 4 and "[" in cells[1] and "[" in cells[2]]
    if not ci_rows:
        errors.append("missing full_guardflow latency CI row in evaluation report")
    else:
        ci_actual = [first_number(ci_rows[0][1]), first_number(ci_rows[0][2])]
        ci_expected = [expected[1], expected[2]]
        if ci_actual != ci_expected:
            errors.append(f"evaluation report latency CI row {ci_actual} != JSON rounded p50/p95 {ci_expected}")

    return errors


def check_audit_latency(result: dict, audit_path: Path = AUDIT) -> list[str]:
    expected = rounded_latency_triplet(result)
    for cells in table_rows(audit_path):
        if cells and cells[0] == "Gateway-local latency avg / p50 / p95":
            actual = all_numbers(cells[1])
            if actual != expected:
                return [f"metric audit latency row {actual} != JSON rounded values {expected}"]
            return []
    return ["missing gateway-local latency row in metric consistency audit"]


def check_evidence_matrix(path: Path = EVIDENCE_MATRIX) -> list[str]:
    text = path.read_text(encoding="utf-8").lower()
    errors = [f"missing evidence type: {evidence_type}" for evidence_type in REQUIRED_EVIDENCE_TYPES if evidence_type not in text]
    errors.extend(f"overclaim marker present: {marker}" for marker in OVERCLAIM_MARKERS if marker in text)
    return errors


def check_summary_flags(summary_path: Path = SUMMARY) -> list[str]:
    summary = json.loads(summary_path.read_text(encoding="utf-8"))
    errors: list[str] = []
    if summary.get("prototype_only") is not True:
        errors.append("evaluation summary must keep prototype_only=true")
    if summary.get("not_production_generalizable") is not True:
        errors.append("evaluation summary must keep not_production_generalizable=true")
    full = load_full_guardflow(summary_path)
    if full.get("real_llm_calls") is not False:
        errors.append("full_guardflow must not claim real LLM calls")
    if full.get("real_network_calls") is not False:
        errors.append("full_guardflow must not claim real network calls")
    return errors


def check_all(root: Path = ROOT) -> list[str]:
    result = load_full_guardflow(root / "reports" / "evaluation_summary.json")
    return [
        *check_summary_flags(root / "reports" / "evaluation_summary.json"),
        *check_report_latency(result, root / "reports" / "evaluation_report.md"),
        *check_audit_latency(result, root / "docs" / "MANUSCRIPT_METRIC_CONSISTENCY_AUDIT.md"),
        *check_evidence_matrix(root / "docs" / "PAPER_EVIDENCE_MATRIX.md"),
    ]


def main() -> int:
    errors = check_all(ROOT)
    if errors:
        for error in errors:
            print(f"ERROR: {error}", file=sys.stderr)
        return 1
    print("paper metric/evidence consistency checks passed")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
