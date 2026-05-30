from __future__ import annotations

from datetime import datetime, timezone
from typing import Iterator

from sqlalchemy import Boolean, DateTime, Integer, String, Text, create_engine, inspect, text
from sqlalchemy.orm import DeclarativeBase, Mapped, Session, mapped_column, sessionmaker

from app.core.config import settings


class Base(DeclarativeBase):
    pass


engine = create_engine(
    settings.database_url,
    connect_args={"check_same_thread": False} if settings.database_url.startswith("sqlite") else {},
)
SessionLocal = sessionmaker(bind=engine, autoflush=False, autocommit=False)


class AuditSession(Base):
    __tablename__ = "audit_sessions"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    session_id: Mapped[str] = mapped_column(String(64), unique=True, index=True)
    workspace_id: Mapped[str] = mapped_column(String(96), default="default", index=True)
    scenario: Mapped[str] = mapped_column(String(120), default="manual")
    source: Mapped[str] = mapped_column(String(40), default="user_input")
    request_id: Mapped[str] = mapped_column(String(128), default="")
    payload_hash: Mapped[str] = mapped_column(String(64), default="")
    policy_version: Mapped[str] = mapped_column(String(80), default="")
    rule_version: Mapped[str] = mapped_column(String(80), default="")
    original_text: Mapped[str] = mapped_column(Text, default="")
    masked_text: Mapped[str] = mapped_column(Text, default="")
    risk_score: Mapped[int] = mapped_column(Integer, default=0)
    action: Mapped[str] = mapped_column(String(20), default="allow")
    summary_json: Mapped[str] = mapped_column(Text, default="{}")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc))


class FindingRecord(Base):
    __tablename__ = "finding_records"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    session_id: Mapped[str] = mapped_column(String(64), index=True)
    finding_id: Mapped[str] = mapped_column(String(80))
    kind: Mapped[str] = mapped_column(String(30))
    finding_type: Mapped[str] = mapped_column(String(80))
    source: Mapped[str] = mapped_column(String(40))
    severity: Mapped[int] = mapped_column(Integer)
    confidence: Mapped[str] = mapped_column(String(20))
    snippet: Mapped[str] = mapped_column(Text)
    rule_id: Mapped[str] = mapped_column(String(80))
    message: Mapped[str] = mapped_column(Text)


class FlowNodeRecord(Base):
    __tablename__ = "flow_nodes"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    session_id: Mapped[str] = mapped_column(String(64), index=True)
    node_id: Mapped[str] = mapped_column(String(80))
    label: Mapped[str] = mapped_column(String(160))
    source: Mapped[str] = mapped_column(String(40))
    risk: Mapped[int] = mapped_column(Integer)
    finding_type: Mapped[str] = mapped_column(String(80), default="")


class FlowEdgeRecord(Base):
    __tablename__ = "flow_edges"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    session_id: Mapped[str] = mapped_column(String(64), index=True)
    edge_id: Mapped[str] = mapped_column(String(80))
    source_node: Mapped[str] = mapped_column(String(80))
    target_node: Mapped[str] = mapped_column(String(80))
    label: Mapped[str] = mapped_column(String(160))
    risk: Mapped[int] = mapped_column(Integer)
    fingerprint: Mapped[str] = mapped_column(String(80), default="")


class ToolCallRecord(Base):
    __tablename__ = "tool_calls"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    session_id: Mapped[str] = mapped_column(String(64), index=True)
    tool_call_id: Mapped[str] = mapped_column(String(80))
    tool: Mapped[str] = mapped_column(String(80))
    arguments_json: Mapped[str] = mapped_column(Text, default="{}")
    allowed: Mapped[bool] = mapped_column(Boolean, default=False)
    reason: Mapped[str] = mapped_column(Text, default="")
    risk: Mapped[int] = mapped_column(Integer, default=0)


class PolicyProfileRecord(Base):
    __tablename__ = "policy_profiles"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    workspace_id: Mapped[str] = mapped_column(String(96), unique=True, index=True)
    profile_json: Mapped[str] = mapped_column(Text, default="{}")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc))
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        onupdate=lambda: datetime.now(timezone.utc),
    )


class ApiKeyRecord(Base):
    __tablename__ = "api_keys"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    token_id: Mapped[str] = mapped_column(String(64), unique=True, index=True)
    key_hash: Mapped[str] = mapped_column(String(128), unique=True, index=True)
    key_prefix: Mapped[str] = mapped_column(String(24), default="")
    label: Mapped[str] = mapped_column(String(120), default="GuardFlow API key")
    workspace_id: Mapped[str] = mapped_column(String(96), default="default", index=True)
    scopes_json: Mapped[str] = mapped_column(Text, default="[]")
    status: Mapped[str] = mapped_column(String(24), default="active", index=True)
    created_by: Mapped[str] = mapped_column(String(120), default="")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc))
    expires_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    last_used_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    revoked_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)


class AccessEventRecord(Base):
    __tablename__ = "access_events"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    event_id: Mapped[str] = mapped_column(String(64), unique=True, index=True)
    workspace_id: Mapped[str] = mapped_column(String(96), default="default", index=True)
    request_id: Mapped[str] = mapped_column(String(128), default="", index=True)
    actor_token_id: Mapped[str] = mapped_column(String(96), default="")
    actor_label: Mapped[str] = mapped_column(String(160), default="")
    action: Mapped[str] = mapped_column(String(80), default="", index=True)
    resource_type: Mapped[str] = mapped_column(String(80), default="")
    resource_id: Mapped[str] = mapped_column(String(128), default="")
    outcome: Mapped[str] = mapped_column(String(24), default="success", index=True)
    count: Mapped[int] = mapped_column(Integer, default=0)
    metadata_json: Mapped[str] = mapped_column(Text, default="{}")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc))


