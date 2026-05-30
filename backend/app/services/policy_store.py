from __future__ import annotations

import hashlib
import json
from datetime import datetime, timezone
from typing import Any

from sqlalchemy.orm import Session

from app.core.config import settings
from app.models.schemas import PolicyProfileUpdate
from app.services.policy import ACTION_THRESHOLDS, POLICY_VERSION, RULE_VERSION, SOURCE_EXPOSURE
from app.services.tool_firewall import SIMULATED_TOOLS
from app.storage.database import PolicyProfileRecord


def _base_profile(workspace_id: str) -> dict[str, Any]:
    return {
        "schema_version": "guardflow.policy.v1",
        "workspace_id": workspace_id,
        "id": f"{workspace_id}-runtime-policy",
        "name": "Default Runtime Guardrail",
        "status": "active",
        "policy_version": POLICY_VERSION,
        "rule_version": RULE_VERSION,
        "updated_at": datetime.now(timezone.utc).isoformat(),
        "action_thresholds": ACTION_THRESHOLDS.copy(),
        "source_exposure": SOURCE_EXPOSURE.copy(),
        "scoring_model": "risk = sensitivity x exposure + injection intent + tool danger",
        "sensitive_controls": {
            "mask_before_persist": not settings.audit_persist_raw,
            "payload_hash": True,
            "raw_persistence_enabled": settings.audit_persist_raw,
        },
        "tool_firewall": {
            "mode": "simulate-and-block",
            "simulated_tools": sorted(SIMULATED_TOOLS),
            "safe_egress_domains": settings.safe_egress_domains,
            "shell_command_execution": "disabled",
        },
        "retention": {
            "days": settings.audit_retention_days,
            "export_limit": settings.audit_export_limit,
        },
    }


def _normalize_profile(profile: dict[str, Any]) -> dict[str, Any]:
    action_thresholds = profile.get("action_thresholds") or {}
    if not isinstance(action_thresholds, dict):
        action_thresholds = {}
    source_exposure = profile.get("source_exposure") or {}
    if not isinstance(source_exposure, dict):
        source_exposure = {}
    tool_firewall = profile.get("tool_firewall") or {}
    if not isinstance(tool_firewall, dict):
        tool_firewall = {}
    retention = profile.get("retention") or {}
    if not isinstance(retention, dict):
        retention = {}
    sensitive_controls = profile.get("sensitive_controls") or {}
    if not isinstance(sensitive_controls, dict):
        sensitive_controls = {}

    normalized = {
        **profile,
        "action_thresholds": {
            "confirm": int(action_thresholds.get("confirm", ACTION_THRESHOLDS["confirm"])),
            "mask": int(action_thresholds.get("mask", ACTION_THRESHOLDS["mask"])),
            "block": int(action_thresholds.get("block", ACTION_THRESHOLDS["block"])),
        },
        "source_exposure": {
            **SOURCE_EXPOSURE,
            **{str(key): int(value) for key, value in source_exposure.items() if str(key) in SOURCE_EXPOSURE},
        },
        "tool_firewall": {
            "mode": str(tool_firewall.get("mode", "simulate-and-block")),
            "simulated_tools": list(tool_firewall.get("simulated_tools") or sorted(SIMULATED_TOOLS)),
            "safe_egress_domains": [str(item).lower() for item in (tool_firewall.get("safe_egress_domains") or settings.safe_egress_domains)],
            "shell_command_execution": str(tool_firewall.get("shell_command_execution", "disabled")),
        },
        "retention": {
            "days": int(retention.get("days", settings.audit_retention_days)),
            "export_limit": int(retention.get("export_limit", settings.audit_export_limit)),
        },
        "sensitive_controls": {
            "mask_before_persist": bool(sensitive_controls.get("mask_before_persist", not settings.audit_persist_raw)),
            "payload_hash": bool(sensitive_controls.get("payload_hash", True)),
            "raw_persistence_enabled": bool(sensitive_controls.get("raw_persistence_enabled", settings.audit_persist_raw)),
        },
    }
    normalized["workspace_id"] = str(normalized.get("workspace_id") or settings.default_workspace_id)
    normalized["id"] = str(normalized.get("id") or f"{normalized['workspace_id']}-runtime-policy")
    normalized["name"] = str(normalized.get("name") or "Default Runtime Guardrail")
    normalized["status"] = str(normalized.get("status") or "active")
    normalized["policy_version"] = str(normalized.get("policy_version") or POLICY_VERSION)
    normalized["rule_version"] = str(normalized.get("rule_version") or RULE_VERSION)
    normalized["schema_version"] = str(normalized.get("schema_version") or "guardflow.policy.v1")
    normalized["scoring_model"] = str(normalized.get("scoring_model") or "risk = sensitivity x exposure + injection intent + tool danger")
    normalized["updated_at"] = str(normalized.get("updated_at") or datetime.now(timezone.utc).isoformat())
    normalized["profile_hash"] = hashlib.sha256(
        json.dumps(
            {key: value for key, value in normalized.items() if key not in {"profile_hash", "updated_at"}},
            ensure_ascii=False,
            sort_keys=True,
            default=str,
        ).encode("utf-8")
    ).hexdigest()[:16]
    return normalized


