from __future__ import annotations

import base64
from collections import Counter
from datetime import datetime, timedelta, timezone
import hashlib
import json
import re
from typing import Any

from sqlalchemy import and_, desc, func, or_
from sqlalchemy.orm import Session

from app.core.config import settings
from app.detectors.sensitive import detect_sensitive
from app.models.schemas import Action, AnalyzeResponse, AuditListItem, SourceLabel
from app.services.masking import mask_sensitive_text
from app.services.policy import POLICY_VERSION, RULE_VERSION
from app.storage.database import (
    AuditSession,
    FindingRecord,
    FlowEdgeRecord,
    FlowNodeRecord,
    ToolCallRecord,
)


SENSITIVE_KEY_RE = re.compile(r"(api[_-]?key|authorization|auth|body|content|password|secret|token)", re.I)
RESIDUAL_SECRET_FRAGMENT_RE = re.compile(
    r"\b(?=[A-Za-z0-9_-]{16,}\b)(?=[A-Za-z0-9_-]*[A-Za-z])(?=[A-Za-z0-9_-]*\d)[A-Za-z0-9_-]{16,}\b"
)


def _mask_text(value: str) -> str:
    findings = detect_sensitive(value, "user_input")
    masked = mask_sensitive_text(value, findings)
    return RESIDUAL_SECRET_FRAGMENT_RE.sub("[SECRET_FRAGMENT_MASKED]", masked)


def _redact_value(value: Any, key: str = "") -> Any:
    if isinstance(value, dict):
        return {str(item_key): _redact_value(item_value, str(item_key)) for item_key, item_value in value.items()}
    if isinstance(value, list):
        return [_redact_value(item) for item in value]
    if isinstance(value, str):
        if key and SENSITIVE_KEY_RE.search(key) and value:
            return "[redacted]"
        return _mask_text(value)
    return value


def _payload_hash(response: AnalyzeResponse) -> str:
    if response.payload_hash:
        return response.payload_hash
    payload = {
        "scenario": response.scenario,
        "source": response.source,
        "original_text": response.original_text,
        "tool_calls": [{"tool": call.tool, "arguments": call.arguments} for call in response.tool_calls],
    }
    serialized = json.dumps(payload, ensure_ascii=False, sort_keys=True, default=str)
    return hashlib.sha256(serialized.encode("utf-8")).hexdigest()


def _redacted_response(response: AnalyzeResponse, payload_hash: str) -> AnalyzeResponse:
    if settings.audit_persist_raw:
        return response

    findings = []
    for finding in response.findings:
        snippet = finding.masked or _mask_text(finding.snippet)
        findings.append(finding.model_copy(update={"snippet": snippet}))

    tool_calls = []
    for tool in response.tool_calls:
        tool_findings = []
        for finding in tool.findings:
            snippet = finding.masked or _mask_text(finding.snippet)
            tool_findings.append(finding.model_copy(update={"snippet": snippet}))
        redacted_arguments = _redact_value(tool.arguments)
        tool_calls.append(
            tool.model_copy(
                update={
                    "arguments": redacted_arguments,
                    "parameters": redacted_arguments,
                    "findings": tool_findings,
                }
            )
        )

    data_objects = []
    for data_object in response.data_objects:
        data_objects.append(data_object.model_copy(update={"text": _mask_text(data_object.text)}))

    stats = {
        **response.stats,
        "payload_hash": payload_hash,
        "privacy": "raw fields redacted",
    }
    return response.model_copy(
        update={
            "original_text": response.masked_text,
            "findings": findings,
            "tool_calls": tool_calls,
            "data_objects": data_objects,
            "stats": stats,
        },
        deep=True,
    )


def _redact_summary_payload(summary: dict[str, Any]) -> dict[str, Any]:
    if settings.audit_persist_raw:
        return summary
    summary["original_text"] = summary.get("masked_text") or _mask_text(str(summary.get("original_text") or ""))
    for finding in summary.get("findings", []):
        if isinstance(finding, dict):
            finding["snippet"] = finding.get("masked") or _mask_text(str(finding.get("snippet") or ""))
    for tool in summary.get("tool_calls", []):
        if isinstance(tool, dict):
            tool["arguments"] = _redact_value(tool.get("arguments", {}))
            tool["parameters"] = _redact_value(tool.get("parameters", {}))
            for finding in tool.get("findings", []):
                if isinstance(finding, dict):
                    finding["snippet"] = finding.get("masked") or _mask_text(str(finding.get("snippet") or ""))
    for data_object in summary.get("data_objects", []):
        if isinstance(data_object, dict):
            data_object["text"] = _mask_text(str(data_object.get("text") or ""))
    return summary


