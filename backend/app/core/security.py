from __future__ import annotations

from dataclasses import dataclass
import json
import hmac
import re
import uuid
from collections.abc import Awaitable, Callable

from fastapi import HTTPException, Request
from starlette.middleware.base import BaseHTTPMiddleware
from starlette.responses import Response

from app.core.config import settings
from app.services.access_control import has_active_api_keys, lookup_api_token


PUBLIC_PATHS = {"/health", "/ready", "/docs", "/docs/oauth2-redirect", "/redoc", "/openapi.json", "/favicon.ico"}
WORKSPACE_HEADER = "X-GuardFlow-Workspace"
WORKSPACE_RE = re.compile(r"[^A-Za-z0-9_.:-]+")
ALL_SCOPES = frozenset(
    {
        "analysis:read",
        "analysis:write",
        "audit:read",
        "audit:write",
        "audit:delete",
        "policy:read",
        "policy:write",
        "system:read",
        "workspace:read",
        "token:manage",
        "access:read",
        "workspace:read:all",
        "policy:read:all",
    }
)


@dataclass(frozen=True)
class AuthPrincipal:
    token_id: str
    label: str
    workspace_id: str
    scopes: frozenset[str]
    authenticated: bool = True

    def has_scope(self, scope: str) -> bool:
        return "*" in self.scopes or scope in self.scopes


def _parse_scopes(raw: str) -> frozenset[str]:
    value = raw.strip()
    if not value or value == "*":
        return frozenset({"*"})
    return frozenset(scope.strip() for scope in value.split(",") if scope.strip())


def _parse_key_entry(entry: object, fallback_label: str = "GuardFlow API key") -> AuthPrincipal | None:
    if isinstance(entry, dict):
        token = str(entry.get("token") or entry.get("value") or "").strip()
        if not token:
            return None
        label = str(entry.get("label") or fallback_label).strip() or fallback_label
        workspace_id = str(entry.get("workspace_id") or entry.get("workspace") or settings.default_workspace_id).strip() or settings.default_workspace_id
        scopes_raw = entry.get("scopes")
        if isinstance(scopes_raw, list):
            scopes = frozenset(str(scope).strip() for scope in scopes_raw if str(scope).strip()) or frozenset({"*"})
        else:
            scopes = _parse_scopes(str(scopes_raw or "*"))
        token_id = str(entry.get("token_id") or entry.get("id") or label).strip() or label
        return AuthPrincipal(token_id=token_id, label=label, workspace_id=workspace_id, scopes=scopes, authenticated=True)
    if isinstance(entry, str):
        raw = entry.strip()
        if not raw:
            return None
        parts = [part.strip() for part in raw.split("|")]
        token = parts[0]
        label = parts[3] if len(parts) > 3 and parts[3] else fallback_label
        workspace_id = parts[1] if len(parts) > 1 and parts[1] else settings.default_workspace_id
        scopes = _parse_scopes(parts[2] if len(parts) > 2 else "*")
        return AuthPrincipal(token_id=label or token[:8], label=label or fallback_label, workspace_id=workspace_id, scopes=scopes, authenticated=True)
    return None


def configured_api_principals() -> list[tuple[str, AuthPrincipal]]:
    principals: list[tuple[str, AuthPrincipal]] = []
    raw_keys = settings.api_keys_raw.strip()
    if raw_keys:
        parsed: object = raw_keys
        if raw_keys.startswith("[") or raw_keys.startswith("{"):
            try:
                parsed = json.loads(raw_keys)
            except json.JSONDecodeError:
                parsed = raw_keys
        entries: list[object]
        if isinstance(parsed, list):
            entries = parsed
        elif isinstance(parsed, dict):
            entries = [parsed]
        else:
            entries = [item.strip() for item in re.split(r"[;\n]+", str(parsed)) if item.strip()]
        for entry in entries:
            principal = _parse_key_entry(entry)
            if principal is not None:
                token = ""
                if isinstance(entry, dict):
                    token = str(entry.get("token") or entry.get("value") or "").strip()
                else:
                    token = str(entry).strip().split("|", 1)[0]
                if token:
                    principals.append((token, principal))
    if settings.api_token.strip():
        principals.append(
            (
                settings.api_token.strip(),
                AuthPrincipal(
                    token_id="legacy-token",
                    label="Legacy GuardFlow token",
                    workspace_id="*",
                    scopes=frozenset({"*"}),
                    authenticated=True,
                ),
            )
        )
    return principals


def auth_is_configured() -> bool:
    return bool(configured_api_principals()) or has_active_api_keys()


