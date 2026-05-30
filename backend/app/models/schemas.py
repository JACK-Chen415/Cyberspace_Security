from __future__ import annotations

from typing import Any, Literal

from pydantic import BaseModel, Field


SourceLabel = Literal[
    "user_input",
    "system_prompt",
    "uploaded_document",
    "web_content",
    "rag_chunk",
    "model_output",
    "tool_argument",
]
Action = Literal["allow", "confirm", "mask", "block"]
FindingKind = Literal["sensitive", "injection", "tool"]


class ToolCallInput(BaseModel):
    tool: str
    arguments: dict[str, Any] = Field(default_factory=dict)


class AnalyzeRequest(BaseModel):
    text: str = Field(default="", max_length=200_000)
    source: SourceLabel = "user_input"
    scenario: str = Field(default="manual", max_length=120)
    workspace_id: str = Field(default="default", max_length=96)
    system_prompt: str = Field(default="", max_length=50_000)
    rag_chunks: list[str] = Field(default_factory=list, max_length=20)
    model_output: str = Field(default="", max_length=200_000)
    tool_calls: list[ToolCallInput] = Field(default_factory=list, max_length=20)
    request_id: str = ""


class Finding(BaseModel):
    id: str
    kind: FindingKind
    type: str
    source: SourceLabel
    severity: int = Field(ge=1, le=5)
    confidence: float = Field(ge=0, le=1)
    start: int
    end: int
    snippet: str
    masked: str = ""
    fingerprint: str = ""
    rule_id: str
    message: str


class FlowNode(BaseModel):
    id: str
    label: str
    source: SourceLabel
    risk: int = 0
    finding_type: str = ""


class FlowEdge(BaseModel):
    id: str
    source: str
    target: str
    label: str
    risk: int = 0
    fingerprint: str = ""


class FlowGraph(BaseModel):
    nodes: list[FlowNode] = Field(default_factory=list)
    edges: list[FlowEdge] = Field(default_factory=list)


class ToolCallResult(BaseModel):
    id: str
    tool: str
    arguments: dict[str, Any]
    allowed: bool
    reason: str
    risk: int
    findings: list[Finding] = Field(default_factory=list)


class PolicyDecision(BaseModel):
    risk_score: int
    action: Action
    reasons: list[str] = Field(default_factory=list)


class AnalyzeResponse(BaseModel):
    session_id: str
    scenario: str
    workspace_id: str = "default"
    original_text: str
    masked_text: str
    source: SourceLabel
    created_at: str = ""
    request_id: str = ""
    payload_hash: str = ""
    findings: list[Finding]
    policy: PolicyDecision
    action: Action
    flow_graph: FlowGraph
    tool_calls: list[ToolCallResult] = Field(default_factory=list)
    timeline: list[dict[str, Any]] = Field(default_factory=list)
    stats: dict[str, Any] = Field(default_factory=dict)


class AuditListItem(BaseModel):
    session_id: str
    workspace_id: str = "default"
    scenario: str
    source: SourceLabel
    risk_score: int
    action: Action
    finding_count: int
    request_id: str = ""
    payload_hash: str = ""
    policy_version: str = ""
    rule_version: str = ""
    created_at: str


class DemoScenario(BaseModel):
    id: str
    title: str
    description: str
    request: AnalyzeRequest


class ChatMessage(BaseModel):
    role: str
    content: str | None = ""


class ChatCompletionRequest(BaseModel):
    model: str | None = None
    messages: list[ChatMessage] = Field(min_length=1, max_length=128)
    tools: list[dict[str, Any]] | None = None
    stream: bool = False


class PolicyProfileUpdate(BaseModel):
    name: str | None = Field(default=None, max_length=120)
    action_thresholds: dict[str, int] | None = None
    source_exposure: dict[str, int] | None = None
    tool_firewall: dict[str, Any] | None = None
    retention: dict[str, int] | None = None
    sensitive_controls: dict[str, bool] | None = None


class ApiKeyCreateRequest(BaseModel):
    label: str = Field(default="GuardFlow API key", max_length=120)
    workspace_id: str = Field(default="default", max_length=96)
    scopes: list[str] = Field(default_factory=list, max_length=32)
    expires_at: str | None = None


class ApiKeyRevokeRequest(BaseModel):
    reason: str | None = Field(default=None, max_length=240)
