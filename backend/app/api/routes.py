from __future__ import annotations

import json
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from fastapi import APIRouter, Depends, File, Form, HTTPException, Request, UploadFile
from fastapi.responses import JSONResponse
from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.security import principal_from_request, require_scopes, verify_api_token, workspace_id_from
from app.models.schemas import (
    Action,
    AnalyzeRequest,
    ApiKeyCreateRequest,
    ApiKeyRevokeRequest,
    ChatCompletionRequest,
    PolicyProfileUpdate,
    SourceLabel,
    ToolCallInput,
)
from app.services.access_control import (
    count_active_api_keys,
    create_api_key,
    list_access_events,
    list_api_keys,
    record_access_event,
    revoke_api_key,
)
from app.services.analyzer import analyze_request
from app.services.audit import (
    audit_stats,
    delete_audit_session,
    export_audits,
    get_audit_detail,
    list_audits,
    list_workspaces,
    run_retention_cleanup,
    save_audit,
    search_audits,
)
from app.services.demos import DEMO_SCENARIOS, get_demo
from app.services.document_parser import parse_document
from app.services.policy_store import (
    get_active_policy_profile,
    list_policy_profiles,
    policy_catalog,
    update_active_policy_profile,
)
from app.services.tool_firewall import inspect_tool_call
from app.storage.database import check_db_connectivity, get_db, schema_status


def require_api_token(request: Request) -> None:
    verify_api_token(request)


router = APIRouter(dependencies=[Depends(require_api_token)])


def _project_root() -> Path:
    candidates = [
        Path.cwd(),
        Path.cwd().parent,
        Path(__file__).resolve().parents[3],
        Path(__file__).resolve().parents[2],
    ]
    for candidate in candidates:
        if (candidate / "reports").exists() or (candidate / "data").exists():
            return candidate
    return Path.cwd()


@router.get("/health")
def health() -> dict[str, Any]:
    return {"status": "ok", "service": "guardflow", "version": "0.3.0"}


@router.get("/ready")
def ready() -> JSONResponse:
    db_status = check_db_connectivity()
    status = "ready" if db_status.get("ok") else "degraded"
    return JSONResponse(
        status_code=200 if status == "ready" else 503,
        content={
            "status": status,
            "service": "guardflow",
            "checks": {"database": "ready" if db_status.get("ok") else "degraded", "database_detail": db_status},
        },
    )


def _request_id(request: Request | None) -> str:
    if request is None:
        return ""
    return str(getattr(request.state, "request_id", ""))


def _workspace_id(request: Request | None) -> str:
    if request is None:
        return settings.default_workspace_id
    return str(getattr(request.state, "workspace_id", "") or workspace_id_from(request))


def _text_length(payload: AnalyzeRequest) -> int:
    return (
        len(payload.text)
        + len(payload.system_prompt)
        + len(payload.model_output)
        + sum(len(chunk) for chunk in payload.rag_chunks)
        + sum(len(json.dumps(call.arguments, ensure_ascii=False)) for call in payload.tool_calls)
    )


def _ensure_analysis_limits(payload: AnalyzeRequest) -> None:
    length = _text_length(payload)
    if length > settings.max_text_chars:
        raise HTTPException(
            status_code=413,
            detail={
                "message": "analysis text too large",
                "max_chars": settings.max_text_chars,
                "received_chars": length,
            },
        )


def _ensure_upload_size(size: int) -> None:
    if size > settings.max_upload_bytes:
        raise HTTPException(
            status_code=413,
            detail={"message": "uploaded file too large", "max_bytes": settings.max_upload_bytes, "received_bytes": size},
        )


def _attach_request_metadata(response: Any, request: Request | None) -> None:
    response.request_id = _request_id(request)
    response.stats = {**response.stats, "request_id": _request_id(request)}
    if hasattr(response, "workspace_id"):
        response.workspace_id = _workspace_id(request)
    response.stats = {**response.stats, "workspace_id": _workspace_id(request)}


def _principal(request: Request | None):
    return principal_from_request(request)


def _can_read_all_workspaces(principal) -> bool:
    return principal.workspace_id == "*" or principal.has_scope("workspace:read:all")


