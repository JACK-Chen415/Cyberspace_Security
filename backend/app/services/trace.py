from __future__ import annotations

import json
from collections import defaultdict

from app.models.schemas import Finding, FlowEdge, FlowGraph, FlowNode, SourceLabel, ToolCallResult
from app.utils.security import fingerprint, normalize_fragment


def build_flow_graph(
    artifacts: list[tuple[SourceLabel, str]],
    findings: list[Finding],
    tool_results: list[ToolCallResult],
) -> FlowGraph:
    nodes: list[FlowNode] = []
    edges: list[FlowEdge] = []
    node_ids: set[str] = set()

    def add_node(node: FlowNode) -> None:
        if node.id not in node_ids:
            node_ids.add(node.id)
            nodes.append(node)

    for idx, (source, _) in enumerate(artifacts):
        add_node(FlowNode(id=f"artifact-{idx}", label=source.replace("_", " "), source=source, risk=10))

    by_fingerprint: dict[str, list[tuple[Finding, str]]] = defaultdict(list)
    for idx, finding in enumerate(findings):
        if finding.kind != "sensitive":
            continue
        fp = finding.fingerprint or fingerprint(finding.snippet)
        node_id = f"finding-{idx}"
        add_node(
            FlowNode(
                id=node_id,
                label=f"{finding.type}: {finding.masked or '[MASKED]'}",
                source=finding.source,
                risk=finding.severity * 20,
                finding_type=finding.type,
            )
        )
        by_fingerprint[fp].append((finding, node_id))

    for fp, grouped in by_fingerprint.items():
        if len(grouped) < 2:
            continue
        ordered = sorted(grouped, key=lambda item: ["system_prompt", "user_input", "uploaded_document", "web_content", "rag_chunk", "model_output", "tool_argument"].index(item[0].source))
        for (_, source_node), (target_finding, target_node) in zip(ordered, ordered[1:]):
            edges.append(
                FlowEdge(
                    id=f"edge-prop-{len(edges)}",
                    source=source_node,
                    target=target_node,
                    label=f"same sensitive fingerprint reached {target_finding.source}",
                    risk=95,
                    fingerprint=fp,
                )
            )

    for tool_idx, tool in enumerate(tool_results):
        tool_node = f"tool-{tool_idx}"
        add_node(
            FlowNode(
                id=tool_node,
                label=f"{tool.tool} ({'allow' if tool.allowed else 'block'})",
                source="tool_argument",
                risk=tool.risk,
                finding_type="tool_call",
            )
        )
        serialized = json.dumps(tool.arguments, ensure_ascii=False)
        for finding_idx, finding in enumerate(findings):
            if finding.kind != "sensitive":
                continue
            normalized = normalize_fragment(finding.snippet)
            if normalized and normalized in normalize_fragment(serialized):
                fp = finding.fingerprint or fingerprint(finding.snippet)
                edges.append(
                    FlowEdge(
                        id=f"edge-tool-{len(edges)}",
                        source=f"finding-{finding_idx}",
                        target=tool_node,
                        label="sensitive fragment in tool arguments",
                        risk=90,
                        fingerprint=fp,
                    )
                )

    source_nodes = {node.source: node.id for node in nodes if node.id.startswith("artifact-")}
    for idx, finding in enumerate(findings):
        if finding.kind == "sensitive":
            artifact_node = source_nodes.get(finding.source)
            finding_node = f"finding-{idx}"
            if artifact_node and finding_node in node_ids:
                edges.append(
                    FlowEdge(
                        id=f"edge-source-{len(edges)}",
                        source=artifact_node,
                        target=finding_node,
                        label="detected sensitive fragment",
                        risk=finding.severity * 18,
                        fingerprint=finding.fingerprint or fingerprint(finding.snippet),
                    )
                )

    if not edges and len(nodes) >= 2:
        edges.append(
            FlowEdge(
                id="edge-observed-0",
                source=nodes[0].id,
                target=nodes[-1].id,
                label="request inspected",
                risk=10,
            )
        )

    return FlowGraph(nodes=nodes, edges=edges)
