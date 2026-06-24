from __future__ import annotations

from datetime import datetime, timezone
import uuid
from collections import Counter

from app.detectors.injection import detect_injection
from app.detectors.sensitive import detect_sensitive
from app.models.schemas import AnalyzeRequest, AnalyzeResponse, Finding, SourceLabel
from app.services.masking import mask_sensitive_text
from app.services.policy import ACTION_THRESHOLDS, POLICY_VERSION, RULE_VERSION, decide_policy
from app.services.tcrg import build_tcrg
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


def _action_for_score(score: int, policy_profile: dict | None = None) -> str:
    thresholds = (policy_profile or {}).get("action_thresholds") or {}
    confirm = int(thresholds.get("confirm", ACTION_THRESHOLDS["confirm"]))
    mask = int(thresholds.get("mask", ACTION_THRESHOLDS["mask"]))
    block = int(thresholds.get("block", ACTION_THRESHOLDS["block"]))
    if score >= block:
        return "block"
    if score >= mask:
        return "mask"
    if score >= confirm:
        return "confirm"
    return "allow"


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
    request_for_tcrg = request.model_copy(update={"tool_calls": tool_calls}, deep=True)
    tcrg = build_tcrg(request_for_tcrg, findings, tool_results, policy.risk_score, policy.action)
    tcrg_risk = int(tcrg["risk_graph"].aggregate_risk)
    review_result = str(tcrg["detection"].review_result)
    review_is_actionable = review_result.startswith("mock_review:block") or review_result.startswith("mock_review:confirm")
    tcrg_has_actionable_evidence = bool(findings or tool_results or tcrg["fingerprint_traces"] or review_is_actionable)
    if tcrg_has_actionable_evidence and tcrg_risk > policy.risk_score:
        next_action = "block" if any(not result.allowed for result in tool_results) else _action_for_score(tcrg_risk, policy_profile)
        policy = policy.model_copy(
            update={
                "risk_score": tcrg_risk,
                "action": next_action,
                "reasons": [
                    *policy.reasons,
                    f"TCRG aggregate path risk {tcrg_risk}",
                ][:8],
            }
        )
        tcrg = build_tcrg(request_for_tcrg, findings, tool_results, policy.risk_score, policy.action)
    masked_text = mask_sensitive_text(
        request.text,
        [finding for finding in findings if finding.source == request.source and finding.kind == "sensitive"],
    )
    graph = build_flow_graph(artifacts, findings, tool_results)
    timeline = [
        {"step": "ingest", "label": "Request received", "status": "done"},
        {"step": "detect", "label": f"{len(findings)} evidence items detected", "status": "done"},
        {
            "step": "tcrg",
            "label": f"{len(tcrg['data_objects'])} DataObjects, graph risk {tcrg['risk_graph'].aggregate_risk}",
            "status": "review" if tcrg["detection"].review_required else "done",
        },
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
        **tcrg["stats"],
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
        data_objects=tcrg["data_objects"],
        detection=tcrg["detection"],
        risk_graph=tcrg["risk_graph"],
        fingerprint_traces=tcrg["fingerprint_traces"],
        timeline=timeline,
        stats=stats,
    )