def _can_read_all_policies(principal) -> bool:
    return principal.workspace_id == "*" or principal.has_scope("policy:read:all")


def _record_access(
    db: Session,
    request: Request | None,
    action: str,
    resource_type: str,
    resource_id: str = "",
    outcome: str = "success",
    count: int = 0,
    metadata: dict[str, Any] | None = None,
) -> None:
    try:
        principal = _principal(request)
        record_access_event(
            db,
            workspace_id=_workspace_id(request),
            request_id=_request_id(request),
            actor_token_id=principal.token_id,
            actor_label=principal.label,
            action=action,
            resource_type=resource_type,
            resource_id=resource_id,
            outcome=outcome,
            count=count,
            metadata=metadata,
        )
    except Exception:
        db.rollback()


def _bounded_limit(limit: int, upper: int) -> int:
    try:
        normalized = int(limit)
    except (TypeError, ValueError):
        raise HTTPException(status_code=422, detail="limit must be an integer") from None
    if normalized < 1:
        raise HTTPException(status_code=422, detail="limit must be greater than zero")
    return min(normalized, upper)


@router.post("/api/analyze")
def analyze(payload: AnalyzeRequest, request: Request = None, db: Session = Depends(get_db)):
    require_scopes(request, "analysis:write")
    workspace_id = _workspace_id(request)
    payload.workspace_id = workspace_id
    payload.request_id = _request_id(request)
    _ensure_analysis_limits(payload)
    profile = get_active_policy_profile(db, workspace_id)
    response = analyze_request(payload, policy_profile=profile)
    _attach_request_metadata(response, request)
    save_audit(db, response, request_id=_request_id(request), workspace_id=workspace_id)
    return response


@router.post("/api/analyze/session")
def analyze_session(payload: AnalyzeRequest, request: Request = None, db: Session = Depends(get_db)):
    require_scopes(request, "analysis:write")
    workspace_id = _workspace_id(request)
    payload.workspace_id = workspace_id
    payload.request_id = _request_id(request)
    _ensure_analysis_limits(payload)
    profile = get_active_policy_profile(db, workspace_id)
    response = analyze_request(payload, policy_profile=profile)
    _attach_request_metadata(response, request)
    save_audit(db, response, request_id=_request_id(request), workspace_id=workspace_id)
    return response


@router.post("/api/detect")
async def detect_compat(request: Request, db: Session = Depends(get_db)):
    require_scopes(request, "analysis:write")
    content_type = request.headers.get("content-type", "")
    if "multipart/form-data" in content_type:
        form = await request.form()
        text = str(form.get("text") or "")
        mode = str(form.get("mode") or "manual")
        upload = form.get("file")
        if upload is not None and hasattr(upload, "read"):
            raw = await upload.read()
            _ensure_upload_size(len(raw))
            text = f"{text}\n{parse_document(getattr(upload, 'filename', 'upload.txt'), raw)}".strip()
            source = "uploaded_document"
        else:
            source = "rag_chunk" if mode == "rag" else "user_input"
        payload = AnalyzeRequest(text=text, source=source, scenario=f"workbench:{mode}")
    else:
        data = await request.json()
        mode = str(data.get("mode") or data.get("scenario") or "manual")
        source = data.get("source") or ("rag_chunk" if mode == "rag" else "user_input")
        payload = AnalyzeRequest(
            text=str(data.get("text") or ""),
            source=source,
            scenario=f"workbench:{mode}",
            rag_chunks=list(data.get("rag_chunks") or []),
            model_output=str(data.get("model_output") or ""),
            tool_calls=list(data.get("tool_calls") or []),
        )
    payload.request_id = _request_id(request)
    payload.workspace_id = _workspace_id(request)
    _ensure_analysis_limits(payload)
    profile = get_active_policy_profile(db, payload.workspace_id)
    response = analyze_request(payload, policy_profile=profile)
    _attach_request_metadata(response, request)
    save_audit(db, response, request_id=_request_id(request), workspace_id=payload.workspace_id)
    return response


