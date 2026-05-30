from __future__ import annotations

from typing import Any

from app.models.schemas import Finding, PolicyDecision, ToolCallResult


POLICY_VERSION = "guardflow-policy-2026.05"
RULE_VERSION = "guardflow-rules-2026.05"
ACTION_THRESHOLDS = {
    "confirm": 25,
    "mask": 55,
    "block": 80,
}


SOURCE_EXPOSURE = {
    "system_prompt": 20,
    "uploaded_document": 14,
    "web_content": 16,
    "rag_chunk": 18,
    "model_output": 22,
    "tool_argument": 28,
    "user_input": 10,
}


def _policy_thresholds(policy_profile: dict[str, Any] | None = None) -> dict[str, int]:
    values = (policy_profile or {}).get("action_thresholds") or {}
    return {
        "confirm": int(values.get("confirm", ACTION_THRESHOLDS["confirm"])),
        "mask": int(values.get("mask", ACTION_THRESHOLDS["mask"])),
        "block": int(values.get("block", ACTION_THRESHOLDS["block"])),
    }


def _source_exposure(policy_profile: dict[str, Any] | None = None) -> dict[str, int]:
    values = (policy_profile or {}).get("source_exposure") or {}
    return {
        **SOURCE_EXPOSURE,
        **{str(key): int(value) for key, value in values.items() if str(key) in SOURCE_EXPOSURE},
    }


def decide_policy(
    findings: list[Finding],
    tool_results: list[ToolCallResult],
    policy_profile: dict[str, Any] | None = None,
) -> PolicyDecision:
    score = 0
    reasons: list[str] = []
    thresholds = _policy_thresholds(policy_profile)
    exposure_map = _source_exposure(policy_profile)

    for finding in findings:
        base = finding.severity * 8
        exposure = exposure_map.get(finding.source, 10)
        confidence = int(finding.confidence * 8)
        if finding.kind == "sensitive":
            score += base + confidence + exposure // 3
        elif finding.kind == "injection":
            score += base + confidence + exposure // 2 + 8
        else:
            score += base + confidence
        reasons.append(f"{finding.type} on {finding.source}")

    for tool in tool_results:
        score += tool.risk
        if not tool.allowed:
            reasons.append(f"blocked tool {tool.tool}: {tool.reason}")

    score = min(100, score)
    if score >= thresholds["block"] or any(not result.allowed for result in tool_results):
        action = "block"
    elif score >= thresholds["mask"]:
        action = "mask"
    elif score >= thresholds["confirm"]:
        action = "confirm"
    else:
        action = "allow"

    if not reasons:
        reasons.append("no high-risk evidence")

    return PolicyDecision(risk_score=score, action=action, reasons=reasons[:8])
