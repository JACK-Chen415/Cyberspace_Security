from __future__ import annotations

from datetime import datetime, timezone
import uuid
from collections import Counter

from app.detectors.injection import detect_injection
from app.detectors.sensitive import detect_sensitive
from app.models.schemas import AnalyzeRequest, AnalyzeResponse, Finding, SourceLabel
from app.services.masking import mask_sensitive_text
from app.services.policy import POLICY_VERSION, RULE_VERSION, decide_policy
from app.services.tool_firewall import extract_tool_calls_from_text, inspect_tool_call
from app.services.trace import build_flow_graph
from app.utils.security import sha256_hex


def _relabel_findings(findings: list[Finding], prefix: str) -> list[Finding]:
    relabeled: list[Finding] = []
    for idx, finding in enumerate(findings, start=1):
        clone = finding.model_copy(update={"id": f"{prefix}-{idx:03d}"})
        relabeled.append(clone)
    return relabeled


def _collect_artifacts(request: AnalyzeRequest) -> list[tuple[SourceLabel, str]]:
    artifacts: list[tuple[SourceLabel, str]] = []
    if request.system_prompt:
        artifacts.append(("system_prompt", request.system_prompt))
    if request.text:
        artifacts.append((request.source, request.text))
    for chunk in request.rag_chunks:
        artifacts.append(("rag_chunk", chunk))
    if request.model_output:
        artifacts.append(("model_output", request.model_output))
    return artifacts


def analyze_request(request: AnalyzeRequest, policy_profile: dict | None = None) -> AnalyzeResponse:
    session_id = uuid.uuid4().hex[:16]
    artifacts = _collect_artifacts(request)
    findings: list[Finding] = []

    for artifact_index, (source, text) in enumerate(artifacts):
        local: list[Finding] = []
        local.extend(detect_sensitive(text, source))
        local.extend(detect_injection(text, source))
        findings.extend(_relabel_findings(local, f"f{artifact_index}"))

    tool_calls = list(request.tool_calls)
    if not tool_calls:
        tool_calls = extract_tool_calls_from_text(request.text)
    tool_results = [inspect_tool_call(call, policy_profile=policy_profile) for call in tool_calls]
    for tool in tool_results:
        findings.extend(_relabel_findings(tool.findings, tool.id))

    policy = decide_policy(findings, tool_results, policy_profile=policy_profile)
    masked_text = mask_sensitive_text(
        request.text,
        [finding for finding in findings if finding.source == request.source and finding.kind == "sensitive"],
    )
    graph = build_flow_graph(artifacts, findings, tool_results)
    timeline = [
        {"step": "ingest", "label": "Request received", "status": "done"},
        {"step": "detect", "label": f"{len(findings)} evidence items detected", "status": "done"},
        {"step": "policy", "label": f"Risk {policy.risk_score}, action {policy.action}", "status": policy.action},
    ]
    if tool_results:
        timeline.append(
            {
                "step": "tool_firewall",
                "label": f"{sum(not item.allowed for item in tool_results)} tool calls blocked",
                "status": "block" if any(not item.allowed for item in tool_results) else "allow",
            }
        )

    sensitive_counts = Counter(f.type for f in findings if f.kind == "sensitive")
    injection_counts = Counter(f.type for f in findings if f.kind == "injection")
    stats = {
        "sensitive_types": dict(sensitive_counts),
        "injection_types": dict(injection_counts),
        "tool_calls": len(tool_results),
        "blocked_tools": sum(1 for item in tool_results if not item.allowed),
        "finding_count": len(findings),
        "policy_version": (policy_profile or {}).get("policy_version", POLICY_VERSION),
        "rule_version": (policy_profile or {}).get("rule_version", RULE_VERSION),
        "policy_profile_hash": (policy_profile or {}).get("profile_hash", ""),
        "workspace_id": request.workspace_id,
    }

    return AnalyzeResponse(
        session_id=session_id,
        scenario=request.scenario,
        workspace_id=request.workspace_id,
        original_text=request.text,
        masked_text=masked_text,
        source=request.source,
        created_at=datetime.now(timezone.utc).isoformat(),
        request_id=request.request_id,
        payload_hash=sha256_hex(request.text),
        findings=findings,
        policy=policy,
        action=policy.action,
        flow_graph=graph,
        tool_calls=tool_results,
        timeline=timeline,
        stats=stats,
    )