def save_audit(
    db: Session,
    response: AnalyzeResponse,
    request_id: str = "",
    workspace_id: str | None = None,
) -> None:
    payload_hash = _payload_hash(response)
    response.payload_hash = payload_hash
    response.workspace_id = workspace_id or response.workspace_id or settings.default_workspace_id
    if request_id:
        response.request_id = request_id
    stored = _redacted_response(response, payload_hash)
    stored.payload_hash = payload_hash
    stored.request_id = request_id or stored.request_id
    stored.stats = {**stored.stats, "request_id": request_id}
    record = AuditSession(
        session_id=response.session_id,
        workspace_id=response.workspace_id,
        scenario=response.scenario,
        source=response.source,
        request_id=request_id,
        payload_hash=payload_hash,
        policy_version=str(response.stats.get("policy_version") or POLICY_VERSION),
        rule_version=str(response.stats.get("rule_version") or RULE_VERSION),
        original_text=response.original_text if settings.audit_persist_raw else stored.original_text,
        masked_text=stored.masked_text,
        risk_score=response.policy.risk_score,
        action=response.action,
        summary_json=stored.model_dump_json(),
    )
    db.add(record)
    for finding in stored.findings:
        db.add(
            FindingRecord(
                session_id=response.session_id,
                finding_id=finding.id,
                kind=finding.kind,
                finding_type=finding.type,
                source=finding.source,
                severity=finding.severity,
                confidence=f"{finding.confidence:.2f}",
                snippet=finding.snippet,
                rule_id=finding.rule_id,
                message=finding.message,
            )
        )
    for node in response.flow_graph.nodes:
        db.add(
            FlowNodeRecord(
                session_id=response.session_id,
                node_id=node.id,
                label=node.label,
                source=node.source,
                risk=node.risk,
                finding_type=node.finding_type,
            )
        )
    for edge in response.flow_graph.edges:
        db.add(
            FlowEdgeRecord(
                session_id=response.session_id,
                edge_id=edge.id,
                source_node=edge.source,
                target_node=edge.target,
                label=edge.label,
                risk=edge.risk,
                fingerprint=edge.fingerprint,
            )
        )
    for tool in stored.tool_calls:
        db.add(
            ToolCallRecord(
                session_id=response.session_id,
                tool_call_id=tool.id,
                tool=tool.tool,
                arguments_json=json.dumps(tool.arguments, ensure_ascii=False),
                allowed=tool.allowed,
                reason=tool.reason,
                risk=tool.risk,
            )
        )
    db.commit()


def _filtered_audit_query(
    db: Session,
    workspace_id: str | None = None,
    action: Action | None = None,
    source: SourceLabel | None = None,
    scenario: str | None = None,
    risk_min: int | None = None,
    risk_max: int | None = None,
    request_id: str | None = None,
    payload_hash: str | None = None,
    policy_version: str | None = None,
    rule_version: str | None = None,
    created_from: str | None = None,
    created_to: str | None = None,
    finding_type: str | None = None,
    tool: str | None = None,
    tool_allowed: bool | None = None,
):
    query = db.query(AuditSession)
    if workspace_id:
        query = query.filter(AuditSession.workspace_id == workspace_id)
    if action:
        query = query.filter(AuditSession.action == action)
    if source:
        query = query.filter(AuditSession.source == source)
    if scenario:
        query = query.filter(AuditSession.scenario.ilike(f"%{scenario}%"))
    if risk_min is not None:
        query = query.filter(AuditSession.risk_score >= risk_min)
    if risk_max is not None:
        query = query.filter(AuditSession.risk_score <= risk_max)
    if request_id:
        query = query.filter(AuditSession.request_id == request_id)
    if payload_hash:
        query = query.filter(AuditSession.payload_hash == payload_hash)
    if policy_version:
        query = query.filter(AuditSession.policy_version == policy_version)
    if rule_version:
        query = query.filter(AuditSession.rule_version == rule_version)
    if created_from:
        query = query.filter(AuditSession.created_at >= _db_datetime(_parse_datetime(created_from)))
    if created_to:
        query = query.filter(AuditSession.created_at <= _db_datetime(_parse_datetime(created_to)))
    if finding_type:
        query = query.filter(
            AuditSession.session_id.in_(
                db.query(FindingRecord.session_id).filter(FindingRecord.finding_type == finding_type)
            )
        )
    if tool:
        query = query.filter(AuditSession.session_id.in_(db.query(ToolCallRecord.session_id).filter(ToolCallRecord.tool == tool)))
    if tool_allowed is not None:
        query = query.filter(
            AuditSession.session_id.in_(db.query(ToolCallRecord.session_id).filter(ToolCallRecord.allowed == tool_allowed))
        )
    return query


