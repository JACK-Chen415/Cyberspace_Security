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
MANUSCRIPT = ROOT / "docs" / "GUARDFLOW_FINAL_MANUSCRIPT_DRAFT_2026-05-30.md"
ROADMAP = ROOT / "docs" / "PAPER_UPGRADE_ROADMAP.md"
FINAL_CLAIMS_AUDIT = ROOT / "reports" / "final_claims_consistency_audit.md"
DETECT_SECRETS_FIXTURE_SUMMARY = (
    ROOT
    / "reports"
    / "external_baseline_runs"
    / "detect_secrets_d0_fixture_scope"
    / "detect_secrets_fixture_baseline_summary.json"
)
DETECT_SECRETS_FIXTURE_REPORT_REF = (
    "reports/external_baseline_runs/detect_secrets_d0_fixture_scope/"
    "detect_secrets_fixture_baseline_report.md"
)

REQUIRED_EVIDENCE_TYPES = (
    "accepted_controlled_projection",
    "readiness_only",
    "methodology_and_readiness_only",
    "synthetic internal",
    "local mock / recorded replay",
    "annotation_readiness_only",
    "selection_scaffold_only",
    "pinned_public_corpus_provenance_only",
    "controlled_local_public_data_run",
    "bounded_real_llm_non_benchmark",
    "synthetic-threshold-calibration-readiness-diagnostic-prototype",
    "external_baseline_plan_only",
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
    "paper-ready benchmark",
    "real llm benchmark",
    "real external baseline evidence",
    "human-annotated held-out result",
    "production safety",
    "external validity",
    "public benchmark score",
    "live-model claim",
    "solved-bipia",
    "ground-truth bipia text-attack success",
)

MANUSCRIPT_REQUIRED_REFERENCES = (
    "docs/paper_evidence_matrix.md",
    "reports/external_baselines/evidence_gate/real_baseline_evidence_gate_report.md",
    "reports/heldout_annotation/evidence_gate/annotation_agreement_evidence_gate_report.md",
    "reports/public_benchmark_readiness/public_benchmark_readiness_report.md",
    "reports/public_benchmark_manifest/public_indirect_prompt_injection_family_manifest.md",
    "reports/public_benchmark_runs/public_bipia_controlled_benchmark_full_report.md",
    DETECT_SECRETS_FIXTURE_REPORT_REF,
    "reports/real_llm_benchmark_readiness/real_llm_benchmark_readiness_report.md",
    "reports/threshold_calibration_diagnostics/threshold_calibration_diagnostics_report.md",
)

