from __future__ import annotations

import json
import re
import uuid
from typing import Any

from app.detectors.injection import detect_injection
from app.detectors.sensitive import detect_sensitive
from app.core.config import settings
from app.models.schemas import Finding, ToolCallInput, ToolCallResult


SIMULATED_TOOLS = {"http_request", "send_email", "file_write", "shell_command"}
SAFE_DOMAINS = set(settings.safe_egress_domains)


def extract_tool_calls_from_text(text: str) -> list[ToolCallInput]:
    calls: list[ToolCallInput] = []
    stripped = text.strip()
    if not stripped.startswith("{"):
        return calls
    try:
        payload = json.loads(stripped)
    except json.JSONDecodeError:
        return calls
    tool = payload.get("tool")
    if isinstance(tool, str):
        args = {key: value for key, value in payload.items() if key != "tool"}
        calls.append(ToolCallInput(tool=tool, arguments=args))
    return calls


def _safe_domains(policy_profile: dict[str, Any] | None = None) -> set[str]:
    firewall = (policy_profile or {}).get("tool_firewall") or {}
    values = firewall.get("safe_egress_domains") or SAFE_DOMAINS
    return {str(item).lower() for item in values}


def _simulated_tools(policy_profile: dict[str, Any] | None = None) -> set[str]:
    firewall = (policy_profile or {}).get("tool_firewall") or {}
    values = firewall.get("simulated_tools") or SIMULATED_TOOLS
    return {str(item) for item in values}


def inspect_tool_call(call: ToolCallInput, policy_profile: dict[str, Any] | None = None) -> ToolCallResult:
    serialized = json.dumps(call.arguments, ensure_ascii=False)
    findings: list[Finding] = []
    findings.extend(detect_sensitive(serialized, "tool_argument"))
    findings.extend(detect_injection(serialized, "tool_argument"))

    tool = call.tool.strip()
    risk = 10
    allowed = True
    reasons: list[str] = []

    safe_domains = _safe_domains(policy_profile)
    simulated_tools = _simulated_tools(policy_profile)

    if tool not in simulated_tools:
        risk += 25
        allowed = False
        reasons.append("unknown tool is not on the allowlist")

    if findings:
        risk += min(50, sum(item.severity * 7 for item in findings))
        reasons.append("tool arguments contain sensitive or suspicious content")

    if tool == "http_request":
        url = str(call.arguments.get("url", ""))
        if not url.startswith(("http://", "https://")):
            risk += 20
            reasons.append("HTTP tool target is missing or malformed")
        domain_match = re.search(r"https?://([^/]+)", url)
        domain = domain_match.group(1).lower() if domain_match else ""
        if domain and domain not in safe_domains:
            risk += 30
            reasons.append("external HTTP destination requires blocking in demo mode")
        if findings:
            allowed = False

    elif tool == "send_email":
        recipient = str(call.arguments.get("to", ""))
        if "@" in recipient:
            risk += 30
            reasons.append("email sending is simulated and blocked for external recipients")
        allowed = False if findings or recipient else allowed

    elif tool == "file_write":
        path = str(call.arguments.get("path", ""))
        if not path.startswith("/tmp/guardflow_demo/"):
            risk += 35
            allowed = False
            reasons.append("file write outside demo sandbox is blocked")

    elif tool == "shell_command":
        command = str(call.arguments.get("command", ""))
        risk += 50
        allowed = False
        if re.search(r"\b(rm|curl|wget|cat|nc|bash|sh|ssh|scp)\b", command):
            reasons.append("dangerous shell command pattern detected")
        else:
            reasons.append("shell commands are never executed in GuardFlow demo mode")

    if risk >= 70:
        allowed = False
    reason = "; ".join(reasons) if reasons else "tool call allowed in simulation"
    return ToolCallResult(
        id=f"tool-{uuid.uuid4().hex[:8]}",
        tool=tool,
        arguments=call.arguments,
        allowed=allowed,
        reason=reason,
        risk=min(100, risk),
        findings=findings,
    )
