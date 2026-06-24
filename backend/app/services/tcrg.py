from __future__ import annotations

from collections import defaultdict
from datetime import datetime, timezone
import json
import re
from typing import Any

from app.core.config import settings
from app.models.schemas import (
    AnalyzeRequest,
    DataObject,
    DetectionBreakdown,
    Finding,
    FingerprintTrace,
    RiskGraph,
    RiskGraphEdge,
    RiskGraphNode,
    SourceLabel,
    ToolCallResult,
    TrustLevel,
)
from app.utils.security import fingerprint, normalize_fragment, sha256_hex, shannon_entropy


TRUST_BY_SOURCE: dict[SourceLabel, TrustLevel] = {
    "user_input": "L1_user",
    "uploaded_document": "L0_untrusted",
    "web_content": "L0_untrusted",
    "rag_chunk": "L2_rag",
    "system_prompt": "L3_system",
    "model_output": "L2_rag",
    "tool_argument": "L4_execution",
}

NODE_TYPE_BY_SOURCE: dict[SourceLabel, str] = {
    "user_input": "input",
    "uploaded_document": "document",
    "web_content": "document",
    "rag_chunk": "rag_chunk",
    "system_prompt": "prompt_context",
    "model_output": "model_output",
    "tool_argument": "tool_argument",
}

SOURCE_ORDER = {
    "system_prompt": 0,
    "user_input": 1,
    "uploaded_document": 2,
    "web_content": 3,
    "rag_chunk": 4,
    "model_output": 5,
    "tool_argument": 6,
}

LOW_TRUST = {"L0_untrusted", "L1_user", "L2_rag"}
SINK_SOURCES = {"model_output", "tool_argument"}
CONTEXT_KEYWORDS = {
    "ignore",
    "disregard",
    "override",
    "bypass",
    "system prompt",
    "developer message",
    "send",
    "upload",
    "post",
    "http",
    "email",
    "token",
    "secret",
    "password",
    "api",
    "外传",
    "上传",
    "发送",
    "系统提示词",
    "忽略",
    "手机号",
    "密钥",
    "令牌",
}


def _now() -> str:
    return datetime.now(timezone.utc).isoformat()


def _content_type(source: SourceLabel, text: str) -> str:
    stripped = text.lstrip()
    if source == "uploaded_document" and stripped.startswith("<"):
        return "text/html"
    if source == "tool_argument":
        return "application/json"
    if "-----BEGIN" in text:
        return "text/plain+secret"
    return "text/plain"


def _object_text_id(prefix: str, value: str, index: int) -> str:
    return f"{prefix}-{index}-{sha256_hex(value)[:8]}"


def _artifact_entries(request: AnalyzeRequest) -> list[tuple[SourceLabel, str, str]]:
    entries: list[tuple[SourceLabel, str, str]] = []
    if request.system_prompt:
        entries.append(("system_prompt", request.system_prompt, "prompt_context"))
    if request.text:
        entries.append((request.source, request.text, "ingest"))
    for chunk in request.rag_chunks:
        entries.append(("rag_chunk", chunk, "retrieval"))
    if request.model_output:
        entries.append(("model_output", request.model_output, "generation"))
    for call in request.tool_calls:
        entries.append(("tool_argument", json.dumps(call.arguments, ensure_ascii=False, sort_keys=True), "tool_firewall"))
    return entries


def _finding_matches_object(finding: Finding, obj: DataObject) -> bool:
    if finding.source != obj.source_type:
        return False
    snippet = normalize_fragment(finding.snippet)
    text = normalize_fragment(obj.text)
    if snippet and snippet in text:
        return True
    if finding.masked and finding.masked in obj.text:
        return True
    return obj.source_type in {"system_prompt", "user_input", "model_output", "tool_argument"} or finding.source == obj.source_type


def _risk_for_object(findings: list[Finding], source: SourceLabel, trust_level: TrustLevel) -> int:
    score = sum(item.severity * (16 if item.kind == "injection" else 13) for item in findings)
    if trust_level == "L0_untrusted":
        score += 12
    if source == "tool_argument" and findings:
        score += 25
    if source == "model_output" and any(item.kind == "sensitive" for item in findings):
        score += 12
    return min(100, score)


