from __future__ import annotations

import uuid
from collections.abc import Awaitable, Callable

from fastapi import Request
from fastapi.responses import JSONResponse, Response

from app.core.config import settings
from app.core.security import authenticate_request


PUBLIC_PATHS = {
    "/health",
    "/ready",
    "/openapi.json",
    "/docs",
    "/docs/oauth2-redirect",
    "/redoc",
    "/favicon.ico",
}


def _is_public_path(path: str) -> bool:
    return path.rstrip("/") in PUBLIC_PATHS


async def request_id_middleware(
    request: Request,
    call_next: Callable[[Request], Awaitable[Response]],
) -> Response:
    request_id = (request.headers.get("x-request-id") or "").strip()[:128] or uuid.uuid4().hex
    request.state.request_id = request_id
    response = await call_next(request)
    response.headers["X-Request-ID"] = request_id
    return response


async def security_headers_middleware(
    request: Request,
    call_next: Callable[[Request], Awaitable[Response]],
) -> Response:
    response = await call_next(request)
    response.headers.setdefault("X-Content-Type-Options", "nosniff")
    response.headers.setdefault("X-Frame-Options", "DENY")
    response.headers.setdefault("Referrer-Policy", "no-referrer")
    response.headers.setdefault("Permissions-Policy", "camera=(), microphone=(), geolocation=()")
    return response


async def api_token_middleware(
    request: Request,
    call_next: Callable[[Request], Awaitable[Response]],
) -> Response:
    if request.method == "OPTIONS" or _is_public_path(request.url.path):
        return await call_next(request)

    try:
        authenticate_request(request)
        return await call_next(request)
    except Exception as exc:
        status_code = getattr(exc, "status_code", 401)
        detail = getattr(exc, "detail", "GuardFlow API token required")

        return JSONResponse(
            status_code=status_code,
            content={"detail": detail},
            headers={"WWW-Authenticate": "Bearer"} if status_code == 401 else {},
        )


async def request_size_middleware(
    request: Request,
    call_next: Callable[[Request], Awaitable[Response]],
) -> Response:
    content_length = request.headers.get("content-length")
    if content_length:
        try:
            size = int(content_length)
        except ValueError:
            size = 0
        limit = settings.max_upload_bytes if request.url.path in {"/api/upload", "/api/detect"} else settings.max_request_bytes
        if size > limit and not _is_public_path(request.url.path):
            return JSONResponse(
                status_code=413,
                content={
                    "detail": "request body too large",
                    "max_bytes": limit,
                    "request_id": getattr(request.state, "request_id", ""),
                },
            )
    return await call_next(request)
