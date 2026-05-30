from __future__ import annotations

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from starlette.middleware.trustedhost import TrustedHostMiddleware

from app.api.routes import router
from app.core.config import settings
from app.core.security import RequestContextMiddleware
from app.core.middleware import (
    api_token_middleware,
    request_id_middleware,
    request_size_middleware,
    security_headers_middleware,
)
from app.storage.database import init_db


def create_app() -> FastAPI:
    app = FastAPI(
        title="GuardFlow API",
        description="Runtime security gateway for RAG and Agent LLM applications.",
        version="0.3.0",
    )
    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origins,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )
    if settings.trusted_hosts:
        app.add_middleware(TrustedHostMiddleware, allowed_hosts=settings.trusted_hosts)
    app.add_middleware(RequestContextMiddleware)
    app.middleware("http")(api_token_middleware)
    app.middleware("http")(request_size_middleware)
    app.middleware("http")(security_headers_middleware)
    app.middleware("http")(request_id_middleware)
    app.include_router(router)

    @app.on_event("startup")
    def _startup() -> None:
        init_db()

    return app


app = create_app()