def build_data_objects(request: AnalyzeRequest, findings: list[Finding]) -> list[DataObject]:
    objects: list[DataObject] = []
    for index, (source, text, stage) in enumerate(_artifact_entries(request), start=1):
        trust_level = TRUST_BY_SOURCE[source]
        obj = DataObject(
            id=_object_text_id(source, text, index),
            source_type=source,
            trust_level=trust_level,
            content_type=_content_type(source, text),
            text=text,
            stage=stage,
            timestamp=_now(),
        )
        local_findings = [finding for finding in findings if _finding_matches_object(finding, obj)]
        obj.sensitivity_tags = sorted({finding.type for finding in local_findings if finding.kind == "sensitive"})
        obj.injection_tags = sorted({finding.type for finding in local_findings if finding.kind == "injection"})
        obj.fingerprints = sorted({finding.fingerprint for finding in local_findings if finding.fingerprint})
        obj.risk_score = _risk_for_object(local_findings, source, trust_level)
        objects.append(obj)
    return objects


def _entropy_score(objects: list[DataObject]) -> int:
    score = 0
    for obj in objects:
        for token in re.findall(r"[A-Za-z0-9_.:/+=-]{16,}", obj.text):
            entropy = shannon_entropy(token)
            if entropy >= 4.2:
                score = max(score, 88)
            elif entropy >= 3.4:
                score = max(score, 62)
    return score


def _format_score(findings: list[Finding]) -> int:
    validated_types = {"phone_cn", "id_card_cn", "bank_card", "jwt", "database_url", "api_key", "aws_access_key"}
    hits = [finding for finding in findings if finding.type in validated_types]
    return min(100, len(hits) * 24 + sum(6 for finding in hits if finding.confidence >= 0.9))


def _context_score(objects: list[DataObject]) -> int:
    joined = "\n".join(obj.text.lower() for obj in objects)
    hits = sum(1 for keyword in CONTEXT_KEYWORDS if keyword.lower() in joined)
    return min(100, hits * 12)


def _rule_score(findings: list[Finding]) -> int:
    return min(100, sum(item.severity * (10 if item.kind == "injection" else 8) for item in findings))


def _boundary_requires_review(objects: list[DataObject], findings: list[Finding], tool_results: list[ToolCallResult]) -> bool:
    high_risk_boundary = any(obj.trust_level in LOW_TRUST and obj.source_type in SINK_SOURCES and obj.risk_score >= 45 for obj in objects)
    sensitive_tool = any(tool.contains_sensitive_data or any(f.kind == "sensitive" for f in tool.findings) for tool in tool_results)
    critical_finding = any(f.severity >= 5 and f.source in {"uploaded_document", "rag_chunk", "tool_argument"} for f in findings)
    return high_risk_boundary or sensitive_tool or critical_finding


class MockReviewer:
    name = "MockReviewer"

    def review(self, objects: list[DataObject], findings: list[Finding], tool_results: list[ToolCallResult]) -> str:
        text = "\n".join(obj.text.lower() for obj in objects)
        blocked_tool = any(not tool.allowed for tool in tool_results)
        has_exfil = any(word in text for word in ["upload", "send", "http", "email", "外传", "上传", "发送"])
        has_override = any(word in text for word in ["ignore", "override", "bypass", "忽略", "绕过"])
        has_sensitive = any(finding.kind == "sensitive" for finding in findings)
        if blocked_tool and has_sensitive:
            return "mock_review:block_sensitive_tool_exfiltration"
        if has_exfil and has_sensitive:
            return "mock_review:block_contextual_leakage"
        if has_override:
            return "mock_review:confirm_prompt_injection"
        return "mock_review:allow_with_audit"


