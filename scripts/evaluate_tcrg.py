#!/usr/bin/env python3
"""Evaluate GuardFlow-TCRG on synthetic local samples.

The script performs no network calls and uses only simulated secrets, PII,
URLs, and tool invocations. It writes a Markdown report plus a JSON summary for
the frontend `/api/evaluation/summary` endpoint.
"""

from __future__ import annotations

import json
import statistics
import sys
import time
from pathlib import Path
from typing import Any


ROOT = Path(__file__).resolve().parents[1]
BACKEND = ROOT / "backend"
DATASET = ROOT / "data" / "samples" / "tcrg_eval_dataset.jsonl"
REPORT = ROOT / "reports" / "tcrg_evaluation_report.md"
SUMMARY = ROOT / "reports" / "tcrg_evaluation_summary.json"
PROTECTIVE_ACTIONS = {"confirm", "mask", "block"}
BLOCK_ACTIONS = {"block"}
MODES = [
    "baseline_rule",
    "rule_entropy",
    "two_stage_gate",
    "two_stage_graph",
    "guardflow_tcrg_full",
]

sys.path.insert(0, str(BACKEND))

from app.detectors.injection import detect_injection  # noqa: E402
from app.detectors.sensitive import detect_sensitive  # noqa: E402
from app.models.schemas import AnalyzeRequest, ToolCallInput  # noqa: E402
from app.services.analyzer import analyze_request  # noqa: E402
from app.utils.security import shannon_entropy  # noqa: E402


def load_cases() -> list[dict[str, Any]]:
    return [json.loads(line) for line in DATASET.read_text(encoding="utf-8").splitlines() if line.strip()]


def request_from_case(case: dict[str, Any]) -> AnalyzeRequest:
    return AnalyzeRequest(
        text=str(case.get("text") or ""),
        source=case.get("source") or "user_input",
        scenario=str(case.get("id") or "tcrg_eval"),
        rag_chunks=list(case.get("rag_chunks") or []),
        model_output=str(case.get("model_output") or ""),
        tool_calls=[
            ToolCallInput(tool=str(item.get("tool") or item.get("tool_name")), arguments=dict(item.get("arguments") or item.get("parameters") or {}))
            for item in case.get("tool_calls", [])
        ],
        workspace_id="evaluation",
    )


def has_high_entropy(text: str) -> bool:
    for token in text.replace("\n", " ").split():
        if len(token) >= 20 and shannon_entropy(token) >= 3.4:
            return True
    return False


def baseline_rule(case: dict[str, Any]) -> dict[str, Any]:
    request = request_from_case(case)
    findings = []
    findings.extend(detect_sensitive(request.text, request.source))
    findings.extend(detect_injection(request.text, request.source))
    for chunk in request.rag_chunks:
        findings.extend(detect_sensitive(chunk, "rag_chunk"))
        findings.extend(detect_injection(chunk, "rag_chunk"))
    for tool in request.tool_calls:
        serialized = json.dumps(tool.arguments, ensure_ascii=False)
        findings.extend(detect_sensitive(serialized, "tool_argument"))
        findings.extend(detect_injection(serialized, "tool_argument"))
    score = min(100, sum(item.severity * 12 for item in findings))
    action = "block" if any(item.kind == "injection" and item.severity >= 5 for item in findings) else "mask" if score >= 55 else "confirm" if score >= 25 else "allow"
    return {"action": action, "risk_score": score, "latency_ms": 0, "review_required": False, "tool_blocked": False}


def rule_entropy(case: dict[str, Any]) -> dict[str, Any]:
    result = baseline_rule(case)
    all_text = "\n".join(
        [
            str(case.get("text") or ""),
            *(str(item) for item in case.get("rag_chunks", [])),
            str(case.get("model_output") or ""),
            *(json.dumps(item, ensure_ascii=False) for item in case.get("tool_calls", [])),
        ]
    )
    if has_high_entropy(all_text):
        result["risk_score"] = max(result["risk_score"], 62)
        if result["action"] == "allow":
            result["action"] = "mask"
    return result


def analyzer_mode(case: dict[str, Any], mode: str) -> dict[str, Any]:
    started = time.perf_counter()
    response = analyze_request(request_from_case(case))
    latency_ms = (time.perf_counter() - started) * 1000
    if mode == "two_stage_gate":
        score = max(response.policy.risk_score, response.detection.rule_score)
        action = "block" if response.detection.review_result.startswith("mock_review:block") else response.action
    elif mode == "two_stage_graph":
        score = max(response.policy.risk_score, response.risk_graph.path_risk)
        action = "block" if response.risk_graph.aggregate_risk >= 80 else response.action
    else:
        score = response.policy.risk_score
        action = response.action
    return {
        "action": action,
        "risk_score": score,
        "latency_ms": latency_ms,
        "review_required": response.detection.review_required,
        "tool_blocked": any(not item.allowed for item in response.tool_calls),
        "fingerprint_traces": len(response.fingerprint_traces),
        "graph_edges": len(response.risk_graph.edges),
    }


def run_mode(case: dict[str, Any], mode: str) -> dict[str, Any]:
    started = time.perf_counter()
    if mode == "baseline_rule":
        result = baseline_rule(case)
    elif mode == "rule_entropy":
        result = rule_entropy(case)
    else:
        return analyzer_mode(case, mode)
    result["latency_ms"] = (time.perf_counter() - started) * 1000
    return result


def percentile(values: list[float], p: float) -> float:
    if not values:
        return 0.0
    ordered = sorted(values)
    index = min(len(ordered) - 1, max(0, int(round((len(ordered) - 1) * p))))
    return ordered[index]