class SchemaMigrationRecord(Base):
    __tablename__ = "schema_migrations"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    version: Mapped[str] = mapped_column(String(80), unique=True, index=True)
    description: Mapped[str] = mapped_column(Text, default="")
    applied_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc))


def _ensure_runtime_columns() -> None:
    inspector = inspect(engine)
    if not inspector.has_table("audit_sessions"):
        return
    existing = {column["name"] for column in inspector.get_columns("audit_sessions")}
    column_sql = {
        "workspace_id": f"ALTER TABLE audit_sessions ADD COLUMN workspace_id VARCHAR(96) DEFAULT '{settings.default_workspace_id}'",
        "request_id": "ALTER TABLE audit_sessions ADD COLUMN request_id VARCHAR(128) DEFAULT ''",
        "payload_hash": "ALTER TABLE audit_sessions ADD COLUMN payload_hash VARCHAR(64) DEFAULT ''",
        "policy_version": "ALTER TABLE audit_sessions ADD COLUMN policy_version VARCHAR(80) DEFAULT ''",
        "rule_version": "ALTER TABLE audit_sessions ADD COLUMN rule_version VARCHAR(80) DEFAULT ''",
    }
    with engine.begin() as conn:
        for name, statement in column_sql.items():
            if name not in existing:
                conn.execute(text(statement))


def _ensure_runtime_indexes() -> None:
    statements = [
        "CREATE INDEX IF NOT EXISTS ix_audit_sessions_workspace_created_id ON audit_sessions (workspace_id, created_at, id)",
        "CREATE INDEX IF NOT EXISTS ix_audit_sessions_workspace_action_created ON audit_sessions (workspace_id, action, created_at)",
        "CREATE INDEX IF NOT EXISTS ix_audit_sessions_workspace_source_created ON audit_sessions (workspace_id, source, created_at)",
        "CREATE INDEX IF NOT EXISTS ix_audit_sessions_workspace_risk_created ON audit_sessions (workspace_id, risk_score, created_at)",
        "CREATE INDEX IF NOT EXISTS ix_audit_sessions_request_id ON audit_sessions (request_id)",
        "CREATE INDEX IF NOT EXISTS ix_audit_sessions_payload_hash ON audit_sessions (payload_hash)",
        "CREATE INDEX IF NOT EXISTS ix_audit_sessions_policy_version ON audit_sessions (policy_version)",
        "CREATE INDEX IF NOT EXISTS ix_audit_sessions_rule_version ON audit_sessions (rule_version)",
        "CREATE INDEX IF NOT EXISTS ix_finding_records_type_session ON finding_records (finding_type, session_id)",
        "CREATE INDEX IF NOT EXISTS ix_tool_calls_tool_allowed_session ON tool_calls (tool, allowed, session_id)",
        "CREATE INDEX IF NOT EXISTS ix_api_keys_workspace_status ON api_keys (workspace_id, status)",
        "CREATE INDEX IF NOT EXISTS ix_access_events_workspace_created_id ON access_events (workspace_id, created_at, id)",
        "CREATE INDEX IF NOT EXISTS ix_access_events_workspace_action_created ON access_events (workspace_id, action, created_at)",
        "CREATE INDEX IF NOT EXISTS ix_access_events_actor_created ON access_events (actor_token_id, created_at)",
    ]
    with engine.begin() as conn:
        for statement in statements:
            conn.execute(text(statement))


def init_db() -> None:
    Base.metadata.create_all(bind=engine)
    _ensure_runtime_columns()
    _ensure_runtime_indexes()
    _record_schema_migration("2026_05_30_runtime_control_plane", "Baseline runtime gateway schema with workspace policies and audits.")
    _record_schema_migration("2026_05_30_access_control_plane", "DB-managed API keys, access events, and operational indexes.")


def _record_schema_migration(version: str, description: str) -> None:
    with SessionLocal() as db:
        exists = db.query(SchemaMigrationRecord).filter(SchemaMigrationRecord.version == version).first()
        if exists:
            return
        db.add(SchemaMigrationRecord(version=version, description=description))
        db.commit()


def check_db_connectivity() -> dict[str, object]:
    try:
        with engine.connect() as conn:
            conn.execute(text("SELECT 1"))
        return {"ok": True, "database_url": settings.database_url.split("@")[-1]}
    except Exception as exc:  # pragma: no cover - exercised by deployment health checks.
        return {"ok": False, "error": exc.__class__.__name__, "detail": str(exc)}


def get_db() -> Iterator[Session]:
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def schema_status() -> dict[str, object]:
    inspector = inspect(engine)
    tables = sorted(inspector.get_table_names())
    indexes = {table: sorted(index["name"] for index in inspector.get_indexes(table)) for table in tables}
    try:
        with SessionLocal() as db:
            migrations = [
                {"version": row.version, "description": row.description, "applied_at": row.applied_at.isoformat()}
                for row in db.query(SchemaMigrationRecord).order_by(SchemaMigrationRecord.applied_at.asc()).all()
            ]
    except Exception:
        migrations = []
    return {
        "tables": tables,
        "indexes": indexes,
        "migration_count": len(migrations),
        "migrations": migrations,
    }
