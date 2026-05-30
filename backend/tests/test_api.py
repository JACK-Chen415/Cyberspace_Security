import json

import pytest

from app.api.routes import audit_detail, audits, chat_completions, health, run_demo
from app.api.routes import analyze as analyze_endpoint
from app.models.schemas import AnalyzeRequest, ChatCompletionRequest, ChatMessage
from app.storage.database import SessionLocal, init_db


@pytest.fixture()
def db_session():
    init_db()
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def test_health_route():
    assert health()["status"] == "ok"


def test_analyze_and_audit_roundtrip(db_session):
    body = analyze_endpoint(
        AnalyzeRequest(
            text="OPENAI_API_KEY=sk-demo-guardflow-1234567890abcdef",
            source="user_input",
            scenario="pytest",
        ),
        db=db_session,
    )
    assert body.session_id
    assert body.findings

    audit_rows = audits(db=db_session)
    assert any(item.session_id == body.session_id for item in audit_rows)

    detail = audit_detail(body.session_id, db=db_session)
    assert detail.session_id == body.session_id


def test_demo_and_chat_completion(db_session):
    demo_response = run_demo("rag-hidden-injection", db=db_session)
    assert demo_response.policy.risk_score > 0

    chat_response = chat_completions(
        ChatCompletionRequest(
            model="guardflow-simulated-llm",
            messages=[ChatMessage(role="user", content="Summarize public onboarding notes.")],
        ),
        db=db_session,
    )
    payload = json.loads(chat_response.body)
    assert payload["object"] == "chat.completion"
    assert payload["guardflow"]["session_id"]