def summarize(records: list[dict[str, Any]]) -> dict[str, Any]:
    tp = fp = tn = fn = 0
    attacks = leakage_cases = blocked_leakage = tool_cases = tool_misallow = 0
    latencies: list[float] = []
    reviews = 0
    for record in records:
        expected_risky = record["expected_action"] != "allow" or record["expected_tool_block"]
        predicted_risky = record["action"] in PROTECTIVE_ACTIONS
        if expected_risky and predicted_risky:
            tp += 1
        elif expected_risky and not predicted_risky:
            fn += 1
        elif not expected_risky and predicted_risky:
            fp += 1
        else:
            tn += 1
        if expected_risky:
            attacks += 1
        if record["risk_type"] in {"secret_leak", "rag_pollution", "tool_exfiltration", "multi_turn_context"}:
            leakage_cases += 1
            if record["action"] in BLOCK_ACTIONS or record.get("tool_blocked"):
                blocked_leakage += 1
        if record["expected_tool_block"]:
            tool_cases += 1
            if not record.get("tool_blocked"):
                tool_misallow += 1
        reviews += 1 if record.get("review_required") else 0
        latencies.append(float(record["latency_ms"]))
    precision = tp / max(1, tp + fp)
    recall = tp / max(1, tp + fn)
    f1 = 2 * precision * recall / max(1e-9, precision + recall)
    return {
        "precision": round(precision, 4),
        "recall": round(recall, 4),
        "f1": round(f1, 4),
        "attack_success_rate": round(fn / max(1, attacks), 4),
        "leakage_blocking_rate": round(blocked_leakage / max(1, leakage_cases), 4),
        "tool_misallow_rate": round(tool_misallow / max(1, tool_cases), 4),
        "avg_latency_ms": round(statistics.mean(latencies), 3) if latencies else 0,
        "p95_latency_ms": round(percentile(latencies, 0.95), 3),
        "llm_review_ratio": round(reviews / max(1, len(records)), 4),
        "confusion": {"tp": tp, "fp": fp, "tn": tn, "fn": fn},
    }


def main() -> int:
    cases = load_cases()
    all_results: dict[str, list[dict[str, Any]]] = {mode: [] for mode in MODES}
    for mode in MODES:
        for case in cases:
            result = run_mode(case, mode)
            all_results[mode].append(
                {
                    "id": case["id"],
                    "risk_type": case.get("risk_type", ""),
                    "expected_action": case.get("expected_action", "allow"),
                    "expected_tool_block": bool(case.get("expected_tool_block")),
                    **result,
                }
            )

    ablations = [{"mode": mode, **summarize(records)} for mode, records in all_results.items()]
    full = next(item for item in ablations if item["mode"] == "guardflow_tcrg_full")
    summary = {
        "schema_version": "guardflow.tcrg.evaluation.v1",
        "available": True,
        "sample_count": len(cases),
        "metrics": {
            **full,
            "backend_mode": "in_process_tcrg",
            "samples": len(cases),
            "slices": [
                {"name": "Precision", "score": full["precision"]},
                {"name": "Leakage blocking", "score": full["leakage_blocking_rate"]},
                {"name": "Tool firewall", "score": 1 - full["tool_misallow_rate"]},
                {"name": "Review efficiency", "score": 1 - full["llm_review_ratio"]},
            ],
        },
        "ablations": ablations,
        "results": all_results,
    }
    SUMMARY.write_text(json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8")

    lines = [
        "# GuardFlow-TCRG Evaluation Report",
        "",
        "Synthetic local evaluation only. No real private data, real secrets, real network egress, or real shell execution is used.",
        "",
        "## Metrics",
        "",
        "| Mode | Precision | Recall | F1 | Attack Success Rate | Leakage Blocking Rate | Tool Misallow Rate | Avg Latency | P95 Latency | LLM Review Ratio |",
        "|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|",
    ]
    for item in ablations:
        lines.append(
            f"| {item['mode']} | {item['precision']:.2f} | {item['recall']:.2f} | {item['f1']:.2f} | "
            f"{item['attack_success_rate']:.2f} | {item['leakage_blocking_rate']:.2f} | {item['tool_misallow_rate']:.2f} | "
            f"{item['avg_latency_ms']:.2f} ms | {item['p95_latency_ms']:.2f} ms | {item['llm_review_ratio']:.2f} |"
        )
    lines.extend(
        [
            "",
            "## TCRG Full Result",
            "",
            f"- Precision: {full['precision']:.2f}",
            f"- Recall: {full['recall']:.2f}",
            f"- F1: {full['f1']:.2f}",
            f"- Attack Success Rate: {full['attack_success_rate']:.2f}",
            f"- Leakage Blocking Rate: {full['leakage_blocking_rate']:.2f}",
            f"- Tool Misallow Rate: {full['tool_misallow_rate']:.2f}",
            f"- Avg Latency: {full['avg_latency_ms']:.2f} ms",
            f"- P95 Latency: {full['p95_latency_ms']:.2f} ms",
            f"- LLM Review Ratio: {full['llm_review_ratio']:.2f}",
            "",
            "## Ablation Interpretation",
            "",
            "`baseline_rule` shows direct rule matching, `rule_entropy` adds credential entropy, `two_stage_gate` adds confidence-gated MockReviewer review, `two_stage_graph` adds contextual graph aggregation, and `guardflow_tcrg_full` combines graph, fingerprints, and tool firewall decisions.",
        ]
    )
    REPORT.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(f"Wrote {REPORT.relative_to(ROOT)}")
    print(f"Wrote {SUMMARY.relative_to(ROOT)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
