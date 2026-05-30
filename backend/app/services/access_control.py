from __future__ import annotations

from datetime import datetime, timezone
import hashlib
import json
import secrets
import uuid
from typing import Any

from sqlalchemy import desc
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

from app.core.config import settings
from app.storage.database import AccessEventRecord, ApiKeyRecord, SessionLocal


DEFAULT_TOKEN_SCOPES = [
    "analysis:write",
    "audit:read",
    "audit:delete",
    "policy:read",
    "policy:write",
    "system:read",
    "workspace:read",
    "token:manage",
    "access:read",
]
TOKEN_PREFIX = "gfk"


def hash_api_token(token: str) -> str:
    return hashlib.sha256(token.encode("utf-8")).hexdigest()


def _now() -> datetime:
    return datetime.now(timezone.utc)


def _coerce_datetime(value: Any) -> datetime | None:
    if not value:
        return None
    if isinstance(value, datetime):
        return value if value.tzinfo else value.replace(tzinfo=timezone.utc)
    if isinstance(value, str):
        try:
            parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
        except ValueError:
            return None
        return parsed if parsed.tzinfo else parsed.replace(tzinfo=timezone.utc)
    return None


def _public_key(row: ApiKeyRecord) -> dict[str, Any]:
    try:
        scopes = json.loads(row.scopes_json or "[]")
    except json.JSONDecodeError:
        scopes = []
    return {
        "token_id": row.token_id,
        "key_prefix": row.key_prefix,
        "label": row.label,
        "workspace_id": row.workspace_id,
        "scopes": scopes,
        "status": row.status,
        "created_by": row.created_by,
        "created_at": row.created_at.isoformat() if row.created_at else "",
        "expires_at": row.expires_at.isoformat() if row.expires_at else "",
        "last_used_at": row.last_used_at.isoformat() if row.last_used_at else "",
        "revoked_at": row.revoked_at.isoformat() if row.revoked_at else "",
    }


def _normalize_scopes(raw: Any) -> list[str]:
    if raw in (None, "", "*"):
        return ["*"] if raw == "*" else list(DEFAULT_TOKEN_SCOPES)
    if isinstance(raw, str):
        scopes = [item.strip() for item in raw.split(",") if item.strip()]
    elif isinstance(raw, list):
        scopes = [str(item).strip() for item in raw if str(item).strip()]
    else:
        scopes = []
    return scopes or list(DEFAULT_TOKEN_SCOPES)


def create_api_key(
    db: Session,
    label: str,
    workspace_id: str,
    scopes: Any = None,
    expires_at: Any = None,
    created_by: str = "",
) -> dict[str, Any]:
    normalized_workspace = workspace_id or settings.default_workspace_id
    token = f"{TOKEN_PREFIX}_{secrets.token_urlsafe(32)}"
    row = ApiKeyRecord(
        token_id=f"key_{uuid.uuid4().hex[:16]}",
        key_hash=hash_api_token(token),
        key_prefix=token[:12],
        label=(label or "GuardFlow API key")[:120],
        workspace_id=normalized_workspace,
        scopes_json=json.dumps(_normalize_scopes(scopes), ensure_ascii=False),
        status="active",
        expires_at=_coerce_datetime(expires_at),
        created_by=created_by[:120],
    )
    db.add(row)
    db.commit()
    db.refresh(row)
    return {"token": token, "api_key": _public_key(row)}


def list_api_keys(db: Session, workspace_id: str | None = None, include_revoked: bool = False) -> list[dict[str, Any]]:
    query = db.query(ApiKeyRecord)
    if workspace_id:
        query = query.filter(ApiKeyRecord.workspace_id == workspace_id)
    if not include_revoked:
        query = query.filter(ApiKeyRecord.status != "revoked")
    rows = query.order_by(desc(ApiKeyRecord.created_at), desc(ApiKeyRecord.id)).all()
    return [_public_key(row) for row in rows]