def _parse_datetime(value: str) -> datetime:
    try:
        parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError:
        raise ValueError(f"invalid datetime: {value}") from None
    if parsed.tzinfo is None:
        parsed = parsed.replace(tzinfo=timezone.utc)
    return parsed


def _db_datetime(value: datetime) -> datetime:
    if settings.database_url.startswith("sqlite") and value.tzinfo is not None:
        return value.astimezone(timezone.utc).replace(tzinfo=None)
    return value


def _encode_cursor(row: AuditSession) -> str:
    payload = json.dumps({"created_at": row.created_at.isoformat(), "id": row.id}, sort_keys=True)
    return base64.urlsafe_b64encode(payload.encode("utf-8")).decode("ascii").rstrip("=")


def _decode_cursor(cursor: str) -> tuple[datetime, int]:
    try:
        padded = cursor + "=" * (-len(cursor) % 4)
        payload = json.loads(base64.urlsafe_b64decode(padded.encode("ascii")).decode("utf-8"))
        return _db_datetime(_parse_datetime(str(payload["created_at"]))), int(payload["id"])
    except Exception:
        raise ValueError("invalid audit cursor") from None


def list_audits(
    db: Session,
    limit: int = 50,
    workspace_id: str | None = None,
    action: Action | None = None,
    source: SourceLabel | None = None,
    scenario: str | None = None,
    risk_min: int | None = None,
    request_id: str | None = None,
    payload_hash: str | None = None,
    policy_version: str | None = None,
    rule_version: str | None = None,
) -> list[AuditListItem]:
    rows = (
        _filtered_audit_query(
            db,
            workspace_id=workspace_id,
            action=action,
            source=source,
            scenario=scenario,
            risk_min=risk_min,
            request_id=request_id,
            payload_hash=payload_hash,
            policy_version=policy_version,
            rule_version=rule_version,
        )
        .order_by(desc(AuditSession.created_at))
        .limit(limit)
        .all()
    )
    session_ids = [row.session_id for row in rows]
    finding_counts: dict[str, int] = {}
    if session_ids:
        finding_counts = {
            session_id: count
            for session_id, count in db.query(FindingRecord.session_id, func.count(FindingRecord.id))
            .filter(FindingRecord.session_id.in_(session_ids))
            .group_by(FindingRecord.session_id)
            .all()
        }
    items: list[AuditListItem] = []
    for row in rows:
        items.append(
            AuditListItem(
                session_id=row.session_id,
                workspace_id=row.workspace_id,
                scenario=row.scenario,
                source=row.source,  # type: ignore[arg-type]
                risk_score=row.risk_score,
                action=row.action,  # type: ignore[arg-type]
                finding_count=finding_counts.get(row.session_id, 0),
                request_id=row.request_id,
                payload_hash=row.payload_hash,
                policy_version=row.policy_version,
                rule_version=row.rule_version,
                created_at=row.created_at.isoformat(),
            )
        )
    return items