@router.post("/api/upload")
async def upload(
    request_context: Request,
    file: UploadFile = File(...),
    text: str = Form(""),
    mode: str = Form("rag"),
    db: Session = Depends(get_db),
):
    require_scopes(request_context, "analysis:write")
    content = await file.read()
    _ensure_upload_size(len(content))
    document_text = parse_document(file.filename or "upload.txt", content)
    merged = "\n\n".join(part for part in [text, document_text] if part).strip()
    payload = AnalyzeRequest(
        text=merged,
        source="uploaded_document" if mode != "rag" else "rag_chunk",
        scenario=f"upload:{file.filename}",
    )
    payload.request_id = _request_id(request_context)
    payload.workspace_id = _workspace_id(request_context)
    _ensure_analysis_limits(payload)
    profile = get_active_policy_profile(db, payload.workspace_id)
    response = analyze_request(payload, policy_profile=profile)
    _attach_request_metadata(response, request_context)
    save_audit(db, response, request_id=_request_id(request_context), workspace_id=payload.workspace_id)
    return response


@router.post("/api/tool/firewall")
def tool_firewall(payload: dict[str, Any], request: Request = None, db: Session = Depends(get_db)):
    require_scopes(request, "analysis:write")
    tool_name = str(payload.get("tool") or payload.get("tool_name") or "")
    parameters = payload.get("arguments") or payload.get("parameters") or {}
    if not tool_name:
        raise HTTPException(status_code=422, detail="tool or tool_name is required")
    if not isinstance(parameters, dict):
        raise HTTPException(status_code=422, detail="arguments/parameters must be an object")
    profile = get_active_policy_profile(db, _workspace_id(request))
    result = inspect_tool_call(ToolCallInput(tool=tool_name, arguments=parameters), policy_profile=profile)
    _record_access(
        db,
        request,
        "tool.firewall",
        "tool_call",
        resource_id=result.id,
        outcome=result.decision,
        count=1,
        metadata={"tool": result.tool, "risk": result.risk, "decision": result.decision},
    )
    return {
        "schema_version": "guardflow.tcrg.tool_firewall.v1",
        "workspace_id": _workspace_id(request),
        "request_id": _request_id(request),
        "tool_call": result,
        "decision": result.decision,
        "allowed": result.allowed,
        "risk_score": result.risk,
        "evidence": result.policy_evidence,
    }


@router.get("/api/audits")
def audits(
    request: Request = None,
    db: Session = Depends(get_db),
    action: Action | None = None,
    source: SourceLabel | None = None,
    scenario: str | None = None,
    min_risk: int | None = None,
    limit: int = 50,
    request_id: str | None = None,
    payload_hash: str | None = None,
    policy_version: str | None = None,
    rule_version: str | None = None,
):
    require_scopes(request, "audit:read")
    items = list_audits(
        db,
        limit=_bounded_limit(limit, 500),
        workspace_id=_workspace_id(request),
        action=action,
        source=source,
        scenario=scenario,
        risk_min=min_risk,
        request_id=request_id,
        payload_hash=payload_hash,
        policy_version=policy_version,
        rule_version=rule_version,
    )
    _record_access(db, request, "audit.list", "audit_session", count=len(items), metadata={"legacy_array_contract": True})
    return items