def _anonymous_principal() -> AuthPrincipal:
    return AuthPrincipal(
        token_id="anonymous",
        label="Anonymous demo mode",
        workspace_id=settings.default_workspace_id,
        scopes=ALL_SCOPES | frozenset({"*"}),
        authenticated=False,
    )


def _get_presented_token(request: Request) -> str:
    bearer = request.headers.get("Authorization", "")
    token = request.headers.get("X-GuardFlow-Token", "") or request.headers.get("X-API-Token", "")
    if bearer.lower().startswith("bearer "):
        token = bearer.split(" ", 1)[1].strip()
    return token.strip()


def authenticate_request(request: Request) -> AuthPrincipal:
    if request.url.path.rstrip("/") in PUBLIC_PATHS:
        principal = _anonymous_principal()
        request.state.auth_principal = principal
        return principal

    principals = configured_api_principals()
    presented = _get_presented_token(request)

    db_principal = lookup_api_token(presented)
    if db_principal:
        principal = AuthPrincipal(
            token_id=str(db_principal.get("token_id") or "db-key"),
            label=str(db_principal.get("label") or "Database API key"),
            workspace_id=str(db_principal.get("workspace_id") or settings.default_workspace_id),
            scopes=frozenset(str(scope) for scope in db_principal.get("scopes", []) if str(scope)) or frozenset({"*"}),
            authenticated=True,
        )
        request_workspace = workspace_id_from(request)
        if principal.workspace_id != "*" and principal.workspace_id != request_workspace:
            raise HTTPException(status_code=403, detail="GuardFlow token is not allowed for this workspace")
        request.state.auth_principal = principal
        return principal

    if not principals and not has_active_api_keys():
        if presented:
            raise HTTPException(status_code=401, detail="GuardFlow API token required")
        principal = _anonymous_principal()
        request.state.auth_principal = principal
        return principal

    if not presented:
        raise HTTPException(status_code=401, detail="GuardFlow API token required")

    for token, principal in principals:
        if hmac.compare_digest(token, presented):
            request_workspace = workspace_id_from(request)
            if principal.workspace_id != "*" and principal.workspace_id != request_workspace:
                raise HTTPException(status_code=403, detail="GuardFlow token is not allowed for this workspace")
            request.state.auth_principal = principal
            return principal

    raise HTTPException(status_code=401, detail="GuardFlow API token required")


def principal_from_request(request: Request | None) -> AuthPrincipal:
    if request is None:
        return _anonymous_principal()
    principal = getattr(request.state, "auth_principal", None)
    if isinstance(principal, AuthPrincipal):
        return principal
    try:
        return authenticate_request(request)
    except HTTPException:
        raise
    except Exception:
        return _anonymous_principal()


def require_scopes(request: Request | None, *scopes: str) -> AuthPrincipal:
    principal = principal_from_request(request)
    if request is None:
        return principal
    if not scopes:
        return principal
    if not auth_is_configured():
        return principal
    if principal.authenticated and (principal.scopes == frozenset({"*"}) or all(principal.has_scope(scope) for scope in scopes)):
        return principal
    missing = [scope for scope in scopes if not principal.has_scope(scope)]
    raise HTTPException(
        status_code=403,
        detail={
            "message": "GuardFlow token lacks required scope",
            "required_scopes": list(scopes),
            "missing_scopes": missing,
            "workspace_id": principal.workspace_id,
        },
    )


def request_id_from(request: Request) -> str:
    value = request.headers.get("X-Request-ID", "").strip()
    return value[:96] if value else uuid.uuid4().hex


def workspace_id_from(request: Request | None) -> str:
    raw = ""
    if request is not None:
        raw = str(getattr(request.state, "workspace_id", "") or request.headers.get(WORKSPACE_HEADER, "")).strip()
    normalized = WORKSPACE_RE.sub("-", raw).strip("-._:")[:96]
    return normalized or settings.default_workspace_id


def verify_api_token(request: Request) -> None:
    authenticate_request(request)


class RequestContextMiddleware(BaseHTTPMiddleware):
    async def dispatch(self, request: Request, call_next: Callable[[Request], Awaitable[Response]]) -> Response:
        request_id = request_id_from(request)
        workspace_id = workspace_id_from(request)
        request.state.request_id = request_id
        request.state.workspace_id = workspace_id
        response = await call_next(request)
        response.headers["X-Request-ID"] = request_id
        response.headers["X-GuardFlow-Workspace"] = workspace_id
        response.headers["X-Content-Type-Options"] = "nosniff"
        response.headers["X-Frame-Options"] = "DENY"
        response.headers["Referrer-Policy"] = "no-referrer"
        response.headers["Permissions-Policy"] = "geolocation=(), microphone=(), camera=()"
        return response