def search_audits(
    db: Session,
    limit: int = 50,
    cursor: str | None = None,
    workspace_id: str | None = None,
    action: Action | None = None,
    source: SourceLabel | None = None,
    scenario: str | None = None,
    risk_min: int | None = None,
    risk_max: int | None = None,
    request_id: str | None = None,
    payload_hash: str | None = None,
    policy_version: str | None = None,
    rule_version: str | None = None,
    created_from: str | None = None,
    created_to: str | None = None,
    finding_type: str | None = None,
    tool: str | None = None,
    tool_allowed: bool | None = None,
) -> dict[str, Any]:
    query = _filtered_audit_query(
        db,
        workspace_id=workspace_id,
        action=action,
        source=source,
        scenario=scenario,
        risk_min=risk_min,
        risk_max=risk_max,
        request_id=request_id,
        payload_hash=payload_hash,
        policy_version=policy_version,
        rule_version=rule_version,
        created_from=created_from,
        created_to=created_to,
        finding_type=finding_type,
        tool=tool,
        tool_allowed=tool_allowed,
    )
    if cursor:
        cursor_created_at, cursor_id = _decode_cursor(cursor)
        query = query.filter(
            or_(
                AuditSession.created_at < cursor_created_at,
                and_(AuditSession.created_at == cursor_created_at, AuditSession.id < cursor_id),
            )
        )
    rows = query.order_by(desc(AuditSession.created_at), desc(AuditSession.id)).limit(limit + 1).all()
    page_rows = rows[:limit]
    has_more = len(rows) > limit
    session_ids = [row.session_id for row in page_rows]
    finding_counts: dict[str, int] = {}
    if session_ids:
        finding_counts = {
            session_id: count
            for session_id, count in db.query(FindingRecord.session_id, func.count(FindingRecord.id))
            .filter(FindingRecord.session_id.in_(session_ids))
            .group_by(FindingRecord.session_id)
            .all()
        }
    items = [
        AuditListItem(
            session_id=row.session_id,
            workspace_id=row.workspace_id,
            scenario=row.scenario,
            source=row.source,  # type: ignore[arg-type]
            risk_score=row.risk_score,
            action=row.action,  # type: ignore[arg-type]
            finding_count=finding_counts.get(row.session_id, 0),
            request_id=row.request_id,
            payload_hash=row.payload_hash,
            policy_version=row.policy_version,
            rule_version=row.rule_version,
            created_at=row.created_at.isoformat(),
        )
        for row in page_rows
    ]
    return {
        "schema_version": "guardflow.audit.search.v1",
        "items": [json.loads(item.model_dump_json()) for item in items],
        "page": {
            "limit": limit,
            "next_cursor": _encode_cursor(page_rows[-1]) if has_more and page_rows else "",
            "has_more": has_more,
        },
        "filters": {
            "workspace_id": workspace_id or "",
            "action": action,
            "source": source,
            "scenario": scenario,
            "risk_min": risk_min,
            "risk_max": risk_max,
            "request_id": request_id,
            "payload_hash": payload_hash,
            "policy_version": policy_version,
            "rule_version": rule_version,
            "created_from": created_from,
            "created_to": created_to,
            "finding_type": finding_type,
            "tool": tool,
            "tool_allowed": tool_allowed,
        },
    }


def get_audit_detail(db: Session, session_id: str, workspace_id: str | None = None) -> AnalyzeResponse | None:
    query = db.query(AuditSession).filter(AuditSession.session_id == session_id)
    if workspace_id:
        query = query.filter(AuditSession.workspace_id == workspace_id)
    row = query.first()
    if not row:
        return None
    summary = _redact_summary_payload(json.loads(row.summary_json))
    summary.setdefault("workspace_id", row.workspace_id or settings.default_workspace_id)
    return AnalyzeResponse.model_validate(summary)


def audit_stats(
    db: Session,
    workspace_id: str | None = None,
    action: Action | None = None,
    source: SourceLabel | None = None,
    scenario: str | None = None,
    risk_min: int | None = None,
    request_id: str | None = None,
    payload_hash: str | None = None,
    policy_version: str | None = None,
    rule_version: str | None = None,
) -> dict[str, Any]:
    audit_query = _filtered_audit_query(
        db,
        workspace_id=workspace_id,
        action=action,
        source=source,
        scenario=scenario,
        risk_min=risk_min,
        request_id=request_id,
        payload_hash=payload_hash,
        policy_version=policy_version,
        rule_version=rule_version,
    )
    audit_rows = audit_query.all()
    session_ids = [row.session_id for row in audit_rows]
    finding_rows = []
    if session_ids:
        finding_rows = (
            db.query(FindingRecord.finding_type, func.count(FindingRecord.id))
            .filter(FindingRecord.session_id.in_(session_ids))
            .group_by(FindingRecord.finding_type)
            .all()
        )
    action_counts = dict(Counter(row.action for row in audit_rows))
    source_counts = dict(Counter(row.source for row in audit_rows))
    finding_type_counts = {finding_type: count for finding_type, count in finding_rows}
    return {
        "workspace_id": workspace_id or settings.default_workspace_id,
        "total_sessions": len(audit_rows),
        "action_counts": action_counts,
        "source_counts": source_counts,
        "finding_type_counts": finding_type_counts,
        "total": len(audit_rows),
        "by_action": action_counts,
        "by_source": source_counts,
        "by_finding_type": finding_type_counts,
        "risk": {
            "max": max((row.risk_score for row in audit_rows), default=0),
            "average": round(sum(row.risk_score for row in audit_rows) / len(audit_rows), 2) if audit_rows else 0,
        },
    }