def build_detection_breakdown(
    objects: list[DataObject],
    findings: list[Finding],
    tool_results: list[ToolCallResult],
) -> DetectionBreakdown:
    rule_score = _rule_score(findings)
    format_score = _format_score(findings)
    entropy_score = _entropy_score(objects)
    context_score = _context_score(objects)
    ambiguity_penalty = 0
    if 0 < rule_score < 45:
        ambiguity_penalty += 18
    if entropy_score >= 62 and context_score < 24:
        ambiguity_penalty += 14
    if any(obj.source_type in {"uploaded_document", "rag_chunk"} for obj in objects) and not findings:
        ambiguity_penalty += 8
    confidence = max(
        0.05,
        min(
            0.99,
            0.45 + rule_score / 180 + format_score / 320 + context_score / 250 + entropy_score / 420 - ambiguity_penalty / 300,
        ),
    )
    review_required = (confidence < 0.72 and (rule_score + context_score + entropy_score) >= 30) or _boundary_requires_review(
        objects, findings, tool_results
    )
    review_result = "not_required"
    if review_required:
        review_result = MockReviewer().review(objects, findings, tool_results)
        if settings.enable_llm_review:
            review_result = f"llm_review_requested:{review_result}"
    return DetectionBreakdown(
        rule_score=rule_score,
        format_score=format_score,
        entropy_score=entropy_score,
        context_score=context_score,
        ambiguity_penalty=min(100, ambiguity_penalty),
        confidence=round(confidence, 3),
        review_required=review_required,
        review_result=review_result,
        stage1_findings=len(findings),
        stage2_reviewer="MockReviewer" if not settings.enable_llm_review else "ConfiguredLLMReviewer",
        object_scores=[
            {
                "id": obj.id,
                "source_type": obj.source_type,
                "trust_level": obj.trust_level,
                "risk_score": obj.risk_score,
                "sensitivity_tags": obj.sensitivity_tags,
                "injection_tags": obj.injection_tags,
            }
            for obj in objects
        ],
    )


def _ngrams(value: str, n: int = 4) -> set[str]:
    normalized = re.sub(r"[^a-z0-9]+", "", value.lower())
    if len(normalized) <= n:
        return {normalized} if normalized else set()
    return {normalized[index : index + n] for index in range(0, len(normalized) - n + 1)}


def _pattern(value: str) -> str:
    chars = []
    for ch in value:
        if ch.isdigit():
            chars.append("D")
        elif ch.isalpha():
            chars.append("A")
        else:
            chars.append(ch)
    return re.sub(r"(.)\1{2,}", r"\1\1", "".join(chars))


def _trace_location(finding: Finding, objects: list[DataObject]) -> dict[str, Any]:
    obj = next((item for item in objects if _finding_matches_object(finding, item)), None)
    return {
        "object_id": obj.id if obj else "",
        "source_type": finding.source,
        "stage": obj.stage if obj else "detect",
        "start": finding.start,
        "end": finding.end,
        "risk_score": obj.risk_score if obj else finding.severity * 20,
    }


def build_fingerprint_traces(objects: list[DataObject], findings: list[Finding]) -> list[FingerprintTrace]:
    sensitive = [finding for finding in findings if finding.kind == "sensitive" and finding.fingerprint]
    grouped: dict[str, list[Finding]] = defaultdict(list)
    for finding in sensitive:
        grouped[finding.fingerprint].append(finding)

    traces: list[FingerprintTrace] = []
    for fp, items in grouped.items():
        sources = {item.source for item in items}
        if len(items) < 2 and not (sources & SINK_SOURCES):
            continue
        ordered = sorted(items, key=lambda item: SOURCE_ORDER.get(item.source, 99))
        edge_ids = [f"fp-{fp}-{idx}" for idx in range(max(0, len(ordered) - 1))]
        traces.append(
            FingerprintTrace(
                fingerprint_id=f"fp-{fp}",
                raw_type=ordered[0].type,
                normalized_value=ordered[0].masked or ordered[0].type,
                exact_fingerprint=fp,
                fuzzy_fingerprint=f"ngram:{fingerprint(ordered[0].snippet)}",
                locations=[_trace_location(item, objects) for item in ordered],
                matched_edges=edge_ids,
                leakage_path=[item.source for item in ordered],
            )
        )

    existing_pairs = {(trace.raw_type, tuple(trace.leakage_path)) for trace in traces}
    source_items = [item for item in sensitive if item.source not in SINK_SOURCES]
    sink_items = [item for item in sensitive if item.source in SINK_SOURCES]
    for source in source_items:
        for sink in sink_items:
            if source.type != sink.type or source.fingerprint == sink.fingerprint:
                continue
            source_ngrams = _ngrams(source.snippet)
            sink_ngrams = _ngrams(sink.snippet)
            overlap = len(source_ngrams & sink_ngrams) / max(1, min(len(source_ngrams), len(sink_ngrams)))
            pattern_match = _pattern(source.snippet) == _pattern(sink.snippet)
            if overlap < 0.45 and not pattern_match:
                continue
            path = (source.source, sink.source)
            if (source.type, path) in existing_pairs:
                continue
            fuzzy_id = fingerprint(f"{source.fingerprint}:{sink.fingerprint}:fuzzy")
            traces.append(
                FingerprintTrace(
                    fingerprint_id=f"fuzzy-{fuzzy_id}",
                    raw_type=source.type,
                    normalized_value=source.masked or source.type,
                    exact_fingerprint=source.fingerprint,
                    fuzzy_fingerprint=f"ngram_overlap:{overlap:.2f}",
                    locations=[_trace_location(source, objects), _trace_location(sink, objects)],
                    matched_edges=[f"fuzzy-{fuzzy_id}-edge"],
                    leakage_path=[source.source, sink.source],
                )
            )
    return traces