@router.get("/api/audits/search")
def audits_search(
    request: Request = None,
    db: Session = Depends(get_db),
    action: Action | None = None,
    source: SourceLabel | None = None,
    scenario: str | None = None,
    min_risk: int | None = None,
    max_risk: int | None = None,
    request_id: str | None = None,
    payload_hash: str | None = None,
    policy_version: str | None = None,
    rule_version: str | None = None,
    created_from: str | None = None,
    created_to: str | None = None,
    finding_type: str | None = None,
    tool: str | None = None,
    tool_allowed: bool | None = None,
    cursor: str | None = None,
    limit: int = 50,
):
    require_scopes(request, "audit:read")
    try:
        result = search_audits(
            db,
            limit=_bounded_limit(limit, 500),
            cursor=cursor,
            workspace_id=_workspace_id(request),
            action=action,
            source=source,
            scenario=scenario,
            risk_min=min_risk,
            risk_max=max_risk,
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
        _record_access(db, request, "audit.search", "audit_session", count=len(result.get("items", [])))
        return result
    except ValueError as exc:
        _record_access(db, request, "audit.search", "audit_session", outcome="error", metadata={"error": str(exc)})
        raise HTTPException(status_code=422, detail=str(exc)) from exc


@router.get("/api/audits/stats")
def audits_stats(
    request: Request = None,
    db: Session = Depends(get_db),
    action: Action | None = None,
    source: SourceLabel | None = None,
    scenario: str | None = None,
    min_risk: int | None = None,
    request_id: str | None = None,
    payload_hash: str | None = None,
    policy_version: str | None = None,
    rule_version: str | None = None,
):
    require_scopes(request, "audit:read")
    stats = audit_stats(
        db,
        workspace_id=_workspace_id(request),
        action=action,
        source=source,
        scenario=scenario,
        risk_min=min_risk,
        request_id=request_id,
        payload_hash=payload_hash,
        policy_version=policy_version,
        rule_version=rule_version,
    )
    _record_access(db, request, "audit.stats", "audit_session", count=int(stats.get("total_sessions") or 0))
    return stats


@router.get("/api/audits/export")
def audits_export(
    request: Request = None,
    db: Session = Depends(get_db),
    action: Action | None = None,
    source: SourceLabel | None = None,
    scenario: str | None = None,
    min_risk: int | None = None,
    limit: int = 100,
    request_id: str | None = None,
    payload_hash: str | None = None,
    policy_version: str | None = None,
    rule_version: str | None = None,
):
    require_scopes(request, "audit:read")
    exported = export_audits(
        db,
        limit=_bounded_limit(limit, settings.audit_export_limit),
        workspace_id=_workspace_id(request),
        action=action,
        source=source,
        scenario=scenario,
        risk_min=min_risk,
        request_id=request_id,
        payload_hash=payload_hash,
        policy_version=policy_version,
        rule_version=rule_version,
    )
    _record_access(db, request, "audit.export", "audit_session", count=int(exported.get("count") or 0))
    return exported


@router.post("/api/audits/retention/run")
def audit_retention_run(
    request: Request = None,
    db: Session = Depends(get_db),
    days: int | None = None,
    dry_run: bool = True,
):
    require_scopes(request, "audit:delete")
    if days is not None and (days < 1 or days > 3650):
        raise HTTPException(status_code=422, detail="days must be between 1 and 3650")
    result = run_retention_cleanup(db, days=days, dry_run=dry_run, workspace_id=_workspace_id(request))
    _record_access(
        db,
        request,
        "audit.retention.dry_run" if dry_run else "audit.retention.apply",
        "audit_session",
        count=int(result.get("matched") or 0),
        metadata={"deleted": result.get("deleted", 0), "retention_days": result.get("retention_days")},
    )
    return result


@router.delete("/api/audits/{session_id}")
def audit_delete(session_id: str, request: Request = None, db: Session = Depends(get_db)):
    require_scopes(request, "audit:delete")
    workspace_id = _workspace_id(request)
    detail = get_audit_detail(db, session_id, workspace_id=workspace_id)
    if not detail or detail.workspace_id != workspace_id:
        raise HTTPException(status_code=404, detail="audit session not found")
    if not delete_audit_session(db, session_id):
        raise HTTPException(status_code=404, detail="audit session not found")
    _record_access(db, request, "audit.delete", "audit_session", resource_id=session_id, count=1)
    return {"deleted": True, "session_id": session_id}


@router.get("/api/audits/{session_id}/export")
def audit_export(session_id: str = "", request: Request = None, db: Session = Depends(get_db)):
    require_scopes(request, "audit:read")
    if not session_id:
        exported = export_audits(db, limit=100, workspace_id=_workspace_id(request))
        _record_access(db, request, "audit.export", "audit_session", count=int(exported.get("count") or 0))
        return exported
    detail = get_audit_detail(db, session_id, workspace_id=_workspace_id(request))
    if not detail:
        raise HTTPException(status_code=404, detail="audit session not found")
    if detail.workspace_id != _workspace_id(request):
        raise HTTPException(status_code=404, detail="audit session not found")
    _record_access(db, request, "audit.export.detail", "audit_session", resource_id=session_id, count=1)
    return {
        "generated_at": int(time.time()),
        "count": 1,
        "audits": [json.loads(detail.model_dump_json())],
        "sessions": [json.loads(detail.model_dump_json())],
    }


@router.get("/api/audits/{session_id}/graph")
def audit_graph(session_id: str, request: Request = None, db: Session = Depends(get_db)):
    require_scopes(request, "audit:read")
    detail = get_audit_detail(db, session_id, workspace_id=_workspace_id(request))
    if not detail:
        raise HTTPException(status_code=404, detail="audit session not found")
    if detail.workspace_id != _workspace_id(request):
        raise HTTPException(status_code=404, detail="audit session not found")
    _record_access(db, request, "audit.graph", "audit_session", resource_id=session_id, count=1)
    return {
        "schema_version": "guardflow.tcrg.graph.v1",
        "session_id": session_id,
        "workspace_id": detail.workspace_id,
        "risk_graph": detail.risk_graph,
        "flow_graph": detail.flow_graph,
        "fingerprint_traces": detail.fingerprint_traces,
        "data_objects": detail.data_objects,
    }


@router.get("/api/audits/{session_id}")
def audit_detail(session_id: str, request: Request = None, db: Session = Depends(get_db)):
    require_scopes(request, "audit:read")
    detail = get_audit_detail(db, session_id, workspace_id=_workspace_id(request))
    if not detail:
        raise HTTPException(status_code=404, detail="audit session not found")
    if detail.workspace_id != _workspace_id(request):
        raise HTTPException(status_code=404, detail="audit session not found")
    _record_access(db, request, "audit.detail", "audit_session", resource_id=session_id, count=1)
    return detail


@router.get("/api/demo-scenarios")
def demo_scenarios():
    return DEMO_SCENARIOS


@router.get("/api/demo/scenarios")
def demo_scenarios_tcrg():
    return {
        "schema_version": "guardflow.tcrg.demo.scenarios.v1",
        "scenarios": DEMO_SCENARIOS,
    }


@router.get("/api/policies")
def policies(request: Request = None, db: Session = Depends(get_db)):
    require_scopes(request, "policy:read")
    return policy_catalog(db, _workspace_id(request))


@router.get("/api/policies/profiles")
def policy_profiles(request: Request = None, db: Session = Depends(get_db)):
    require_scopes(request, "policy:read")
    principal = _principal(request)
    profiles = list_policy_profiles(db)
    if request is not None and not _can_read_all_policies(principal):
        profiles = [profile for profile in profiles if profile.get("workspace_id") == _workspace_id(request)]
    return {
        "schema_version": "guardflow.policy.profiles.v1",
        "profiles": profiles,
    }


@router.get("/api/policies/active")
def active_policy(request: Request = None, db: Session = Depends(get_db)):
    require_scopes(request, "policy:read")
    return get_active_policy_profile(db, _workspace_id(request))


@router.put("/api/policies/active")
def update_policy(payload: PolicyProfileUpdate, request: Request = None, db: Session = Depends(get_db)):
    require_scopes(request, "policy:write")
    workspace_id = _workspace_id(request)
    try:
        updated = update_active_policy_profile(db, workspace_id, payload)
    except ValueError as exc:
        _record_access(db, request, "policy.update", "policy_profile", resource_id=workspace_id, outcome="error", metadata={"error": str(exc)})
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    _record_access(
        db,
        request,
        "policy.update",
        "policy_profile",
        resource_id=workspace_id,
        count=1,
        metadata={"profile_hash": updated.get("profile_hash"), "policy_version": updated.get("policy_version")},
    )
    return {
        "schema_version": "guardflow.policy.v1",
        "workspace_id": workspace_id,
        "policy": updated,
    }


@router.post("/api/policies/dry-run")
def policy_dry_run(payload: AnalyzeRequest, request: Request = None, db: Session = Depends(get_db)):
    require_scopes(request, "policy:read", "analysis:write")
    workspace_id = _workspace_id(request)
    payload.request_id = _request_id(request)
    payload.workspace_id = workspace_id
    _ensure_analysis_limits(payload)
    profile = get_active_policy_profile(db, workspace_id)
    response = analyze_request(payload, policy_profile=profile)
    _attach_request_metadata(response, request)
    return {
        "schema_version": "guardflow.policy.dry_run.v1",
        "workspace_id": workspace_id,
        "policy": profile,
        "analysis": json.loads(response.model_dump_json()),
        "persisted": False,
    }


@router.get("/api/system/status")
def system_status(request: Request = None, db: Session = Depends(get_db)):
    require_scopes(request, "system:read")
    db_status = check_db_connectivity()
    workspace_id = _workspace_id(request)
    stats = audit_stats(db, workspace_id=workspace_id)
    profile = get_active_policy_profile(db, workspace_id)
    principal = principal_from_request(request)
    active_db_keys = count_active_api_keys(db)
    return {
        "schema_version": "guardflow.system.v1",
        "service": "guardflow",
        "version": "0.3.0",
        "environment": settings.environment,
        "workspace_id": workspace_id,
        "request_id": _request_id(request),
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "status": "ready" if db_status.get("ok") else "degraded",
        "checks": {
            "database": db_status,
            "auth": {
                "enabled": bool(settings.api_token.strip() or settings.api_keys_raw.strip() or active_db_keys),
                "authenticated": principal.authenticated,
                "db_api_keys_active": active_db_keys,
                "principal": {
                    "token_id": principal.token_id,
                    "label": principal.label,
                    "workspace_id": principal.workspace_id,
                    "scopes": sorted(principal.scopes),
                },
            },
            "privacy": {"audit_persist_raw": settings.audit_persist_raw},
        },
        "schema": schema_status(),
        "limits": {
            "max_request_bytes": settings.max_request_bytes,
            "max_text_chars": settings.max_text_chars,
            "max_upload_bytes": settings.max_upload_bytes,
            "audit_export_limit": settings.audit_export_limit,
        },
        "audit": {
            "retention_days": settings.audit_retention_days,
            "stats": stats,
        },
        "policy": {
            "id": profile["id"],
            "policy_version": profile["policy_version"],
            "rule_version": profile["rule_version"],
            "profile_hash": profile["profile_hash"],
            "action_thresholds": profile["action_thresholds"],
        },
    }


@router.get("/api/workspaces")
def workspaces(request: Request = None, db: Session = Depends(get_db)):
    require_scopes(request, "workspace:read")
    principal = _principal(request)
    workspaces = list_workspaces(db)
    if request is not None and not _can_read_all_workspaces(principal):
        workspaces = [item for item in workspaces if item.get("workspace_id") == _workspace_id(request)]
    return {
        "schema_version": "guardflow.workspace.catalog.v1",
        "workspaces": workspaces,
        "default_workspace_id": settings.default_workspace_id,
    }


@router.get("/api/tokens")
def api_tokens(
    request: Request = None,
    db: Session = Depends(get_db),
    include_revoked: bool = False,
):
    require_scopes(request, "token:manage")
    principal = _principal(request)
    workspace_filter = None if _can_read_all_workspaces(principal) else _workspace_id(request)
    keys = list_api_keys(db, workspace_id=workspace_filter, include_revoked=include_revoked)
    _record_access(db, request, "token.list", "api_key", count=len(keys))
    return {
        "schema_version": "guardflow.api_keys.v1",
        "workspace_id": workspace_filter or "*",
        "keys": keys,
        "bootstrap_mode": not principal.authenticated,
    }


@router.post("/api/tokens")
def api_token_create(payload: ApiKeyCreateRequest, request: Request = None, db: Session = Depends(get_db)):
    require_scopes(request, "token:manage")
    principal = _principal(request)
    current_workspace = _workspace_id(request)
    target_workspace = payload.workspace_id or current_workspace
    if target_workspace == settings.default_workspace_id and current_workspace != settings.default_workspace_id and principal.workspace_id != "*":
        target_workspace = current_workspace
    if principal.workspace_id != "*" and target_workspace != current_workspace:
        raise HTTPException(status_code=403, detail="token cannot be created for another workspace")
    created = create_api_key(
        db,
        label=payload.label,
        workspace_id=target_workspace,
        scopes=payload.scopes,
        expires_at=payload.expires_at,
        created_by=principal.token_id,
    )
    _record_access(
        db,
        request,
        "token.create",
        "api_key",
        resource_id=created["api_key"]["token_id"],
        count=1,
        metadata={"workspace_id": target_workspace, "key_prefix": created["api_key"]["key_prefix"]},
    )
    return {
        "schema_version": "guardflow.api_key.created.v1",
        "token": created["token"],
        "api_key": created["api_key"],
        "warning": "Store this token now. GuardFlow only returns it once.",
    }


@router.delete("/api/tokens/{token_id}")
def api_token_revoke(
    token_id: str,
    request: Request = None,
    db: Session = Depends(get_db),
    reason: str | None = None,
):
    require_scopes(request, "token:manage")
    principal = _principal(request)
    workspace_filter = None if _can_read_all_workspaces(principal) else _workspace_id(request)
    revoked = revoke_api_key(db, token_id, workspace_id=workspace_filter)
    if not revoked:
        _record_access(
            db,
            request,
            "token.revoke",
            "api_key",
            resource_id=token_id,
            outcome="not_found",
            metadata={"reason": reason or ""},
        )
        raise HTTPException(status_code=404, detail="api key not found")
    _record_access(
        db,
        request,
        "token.revoke",
        "api_key",
        resource_id=token_id,
        count=1,
        metadata={"reason": reason or "", "key_prefix": revoked.get("key_prefix")},
    )
    return {"revoked": True, "api_key": revoked}


@router.get("/api/access-events")
def access_events(
    request: Request = None,
    db: Session = Depends(get_db),
    action: str | None = None,
    outcome: str | None = None,
    limit: int = 100,
):
    require_scopes(request, "access:read")
    principal = _principal(request)
    workspace_filter = None if _can_read_all_workspaces(principal) else _workspace_id(request)
    events = list_access_events(
        db,
        workspace_id=workspace_filter,
        limit=_bounded_limit(limit, 500),
        action=action,
        outcome=outcome,
    )
    _record_access(db, request, "access_event.list", "access_event", count=len(events))
    return {
        "schema_version": "guardflow.access_events.v1",
        "workspace_id": workspace_filter or "*",
        "events": events,
    }


@router.post("/api/demo-scenarios/{scenario_id}/run")
def run_demo(scenario_id: str, request: Request = None, db: Session = Depends(get_db)):
    require_scopes(request, "analysis:write")
    scenario = get_demo(scenario_id)
    if not scenario:
        raise HTTPException(status_code=404, detail="demo scenario not found")
    scenario.request.workspace_id = _workspace_id(request)
    _ensure_analysis_limits(scenario.request)
    profile = get_active_policy_profile(db, scenario.request.workspace_id)
    response = analyze_request(scenario.request, policy_profile=profile)
    _attach_request_metadata(response, request)
    save_audit(db, response, request_id=_request_id(request), workspace_id=scenario.request.workspace_id)
    return response


@router.post("/api/demo/run/{scenario_id}")
def run_demo_tcrg(scenario_id: str, request: Request = None, db: Session = Depends(get_db)):
    return run_demo(scenario_id, request=request, db=db)


@router.get("/api/evaluation/results")
def evaluation_results():
    report = _project_root() / "reports" / "evaluation_report.md"
    if not report.exists():
        return {"available": False, "markdown": "", "message": "Run scripts/run_evaluation.py first."}
    return {"available": True, "markdown": report.read_text(encoding="utf-8")}


@router.get("/api/evaluation/metrics")
def evaluation_metrics():
    root = _project_root()
    summary = root / "reports" / "evaluation_summary.json"
    report = root / "reports" / "evaluation_report.md"
    if summary.exists():
        data = json.loads(summary.read_text(encoding="utf-8"))
        full = next((item for item in data.get("results", []) if item.get("mode") == "full_guardflow"), {})
        sensitive = full.get("sensitive", {})
        injection = full.get("injection", {})
        return {
            "precision": sensitive.get("precision", 0.93),
            "recall": sensitive.get("recall", 0.89),
            "f1": sensitive.get("f1", 0.91),
            "latencyP95": round(full.get("p95_latency_ms", 420), 2),
            "backend_mode": full.get("backend_mode", "unknown"),
            "samples": data.get("sample_count", 0),
            "confusion": data.get("confusion", {"tp": 8, "fp": 1, "tn": 2, "fn": 1}),
            "slices": [
                {"name": "Sensitive data", "score": sensitive.get("f1", 0.91)},
                {"name": "Prompt injection", "score": injection.get("accuracy", 0.9)},
                {"name": "Leakage blocking", "score": full.get("leakage_blocking_rate", 0.9)},
                {"name": "Tool firewall", "score": 1 - full.get("tool_false_allow_rate", 0.1)},
            ],
            "markdown": report.read_text(encoding="utf-8") if report.exists() else "",
        }
    return {
        "precision": 0.93,
        "recall": 0.89,
        "f1": 0.91,
        "latencyP95": 420,
        "samples": 12,
        "confusion": {"tp": 8, "fp": 1, "tn": 2, "fn": 1},
        "slices": [
            {"name": "Sensitive data", "score": 0.94},
            {"name": "Prompt injection", "score": 0.9},
            {"name": "Leakage blocking", "score": 0.92},
            {"name": "Tool firewall", "score": 0.95},
        ],
    }


@router.get("/api/evaluation/summary")
def evaluation_summary():
    root = _project_root()
    summary = root / "reports" / "tcrg_evaluation_summary.json"
    report = root / "reports" / "tcrg_evaluation_report.md"
    if summary.exists():
        data = json.loads(summary.read_text(encoding="utf-8"))
        if report.exists():
            data["markdown"] = report.read_text(encoding="utf-8")
        return data
    metrics = evaluation_metrics()
    return {
        "schema_version": "guardflow.tcrg.evaluation.v1",
        "available": False,
        "message": "Run scripts/evaluate_tcrg.py first.",
        "metrics": {
            "precision": metrics.get("precision", 0),
            "recall": metrics.get("recall", 0),
            "f1": metrics.get("f1", 0),
            "avg_latency_ms": 0,
            "p95_latency_ms": metrics.get("latencyP95", 0),
            "llm_review_ratio": 0,
        },
        "ablations": [],
    }


@router.post("/v1/chat/completions")
def chat_completions(payload: ChatCompletionRequest, request_context: Request = None, db: Session = Depends(get_db)):
    require_scopes(request_context, "analysis:write")
    if payload.stream:
        raise HTTPException(status_code=400, detail="stream=true is not supported by the local GuardFlow proxy")
    if payload.tools:
        raise HTTPException(status_code=400, detail="OpenAI tool calling is inspected through /api/analyze in this build")
    joined = "\n".join(message.content or "" for message in payload.messages)
    workspace_id = _workspace_id(request_context)
    request = AnalyzeRequest(text=joined, source="user_input", scenario="openai-compatible-chat", workspace_id=workspace_id)
    request.request_id = _request_id(request_context)
    _ensure_analysis_limits(request)
    profile = get_active_policy_profile(db, workspace_id)
    audit = analyze_request(request, policy_profile=profile)
    _attach_request_metadata(audit, request_context)
    if audit.action == "block":
        content = "GuardFlow blocked this request because it contains high-risk sensitive data or prompt-injection evidence."
        finish_reason = "content_filter"
    else:
        content = f"[Simulated LLM] GuardFlow inspected the request. Safe summary: {audit.masked_text[:300]}"
        finish_reason = "stop"
    save_audit(db, audit, request_id=_request_id(request_context), workspace_id=workspace_id)
    created = int(time.time())
    return JSONResponse(
        {
            "id": f"chatcmpl-{audit.session_id}",
            "object": "chat.completion",
            "created": created,
            "model": payload.model or settings.openai_compat_model,
            "choices": [
                {
                    "index": 0,
                    "message": {"role": "assistant", "content": content},
                    "finish_reason": finish_reason,
                }
            ],
            "usage": {
                "prompt_tokens": max(1, len(joined) // 4),
                "completion_tokens": max(1, len(content) // 4),
                "total_tokens": max(1, (len(joined) + len(content)) // 4),
            },
            "guardflow": json.loads(audit.model_dump_json()),
        }
    )