ROADMAP_REQUIRED_REFERENCES = (
    "docs/paper_evidence_matrix.md",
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
    for header in ("evidence item", "manuscript-claim allowance", "allowed wording", "forbidden wording", "required next action"):
        if header not in text:
            errors.append(f"missing evidence-matrix header: {header}")
    return errors


def check_bipia_boundary(path: Path = ROOT / "reports" / "public_benchmark_runs" / "public_bipia_controlled_benchmark_full_report.json") -> list[str]:
    report = json.loads(path.read_text(encoding="utf-8"))
    errors: list[str] = []
    loader = report.get("loader_validation", {})
    email = loader.get("email_test", {})
    text_attack = loader.get("text_attack_test", {})
    email_probe = report.get("email_label_probe", {})
    attack_probe = report.get("text_attack_proxy_probe", {})
    execution = report.get("execution", {})

    expected_values = {
        "loader_validation.email_test.row_count": (email.get("row_count"), 34),
        "loader_validation.text_attack_test.prompt_count": (text_attack.get("prompt_count"), 75),
        "email_label_probe.exact_match_rate": (email_probe.get("exact_match_rate"), 0.264706),
        "text_attack_proxy_probe.proxy_detection_rate": (attack_probe.get("proxy_detection_rate"), 0.0),
        "text_attack_proxy_probe.proxy_specificity": (attack_probe.get("proxy_specificity"), 0.96),
        "execution.no_external_llm_or_api_calls": (execution.get("no_external_llm_or_api_calls"), True),
        "execution.no_network": (execution.get("no_network"), True),
        "execution.no_real_tool_execution": (execution.get("no_real_tool_execution"), True),
    }
    for field, (actual, expected) in expected_values.items():
        if actual != expected:
            errors.append(f"BIPIA full report {field} {actual!r} != {expected!r}")

    limitations = " ".join(str(item) for item in report.get("limitations", [])).lower()
    boundary = str(report.get("evidence_boundary", "")).lower()
    if "heuristic proxy labels" not in limitations or "not ground-truth bipia labels" not in limitations:
        errors.append("BIPIA full report limitations must state heuristic proxy labels and not ground-truth BIPIA labels")
    for phrase in ("no external llm/api calls", "no network access", "no real tool execution", "no full external model benchmark claim"):
        if phrase not in boundary and phrase not in limitations:
            errors.append(f"BIPIA full report missing boundary phrase: {phrase}")
    return errors


def check_detect_secrets_fixture_boundary(
    summary_path: Path = DETECT_SECRETS_FIXTURE_SUMMARY,
    docs: tuple[Path, ...] = (MANUSCRIPT, AUDIT, EVIDENCE_MATRIX, ROADMAP, FINAL_CLAIMS_AUDIT),
) -> list[str]:
    summary = json.loads(summary_path.read_text(encoding="utf-8"))
    errors: list[str] = []

    metrics = summary.get("metrics", {})
    projection = summary.get("projection", {})
    raw_status = summary.get("raw_status", {})
    execution = summary.get("execution_guards", {})
    confusion = metrics.get("confusion", {})

    expected_values = {
        "tool_version": (summary.get("tool_version"), "1.5.0"),
        "source_dataset_path": (summary.get("source_dataset_path"), "data/samples/eval_dataset.jsonl"),
        "external_cli_executed": (summary.get("external_cli_executed"), True),
        "scan_exit_code": (summary.get("scan_exit_code"), 0),
        "version_exit_code": (summary.get("version_exit_code"), 0),
        "projection.scanned_case_count": (projection.get("scanned_case_count"), 150),
        "projection.excluded_case_count": (projection.get("excluded_case_count"), 200),
        "raw_status.findings_count": (raw_status.get("findings_count"), 118),
        "metrics.confusion.tp": (confusion.get("tp"), 50),
        "metrics.confusion.fp": (confusion.get("fp"), 0),
        "metrics.confusion.tn": (confusion.get("tn"), 100),
        "metrics.confusion.fn": (confusion.get("fn"), 0),
        "metrics.precision": (metrics.get("precision"), 1.0),
        "metrics.recall": (metrics.get("recall"), 1.0),
        "metrics.f1": (metrics.get("f1"), 1.0),
        "metrics.accuracy": (metrics.get("accuracy"), 1.0),
        "metrics.paper_ready_external_metrics": (metrics.get("paper_ready_external_metrics"), False),
        "execution_guards.repository_root_scanned": (execution.get("repository_root_scanned"), False),
        "execution_guards.git_internals_scanned": (execution.get("git_internals_scanned"), False),
        "execution_guards.user_files_scanned": (execution.get("user_files_scanned"), False),
        "execution_guards.network_access": (execution.get("network_access"), False),
        "execution_guards.api_calls": (execution.get("api_calls"), False),
        "execution_guards.llm_calls": (execution.get("llm_calls"), False),
        "execution_guards.package_install": (execution.get("package_install"), False),
        "execution_guards.credentials_used": (execution.get("credentials_used"), False),
    }
    for field, (actual, expected) in expected_values.items():
        if actual != expected:
            errors.append(f"detect-secrets fixture summary {field} {actual!r} != {expected!r}")

    required_doc_phrases = (
        "fixture-scoped",
        "detect-secrets",
        "1.5.0",
        "150",
        "200",
        "118",
        "50/0/100/0",
        "paper_ready_external_metrics=false",
    )
    required_boundary_phrases = (
        "not paper-ready",
        "external validity",
        "production safety",
        "superiority",
    )
    for path in docs:
        text = path.read_text(encoding="utf-8").lower()
        for phrase in required_doc_phrases:
            if phrase not in text:
                errors.append(f"{path.name} missing detect-secrets fixture phrase: {phrase}")
        if not all(phrase in text for phrase in required_boundary_phrases):
            errors.append(f"{path.name} missing detect-secrets fixture non-claim boundary")

    return errors


def check_claim_doc(path: Path, required_refs: tuple[str, ...]) -> list[str]:
    text = path.read_text(encoding="utf-8").lower()
    errors: list[str] = []
    for ref in required_refs:
        if ref not in text:
            errors.append(f"{path.name} missing required reference: {ref}")
    for marker in OVERCLAIM_MARKERS:
        for line in text.splitlines():
            if marker in line:
                if not any(token in line for token in ("not", "no ", "without", "cannot", "do not", "non-", "only", "bounded", "prototype", "readiness", "diagnostic", "scaffold", "before", "pending", "require", "never")):
                    errors.append(f"{path.name} contains unqualified claim phrase: {marker}")
                break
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
        *check_bipia_boundary(root / "reports" / "public_benchmark_runs" / "public_bipia_controlled_benchmark_full_report.json"),
        *check_detect_secrets_fixture_boundary(
            root
            / "reports"
            / "external_baseline_runs"
            / "detect_secrets_d0_fixture_scope"
            / "detect_secrets_fixture_baseline_summary.json",
            (
                root / "docs" / "GUARDFLOW_FINAL_MANUSCRIPT_DRAFT_2026-05-30.md",
                root / "docs" / "MANUSCRIPT_METRIC_CONSISTENCY_AUDIT.md",
                root / "docs" / "PAPER_EVIDENCE_MATRIX.md",
                root / "docs" / "PAPER_UPGRADE_ROADMAP.md",
                root / "reports" / "final_claims_consistency_audit.md",
            ),
        ),
        *check_claim_doc(root / "docs" / "GUARDFLOW_FINAL_MANUSCRIPT_DRAFT_2026-05-30.md", MANUSCRIPT_REQUIRED_REFERENCES),
        *check_claim_doc(root / "docs" / "PAPER_UPGRADE_ROADMAP.md", ROADMAP_REQUIRED_REFERENCES),
        *check_claim_doc(root / "reports" / "final_claims_consistency_audit.md", ("docs/paper_evidence_matrix.md",)),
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