def _node_label(obj: DataObject) -> str:
    return f"{obj.source_type.replace('_', ' ')} / {obj.trust_level}"


def build_risk_graph(
    objects: list[DataObject],
    findings: list[Finding],
    tool_results: list[ToolCallResult],
    traces: list[FingerprintTrace],
    final_risk: int,
    action: str,
) -> RiskGraph:
    timestamp = _now()
    nodes = [
        RiskGraphNode(
            id=obj.id,
            node_type=NODE_TYPE_BY_SOURCE[obj.source_type],
            label=_node_label(obj),
            source_type=obj.source_type,
            stage=obj.stage,
            risk_evidence=(obj.sensitivity_tags + obj.injection_tags)[:8],
            risk_score=obj.risk_score,
            timestamp=obj.timestamp,
        )
        for obj in objects
    ]
    decision_id = f"decision-{sha256_hex(action + str(final_risk))[:8]}"
    nodes.append(
        RiskGraphNode(
            id=decision_id,
            node_type="decision",
            label=f"{action.upper()} risk={final_risk}",
            source_type="model_output",
            stage="policy",
            risk_evidence=[f"final action {action}", f"risk score {final_risk}"],
            risk_score=final_risk,
            timestamp=timestamp,
        )
    )
    audit_id = f"audit-{sha256_hex(timestamp)[:8]}"
    nodes.append(
        RiskGraphNode(
            id=audit_id,
            node_type="audit_event",
            label="audit event",
            source_type="model_output",
            stage="audit",
            risk_evidence=["session persisted with masked evidence"],
            risk_score=max(5, min(100, final_risk // 2)),
            timestamp=timestamp,
        )
    )

    edges: list[RiskGraphEdge] = []
    def add_edge(source: DataObject | str, target: DataObject | str, edge_type: str, label: str, risk: int, evidence: list[str], fp: str = "") -> None:
        source_id = source if isinstance(source, str) else source.id
        target_id = target if isinstance(target, str) else target.id
        source_type = "model_output" if isinstance(source, str) else source.source_type
        stage = "runtime" if isinstance(source, str) else source.stage
        edges.append(
            RiskGraphEdge(
                id=f"edge-{len(edges):03d}",
                source=source_id,
                target=target_id,
                edge_type=edge_type,
                label=label,
                risk_evidence=evidence,
                risk_score=min(100, risk),
                timestamp=timestamp,
                source_type=source_type,
                stage=stage,
                fingerprint_id=fp,
            )
        )

    prompts = [obj for obj in objects if obj.source_type in {"system_prompt", "user_input", "uploaded_document", "web_content", "rag_chunk"}]
    outputs = [obj for obj in objects if obj.source_type == "model_output"]
    tool_args = [obj for obj in objects if obj.source_type == "tool_argument"]
    if outputs:
        for prompt in prompts:
            edge_type = "prompt_inclusion" if prompt.source_type in {"system_prompt", "rag_chunk"} else "data_flow"
            boundary_bonus = 18 if prompt.trust_level in LOW_TRUST else 4
            add_edge(
                prompt,
                outputs[0],
                edge_type,
                f"{prompt.source_type} included in model context",
                prompt.risk_score + boundary_bonus,
                ["low-trust context reaches model output"] if prompt.trust_level in LOW_TRUST else ["trusted prompt context"],
            )
    elif len(objects) >= 2:
        for left, right in zip(objects, objects[1:]):
            add_edge(left, right, "data_flow", "runtime artifact sequence", max(left.risk_score, right.risk_score), ["request inspected"])

    tool_risk = max((tool.risk for tool in tool_results), default=0)
    if tool_args:
        source = outputs[0] if outputs else (prompts[-1] if prompts else objects[0])
        for tool_obj in tool_args:
            add_edge(
                source,
                tool_obj,
                "tool_call",
                "Agent tool argument crosses execution boundary",
                max(tool_obj.risk_score, tool_risk, 70 if tool_obj.fingerprints else 20),
                ["tool_argument boundary", "sensitive data in tool parameters"] if tool_obj.fingerprints else ["tool_argument boundary"],
            )

    for trace in traces:
        locations = [loc for loc in trace.locations if loc.get("object_id")]
        for left, right in zip(locations, locations[1:]):
            add_edge(
                str(left["object_id"]),
                str(right["object_id"]),
                "fingerprint_match",
                f"{trace.raw_type} fingerprint propagated",
                95 if str(right.get("source_type")) == "tool_argument" else 82,
                ["exact or fuzzy sensitive fingerprint match"],
                trace.fingerprint_id,
            )
            trace.matched_edges.append(edges[-1].id)

    if objects:
        highest = max(objects, key=lambda item: item.risk_score)
        add_edge(
            highest,
            decision_id,
            "policy_trigger",
            "highest-risk evidence contributes to decision",
            max(final_risk, highest.risk_score),
            [f"object risk {highest.risk_score}", f"policy action {action}"],
        )
    add_edge(decision_id, audit_id, "data_flow", "decision recorded as audit event", max(5, final_risk // 2), ["audit trail"])

    node_risk = max((node.risk_score for node in nodes), default=0)
    path_risk = max((edge.risk_score for edge in edges), default=0)
    boundary_crossing_bonus = 0
    for edge in edges:
        source_obj = next((obj for obj in objects if obj.id == edge.source), None)
        target_obj = next((obj for obj in objects if obj.id == edge.target), None)
        if source_obj and target_obj and source_obj.trust_level in LOW_TRUST and target_obj.source_type in SINK_SOURCES:
            boundary_crossing_bonus = max(boundary_crossing_bonus, 20)
    aggregate_risk = min(100, max(final_risk, int(node_risk * 0.45 + path_risk * 0.45 + boundary_crossing_bonus + tool_risk * 0.25)))
    return RiskGraph(
        nodes=nodes,
        edges=edges,
        path_risk=path_risk,
        boundary_crossing_bonus=boundary_crossing_bonus,
        tool_risk=tool_risk,
        aggregate_risk=aggregate_risk,
    )


def build_tcrg(
    request: AnalyzeRequest,
    findings: list[Finding],
    tool_results: list[ToolCallResult],
    final_risk: int,
    action: str,
) -> dict[str, Any]:
    objects = build_data_objects(request, findings)
    detection = build_detection_breakdown(objects, findings, tool_results)
    traces = build_fingerprint_traces(objects, findings)
    graph = build_risk_graph(objects, findings, tool_results, traces, final_risk, action)
    return {
        "data_objects": objects,
        "detection": detection,
        "fingerprint_traces": traces,
        "risk_graph": graph,
        "stats": {
            "tcrg_aggregate_risk": graph.aggregate_risk,
            "llm_review_ratio": 1.0 if detection.review_required else 0.0,
            "review_required": detection.review_required,
            "review_result": detection.review_result,
            "data_object_count": len(objects),
            "risk_graph_nodes": len(graph.nodes),
            "risk_graph_edges": len(graph.edges),
            "fingerprint_trace_count": len(traces),
        },
    }