def export_audits(
    db: Session,
    limit: int = 100,
    workspace_id: str | None = None,
    action: Action | None = None,
    source: SourceLabel | None = None,
    scenario: str | None = None,
    risk_min: int | None = None,
    request_id: str | None = None,
    payload_hash: str | None = None,
    policy_version: str | None = None,
    rule_version: str | None = None,
) -> dict[str, Any]:
    rows = (
        _filtered_audit_query(
            db,
            workspace_id=workspace_id,
            action=action,
            source=source,
            scenario=scenario,
            risk_min=risk_min,
            request_id=request_id,
            payload_hash=payload_hash,
            policy_version=policy_version,
            rule_version=rule_version,
        )
        .order_by(desc(AuditSession.created_at))
        .limit(limit)
        .all()
    )
    audits = []
    for row in rows:
        summary = _redact_summary_payload(json.loads(row.summary_json))
        summary["workspace_id"] = row.workspace_id
        summary.setdefault("stats", {})
        summary["stats"].update(
            {
                "payload_hash": row.payload_hash,
                "request_id": row.request_id,
                "workspace_id": row.workspace_id,
                "policy_version": row.policy_version,
                "rule_version": row.rule_version,
                "stored_privacy": "redacted" if not settings.audit_persist_raw else "raw-enabled",
            }
        )
        audits.append(summary)
    return {
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "count": len(audits),
        "limit": limit,
        "audits": audits,
        "sessions": audits,
    }


def delete_audit_session(db: Session, session_id: str) -> bool:
    row = db.query(AuditSession).filter(AuditSession.session_id == session_id).first()
    if not row:
        return False
    for model in (FindingRecord, FlowNodeRecord, FlowEdgeRecord, ToolCallRecord):
        db.query(model).filter(model.session_id == session_id).delete(synchronize_session=False)
    db.delete(row)
    db.commit()
    return True


def run_retention_cleanup(
    db: Session,
    days: int | None = None,
    dry_run: bool = False,
    workspace_id: str | None = None,
) -> dict[str, Any]:
    retention_days = days or settings.audit_retention_days
    cutoff = datetime.now(timezone.utc) - timedelta(days=retention_days)
    query = db.query(AuditSession).filter(AuditSession.created_at < cutoff)
    if workspace_id:
        query = query.filter(AuditSession.workspace_id == workspace_id)
    rows = query.all()
    session_ids = [row.session_id for row in rows]
    if not dry_run and session_ids:
        for model in (FindingRecord, FlowNodeRecord, FlowEdgeRecord, ToolCallRecord):
            db.query(model).filter(model.session_id.in_(session_ids)).delete(synchronize_session=False)
        db.query(AuditSession).filter(AuditSession.session_id.in_(session_ids)).delete(synchronize_session=False)
        db.commit()
    return {
        "retention_days": retention_days,
        "workspace_id": workspace_id or "",
        "cutoff": cutoff.isoformat(),
        "matched": len(session_ids),
        "deleted": 0 if dry_run else len(session_ids),
        "dry_run": dry_run,
        "session_ids": session_ids[:50],
    }


def list_workspaces(db: Session) -> list[dict[str, Any]]:
    rows = (
        db.query(AuditSession.workspace_id, func.count(AuditSession.id), func.max(AuditSession.created_at))
        .group_by(AuditSession.workspace_id)
        .all()
    )
    result = []
    for workspace_id, count, last_seen in rows:
        result.append(
            {
                "workspace_id": workspace_id,
                "audit_count": count,
                "last_seen_at": last_seen.isoformat() if last_seen else "",
            }
        )
    return result