def revoke_api_key(db: Session, token_id: str, workspace_id: str | None = None) -> dict[str, Any] | None:
    query = db.query(ApiKeyRecord).filter(ApiKeyRecord.token_id == token_id)
    if workspace_id:
        query = query.filter(ApiKeyRecord.workspace_id == workspace_id)
    row = query.first()
    if not row:
        return None
    row.status = "revoked"
    row.revoked_at = _now()
    db.commit()
    db.refresh(row)
    return _public_key(row)


def lookup_api_token(token: str) -> dict[str, Any] | None:
    if not token:
        return None
    try:
        with SessionLocal() as db:
            row = db.query(ApiKeyRecord).filter(ApiKeyRecord.key_hash == hash_api_token(token)).first()
            if not row or row.status != "active":
                return None
            now = _now()
            if row.expires_at:
                expires_at = row.expires_at if row.expires_at.tzinfo else row.expires_at.replace(tzinfo=timezone.utc)
                if expires_at <= now:
                    row.status = "expired"
                    db.commit()
                    return None
            row.last_used_at = now
            db.commit()
            try:
                scopes = json.loads(row.scopes_json or "[]")
            except json.JSONDecodeError:
                scopes = []
            return {
                "token_id": row.token_id,
                "label": row.label,
                "workspace_id": row.workspace_id,
                "scopes": scopes or DEFAULT_TOKEN_SCOPES,
            }
    except SQLAlchemyError:
        return None


def count_active_api_keys(db: Session) -> int:
    return db.query(ApiKeyRecord).filter(ApiKeyRecord.status == "active").count()


def has_active_api_keys() -> bool:
    try:
        with SessionLocal() as db:
            return count_active_api_keys(db) > 0
    except SQLAlchemyError:
        return False


def record_access_event(
    db: Session,
    *,
    workspace_id: str,
    request_id: str = "",
    actor_token_id: str = "anonymous",
    actor_label: str = "",
    action: str,
    resource_type: str,
    resource_id: str = "",
    outcome: str = "success",
    count: int = 0,
    metadata: dict[str, Any] | None = None,
) -> dict[str, Any]:
    row = AccessEventRecord(
        event_id=f"evt_{uuid.uuid4().hex}",
        workspace_id=workspace_id or settings.default_workspace_id,
        request_id=request_id[:128],
        actor_token_id=(actor_token_id or "anonymous")[:96],
        actor_label=(actor_label or "")[:160],
        action=action[:80],
        resource_type=resource_type[:80],
        resource_id=resource_id[:128],
        outcome=outcome[:24],
        count=max(0, int(count or 0)),
        metadata_json=json.dumps(metadata or {}, ensure_ascii=False, sort_keys=True),
    )
    db.add(row)
    db.commit()
    db.refresh(row)
    return _public_event(row)


def _public_event(row: AccessEventRecord) -> dict[str, Any]:
    try:
        metadata = json.loads(row.metadata_json or "{}")
    except json.JSONDecodeError:
        metadata = {}
    return {
        "event_id": row.event_id,
        "workspace_id": row.workspace_id,
        "request_id": row.request_id,
        "actor_token_id": row.actor_token_id,
        "actor_label": row.actor_label,
        "action": row.action,
        "resource_type": row.resource_type,
        "resource_id": row.resource_id,
        "outcome": row.outcome,
        "count": row.count,
        "metadata": metadata,
        "created_at": row.created_at.isoformat() if row.created_at else "",
    }


def list_access_events(
    db: Session,
    workspace_id: str | None = None,
    limit: int = 100,
    action: str | None = None,
    outcome: str | None = None,
) -> list[dict[str, Any]]:
    query = db.query(AccessEventRecord)
    if workspace_id:
        query = query.filter(AccessEventRecord.workspace_id == workspace_id)
    if action:
        query = query.filter(AccessEventRecord.action == action)
    if outcome:
        query = query.filter(AccessEventRecord.outcome == outcome)
    rows = query.order_by(desc(AccessEventRecord.created_at), desc(AccessEventRecord.id)).limit(limit).all()
    return [_public_event(row) for row in rows]