def _validate_profile(profile: dict[str, Any]) -> None:
    thresholds = profile.get("action_thresholds") or {}
    confirm = int(thresholds.get("confirm", ACTION_THRESHOLDS["confirm"]))
    mask = int(thresholds.get("mask", ACTION_THRESHOLDS["mask"]))
    block = int(thresholds.get("block", ACTION_THRESHOLDS["block"]))
    if not (0 <= confirm <= mask <= block <= 100):
        raise ValueError("policy thresholds must satisfy 0 <= confirm <= mask <= block <= 100")
    retention_days = int((profile.get("retention") or {}).get("days", settings.audit_retention_days))
    if retention_days < 1 or retention_days > 3650:
        raise ValueError("retention days must be between 1 and 3650")


def get_active_policy_profile(db: Session | None, workspace_id: str) -> dict[str, Any]:
    if db is None or not hasattr(db, "query"):
        return _normalize_profile(_base_profile(workspace_id))
    row = db.query(PolicyProfileRecord).filter(PolicyProfileRecord.workspace_id == workspace_id).first()
    if not row:
        profile = _normalize_profile(_base_profile(workspace_id))
        row = PolicyProfileRecord(workspace_id=workspace_id, profile_json=json.dumps(profile, ensure_ascii=False, sort_keys=True))
        db.add(row)
        db.commit()
        return profile
    try:
        profile = json.loads(row.profile_json)
    except json.JSONDecodeError:
        profile = _base_profile(workspace_id)
    return _normalize_profile(profile)


def update_active_policy_profile(db: Session, workspace_id: str, payload: PolicyProfileUpdate) -> dict[str, Any]:
    current = get_active_policy_profile(db, workspace_id)
    updates = payload.model_dump(exclude_none=True)
    if "action_thresholds" in updates:
        thresholds = {**current.get("action_thresholds", {}), **updates["action_thresholds"]}
        updates["action_thresholds"] = thresholds
    if "source_exposure" in updates:
        updates["source_exposure"] = {**current.get("source_exposure", {}), **updates["source_exposure"]}
    if "tool_firewall" in updates:
        updates["tool_firewall"] = {**current.get("tool_firewall", {}), **updates["tool_firewall"]}
    if "retention" in updates:
        updates["retention"] = {**current.get("retention", {}), **updates["retention"]}
    if "sensitive_controls" in updates:
        updates["sensitive_controls"] = {**current.get("sensitive_controls", {}), **updates["sensitive_controls"]}
    merged = _normalize_profile({**current, **updates, "workspace_id": workspace_id, "updated_at": datetime.now(timezone.utc).isoformat()})
    _validate_profile(merged)
    row = db.query(PolicyProfileRecord).filter(PolicyProfileRecord.workspace_id == workspace_id).first()
    if not row:
        row = PolicyProfileRecord(workspace_id=workspace_id, profile_json="")
        db.add(row)
    row.profile_json = json.dumps(merged, ensure_ascii=False, sort_keys=True)
    row.updated_at = datetime.now(timezone.utc)
    db.commit()
    return merged


def policy_catalog(db: Session | None, workspace_id: str) -> dict[str, Any]:
    active = get_active_policy_profile(db, workspace_id)
    return {
        "schema_version": "guardflow.policy.catalog.v1",
        "active_policy_id": active["id"],
        "workspace_id": workspace_id,
        "policies": [active],
    }


def list_policy_profiles(db: Session) -> list[dict[str, Any]]:
    rows = db.query(PolicyProfileRecord).order_by(PolicyProfileRecord.workspace_id.asc()).all()
    if not rows:
        return []
    profiles: list[dict[str, Any]] = []
    for row in rows:
        try:
            profile = json.loads(row.profile_json)
        except json.JSONDecodeError:
            profile = _base_profile(row.workspace_id)
        profiles.append(_normalize_profile(profile))
    return profiles
