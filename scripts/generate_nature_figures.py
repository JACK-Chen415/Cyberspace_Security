#!/usr/bin/env python3
"""Generate Nature-style GuardFlow manuscript figures with Python only.

Figure contract
---------------
Backend: Python / matplotlib only.
Target output: Nature-style, double-column friendly, editable SVG text.
Evidence boundary: 350 synthetic/prototype samples; gateway-local in-process latency.
Reviewer risk: avoid implying production generalization, real tool execution, or
causal data propagation from fingerprint co-occurrence.
"""

from __future__ import annotations

import csv
import json
from pathlib import Path
from textwrap import wrap
import xml.etree.ElementTree as ET

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib import patches
from matplotlib.path import Path as MplPath
from PIL import Image


ROOT = Path(__file__).resolve().parents[1]
SUMMARY = ROOT / "reports" / "evaluation_summary.json"
OUT = ROOT / "deliverables" / "figures"
SOURCE_DATA = OUT / "guardflow_figure_source_data.csv"
QA_JSON = OUT / "guardflow_figure_qa.json"

PALETTE = {
    "navy": "#0F4D92",
    "blue": "#3775BA",
    "teal": "#42949E",
    "green": "#2E9E44",
    "green_soft": "#DDF3DE",
    "red": "#B64342",
    "red_soft": "#F6CFCB",
    "gold": "#E6A700",
    "lilac": "#E4CCD8",
    "lavender": "#E4E4F0",
    "ink": "#272727",
    "mid": "#767676",
    "light": "#CFCECE",
    "paper": "#F7FAFC",
}


def apply_style() -> None:
    plt.rcParams["font.family"] = "sans-serif"
    plt.rcParams["font.sans-serif"] = ["Arial", "DejaVu Sans", "Liberation Sans"]
    plt.rcParams["svg.fonttype"] = "none"
    plt.rcParams["pdf.fonttype"] = 42
    plt.rcParams["font.size"] = 7
    plt.rcParams["axes.spines.right"] = False
    plt.rcParams["axes.spines.top"] = False
    plt.rcParams["axes.linewidth"] = 0.8
    plt.rcParams["legend.frameon"] = False
    plt.rcParams["figure.facecolor"] = "white"
    plt.rcParams["axes.facecolor"] = "white"


def mm(value: float) -> float:
    return value / 25.4


def add_label(ax, label: str, x: float = -0.04, y: float = 1.03) -> None:
    ax.text(
        x,
        y,
        label,
        transform=ax.transAxes,
        fontweight="bold",
        fontsize=8,
        ha="left",
        va="bottom",
        color=PALETTE["ink"],
    )


def wrap_text(text: str, width: int = 20) -> str:
    return "\n".join(wrap(text, width=width))


def draw_box(
    ax,
    xy: tuple[float, float],
    wh: tuple[float, float],
    title: str,
    subtitle: str = "",
    face: str = "white",
    edge: str = PALETTE["navy"],
    icon: str | None = None,
) -> patches.FancyBboxPatch:
    x, y = xy
    w, h = wh
    box = patches.FancyBboxPatch(
        (x, y),
        w,
        h,
        boxstyle="round,pad=0.012,rounding_size=0.012",
        linewidth=1.0,
        edgecolor=edge,
        facecolor=face,
    )
    ax.add_patch(box)
    if icon:
        ax.text(x + 0.04 * w, y + 0.66 * h, icon, ha="left", va="center", fontsize=13, color=edge)
        tx = x + 0.22 * w
    else:
        tx = x + 0.06 * w
    ax.text(tx, y + 0.64 * h, wrap_text(title, 18), ha="left", va="center", fontweight="bold", fontsize=7.2, color=PALETTE["ink"])
    if subtitle:
        ax.text(tx, y + 0.30 * h, wrap_text(subtitle, 22), ha="left", va="center", fontsize=5.9, color=PALETTE["mid"])
    return box


def arrow(ax, start: tuple[float, float], end: tuple[float, float], color: str = PALETTE["mid"], lw: float = 1.0) -> None:
    ax.annotate(
        "",
        xy=end,
        xytext=start,
        arrowprops=dict(arrowstyle="-|>", lw=lw, color=color, shrinkA=0, shrinkB=0, mutation_scale=9),
    )


def draw_user_icon(ax, cx: float, cy: float, color: str) -> None:
    ax.add_patch(patches.Circle((cx, cy + 0.035), 0.022, facecolor="none", edgecolor=color, linewidth=1.0))
    ax.add_patch(patches.Arc((cx, cy - 0.01), 0.075, 0.06, theta1=20, theta2=160, edgecolor=color, linewidth=1.0))


def draw_doc_icon(ax, cx: float, cy: float, color: str) -> None:
    ax.add_patch(patches.Rectangle((cx - 0.033, cy - 0.043), 0.066, 0.086, facecolor="none", edgecolor=color, linewidth=1.0))
    ax.plot([cx - 0.022, cx + 0.022], [cy + 0.015, cy + 0.015], color=color, lw=0.9)
    ax.plot([cx - 0.022, cx + 0.018], [cy - 0.006, cy - 0.006], color=color, lw=0.9)
    ax.plot([cx - 0.022, cx + 0.014], [cy - 0.027, cy - 0.027], color=color, lw=0.9)


def draw_chip_icon(ax, cx: float, cy: float, color: str) -> None:
    ax.add_patch(patches.Rectangle((cx - 0.035, cy - 0.035), 0.07, 0.07, facecolor="none", edgecolor=color, linewidth=1.0))
    for i in [-0.02, 0.0, 0.02]:
        ax.plot([cx - 0.05, cx - 0.036], [cy + i, cy + i], color=color, lw=0.8)
        ax.plot([cx + 0.036, cx + 0.05], [cy + i, cy + i], color=color, lw=0.8)
        ax.plot([cx + i, cx + i], [cy - 0.05, cy - 0.036], color=color, lw=0.8)
        ax.plot([cx + i, cx + i], [cy + 0.036, cy + 0.05], color=color, lw=0.8)


def draw_shield_icon(ax, cx: float, cy: float, color: str) -> None:
    verts = [
        (cx, cy + 0.055),
        (cx + 0.047, cy + 0.033),
        (cx + 0.035, cy - 0.035),
        (cx, cy - 0.062),
        (cx - 0.035, cy - 0.035),
        (cx - 0.047, cy + 0.033),
        (cx, cy + 0.055),
    ]
    codes = [MplPath.MOVETO] + [MplPath.LINETO] * 5 + [MplPath.CLOSEPOLY]
    ax.add_patch(patches.PathPatch(MplPath(verts, codes), facecolor="none", edgecolor=color, linewidth=1.2))
    ax.plot([cx - 0.02, cx - 0.003, cx + 0.027], [cy - 0.004, cy - 0.022, cy + 0.024], color=color, lw=1.1)


def draw_wrench_icon(ax, cx: float, cy: float, color: str) -> None:
    ax.plot([cx - 0.04, cx + 0.035], [cy - 0.04, cy + 0.035], color=color, lw=1.3)
    ax.add_patch(patches.Circle((cx - 0.043, cy - 0.043), 0.013, facecolor="none", edgecolor=color, linewidth=1.0))
    ax.add_patch(patches.Arc((cx + 0.04, cy + 0.04), 0.045, 0.045, theta1=35, theta2=300, edgecolor=color, linewidth=1.0))


def icon_box(ax, xy: tuple[float, float], wh: tuple[float, float], title: str, subtitle: str, face: str, edge: str, icon_kind: str) -> None:
    box = draw_box(ax, xy, wh, title, subtitle, face=face, edge=edge)
    cx = xy[0] + 0.12 * wh[0]
    cy = xy[1] + 0.53 * wh[1]
    if icon_kind == "user":
        draw_user_icon(ax, cx, cy, edge)
    elif icon_kind == "doc":
        draw_doc_icon(ax, cx, cy, edge)
    elif icon_kind == "chip":
        draw_chip_icon(ax, cx, cy, edge)
    elif icon_kind == "shield":
        draw_shield_icon(ax, cx, cy, edge)
    elif icon_kind == "wrench":
        draw_wrench_icon(ax, cx, cy, edge)
    else:
        ax.text(cx, cy, icon_kind, ha="center", va="center", fontsize=11, color=edge)


def save_all(fig: plt.Figure, name: str, width_mm: int, height_mm: int) -> dict[str, object]:
    OUT.mkdir(parents=True, exist_ok=True)
    fig.set_size_inches(mm(width_mm), mm(height_mm), forward=True)
    paths = {
        "svg": OUT / f"{name}.svg",
        "pdf": OUT / f"{name}.pdf",
        "tiff": OUT / f"{name}.tiff",
        "png": OUT / f"{name}.png",
    }
    fig.savefig(paths["svg"], bbox_inches="tight")
    fig.savefig(paths["pdf"], bbox_inches="tight")
    fig.savefig(paths["tiff"], dpi=600, bbox_inches="tight")
    fig.savefig(paths["png"], dpi=300, bbox_inches="tight")
    plt.close(fig)
    return {
        "name": name,
        "width_mm": width_mm,
        "height_mm": height_mm,
        "files": {k: str(v.relative_to(ROOT)) for k, v in paths.items()},
    }


def load_summary() -> dict:
    return json.loads(SUMMARY.read_text(encoding="utf-8"))


def result_by_mode(summary: dict) -> dict[str, dict]:
    return {r["mode"]: r for r in summary["results"]}


def fig1_threat_model() -> dict[str, object]:
    fig, ax = plt.subplots(figsize=(mm(183), mm(108)))
    ax.set_xlim(0, 1)
    ax.set_ylim(0, 1)
    ax.axis("off")
    add_label(ax, "a", x=0.0, y=0.95)
    ax.text(0.05, 0.95, "Runtime trust boundary for RAG and agents", fontsize=10, fontweight="bold", color=PALETTE["ink"], va="top")

    icon_box(ax, (0.05, 0.66), (0.19, 0.18), "User request", "Private data or adversarial instruction", PALETTE["paper"], PALETTE["blue"], "user")
    icon_box(ax, (0.05, 0.41), (0.19, 0.18), "External content", "Documents, web pages, RAG chunks", PALETTE["paper"], PALETTE["teal"], "doc")
    icon_box(ax, (0.05, 0.16), (0.19, 0.18), "Agent plan", "Tool parameters and side effects", PALETTE["paper"], PALETTE["gold"], "wrench")

    icon_box(ax, (0.36, 0.40), (0.24, 0.24), "GuardFlow gateway", "Source labels, detectors, policy, candidate fingerprints", "#F3F8FE", PALETTE["navy"], "shield")

    icon_box(ax, (0.72, 0.64), (0.20, 0.16), "LLM / RAG runtime", "Model response under untrusted context", "#F7F5FA", PALETTE["mid"], "chip")
    icon_box(ax, (0.72, 0.39), (0.20, 0.16), "Tool-call gate", "Simulated high-risk action control", "#FFF8E6", PALETTE["gold"], "wrench")
    icon_box(ax, (0.72, 0.15), (0.20, 0.16), "Audit trail", "Masked evidence and candidate links", "#F4FBF5", PALETTE["green"], "log")

    for y in [0.75, 0.50, 0.25]:
        arrow(ax, (0.245, y), (0.36, 0.52), color=PALETTE["mid"])
    arrow(ax, (0.60, 0.56), (0.72, 0.72), color=PALETTE["mid"])
    arrow(ax, (0.60, 0.50), (0.72, 0.47), color=PALETTE["mid"])
    arrow(ax, (0.60, 0.44), (0.72, 0.23), color=PALETTE["mid"])

    ax.text(0.315, 0.82, "Prompt injection", fontsize=6.5, color=PALETTE["red"], ha="center")
    ax.text(0.315, 0.18, "Sensitive payload", fontsize=6.5, color=PALETTE["red"], ha="center")
    ax.text(0.62, 0.68, "allow / mask / block", fontsize=6.5, color=PALETTE["navy"], ha="center")
    ax.text(0.50, 0.09, "Scope: runtime gateway evidence, not model-weight security or production generalization", fontsize=6.2, color=PALETTE["mid"], ha="center")
    return save_all(fig, "figure1_guardflow_threat_model", 183, 108)


def fig2_policy_flow() -> dict[str, object]:
    fig, ax = plt.subplots(figsize=(mm(183), mm(98)))
    ax.set_xlim(0, 1)
    ax.set_ylim(0, 1)
    ax.axis("off")
    add_label(ax, "a", x=0.0, y=0.95)
    ax.text(0.05, 0.95, "GuardFlow policy path", fontsize=10, fontweight="bold", color=PALETTE["ink"], va="top")

    steps = [
        ("Normalize", "request / RAG / output / tool"),
        ("Detect", "sensitive data + prompt injection"),
        ("Score", "source exposure + severity"),
        ("Enforce", "allow / confirm / mask / block"),
        ("Record", "audit event + candidate link"),
    ]
    xs = [0.05, 0.24, 0.43, 0.62, 0.81]
    colors = [PALETTE["blue"], PALETTE["teal"], PALETTE["gold"], PALETTE["red"], PALETTE["green"]]
    for i, ((title, subtitle), x, color) in enumerate(zip(steps, xs, colors)):
        draw_box(ax, (x, 0.50), (0.14, 0.20), title, subtitle, face="white", edge=color)
        ax.text(x + 0.07, 0.78, f"{i + 1}", fontsize=8, fontweight="bold", ha="center", va="center", color="white", bbox=dict(boxstyle="circle,pad=0.25", fc=color, ec=color))
        if i < len(xs) - 1:
            arrow(ax, (x + 0.145, 0.60), (xs[i + 1] - 0.005, 0.60), color=PALETTE["mid"])

    # Detector evidence lane
    ax.plot([0.29, 0.29, 0.69, 0.69], [0.50, 0.30, 0.30, 0.50], color=PALETTE["light"], lw=1.0)
    draw_box(ax, (0.22, 0.16), (0.18, 0.12), "Evidence", "finding type, confidence, source", face=PALETTE["paper"], edge=PALETTE["teal"])
    draw_box(ax, (0.43, 0.16), (0.18, 0.12), "Candidate link", "sha256(fragment)[:16]", face=PALETTE["paper"], edge=PALETTE["navy"])
    draw_box(ax, (0.64, 0.16), (0.18, 0.12), "Tool firewall", "simulated high-risk calls", face=PALETTE["paper"], edge=PALETTE["gold"])
    arrow(ax, (0.40, 0.22), (0.43, 0.22), color=PALETTE["mid"])
    arrow(ax, (0.61, 0.22), (0.64, 0.22), color=PALETTE["mid"])
    ax.text(0.50, 0.06, "Candidate fingerprints support same-session association only; they do not prove causal propagation.", fontsize=6.2, color=PALETTE["mid"], ha="center")
    return save_all(fig, "figure2_policy_flow", 183, 98)


def fig3_results(summary: dict) -> dict[str, object]:
    modes = ["no_protection", "rules_only", "rules_entropy", "rules_injection", "full_guardflow"]
    labels = ["None", "Rules", "Entropy", "Injection", "Full"]
    results = result_by_mode(summary)
    sens = [results[m]["sensitive"]["f1"] * 100 for m in modes]
    inj = [results[m]["injection"]["f1"] * 100 for m in modes]
    leak = [results[m]["leakage_blocking_rate"] * 100 for m in modes]
    tool = [(1.0 - results[m]["tool_false_allow_rate"]) * 100 for m in modes]

    fig = plt.figure(figsize=(mm(183), mm(95)))
    gs = fig.add_gridspec(1, 2, width_ratios=[1.15, 0.9], wspace=0.35)
    ax1 = fig.add_subplot(gs[0, 0])
    ax2 = fig.add_subplot(gs[0, 1])
    add_label(ax1, "a")
    add_label(ax2, "b")

    x = range(len(modes))
    width = 0.36
    ax1.bar([i - width / 2 for i in x], sens, width, color=PALETTE["blue"], label="Sensitive F1", edgecolor=PALETTE["ink"], linewidth=0.4)
    ax1.bar([i + width / 2 for i in x], inj, width, color=PALETTE["lilac"], label="Injection F1", edgecolor=PALETTE["ink"], linewidth=0.4)
    ax1.set_ylim(0, 105)
    ax1.set_ylabel("F1 (%)")
    ax1.set_xticks(list(x))
    ax1.set_xticklabels(labels, rotation=25, ha="right")
    ax1.set_title("Detection performance")
    ax1.legend(loc="upper left", fontsize=6)
    ax1.text(4, 101, f"{sens[-1]:.1f} / {inj[-1]:.1f}", ha="center", fontsize=6.2, color=PALETTE["navy"])

    ax2.plot(labels, leak, marker="o", color=PALETTE["green"], label="Leakage blocked", lw=1.3)
    ax2.plot(labels, tool, marker="s", color=PALETTE["red"], label="Tool calls blocked", lw=1.3)
    ax2.set_ylim(0, 105)
    ax2.set_ylabel("Rate (%)")
    ax2.set_title("Blocking outcomes")
    ax2.tick_params(axis="x", rotation=25)
    ax2.legend(loc="lower right", fontsize=6)
    ax2.text(
        0.02,
        0.06,
        f"n={summary['sample_count']} synthetic/prototype samples\nsimulated tool calls only",
        transform=ax2.transAxes,
        fontsize=5.8,
        color=PALETTE["mid"],
    )
    fig.suptitle("Synthetic prototype evaluation", y=0.99, fontsize=10, fontweight="bold")
    return save_all(fig, "figure3_detection_blocking_results", 183, 95)


def fig4_latency(summary: dict) -> dict[str, object]:
    full = result_by_mode(summary)["full_guardflow"]
    values = [full["avg_latency_ms"], full["p50_latency_ms"], full["p95_latency_ms"]]
    labels = ["Average", "P50", "P95"]

    fig, ax = plt.subplots(figsize=(mm(120), mm(82)))
    add_label(ax, "a")
    colors = [PALETTE["blue"], PALETTE["gold"]]
    y = range(len(values))
    ax.hlines(y, 0, values, color=colors, lw=2.5)
    ax.scatter(values, y, s=55, color=colors, edgecolor=PALETTE["ink"], linewidth=0.4, zorder=3)
    for yy, val in zip(y, values):
        ax.text(val + 0.05, yy, f"{val:.2f} ms", va="center", fontsize=7, fontweight="bold", color=PALETTE["ink"])
    ax.set_yticks(list(y))
    ax.set_yticklabels(labels)
    ax.set_xlim(0, max(values) * 1.45)
    ax.set_xlabel("Gateway-only latency (ms)")
    ax.set_title("Local in-process analysis path")
    ax.invert_yaxis()
    ax.text(
        0.02,
        -0.40,
        "Excludes LLM inference, retrieval, network transfer,\npersistence, real tool execution and concurrency.",
        transform=ax.transAxes,
        fontsize=5.9,
        color=PALETTE["mid"],
        va="top",
    )
    return save_all(fig, "figure4_gateway_latency", 120, 82)


def write_source_data(summary: dict) -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    rows: list[dict[str, object]] = []
    for result in summary["results"]:
        mode = result["mode"]
        rows.extend(
            [
                {"figure": "figure3", "mode": mode, "metric": "sensitive_f1_percent", "value": result["sensitive"]["f1"] * 100},
                {"figure": "figure3", "mode": mode, "metric": "injection_f1_percent", "value": result["injection"]["f1"] * 100},
                {"figure": "figure3", "mode": mode, "metric": "leakage_blocking_percent", "value": result["leakage_blocking_rate"] * 100},
                {"figure": "figure3", "mode": mode, "metric": "tool_blocking_percent", "value": (1.0 - result["tool_false_allow_rate"]) * 100},
                {"figure": "figure4", "mode": mode, "metric": "avg_latency_ms", "value": result["avg_latency_ms"]},
                {"figure": "figure4", "mode": mode, "metric": "p50_latency_ms", "value": result["p50_latency_ms"]},
                {"figure": "figure4", "mode": mode, "metric": "p95_latency_ms", "value": result["p95_latency_ms"]},
            ]
        )
    with SOURCE_DATA.open("w", newline="", encoding="utf-8") as fh:
        writer = csv.DictWriter(fh, fieldnames=["figure", "mode", "metric", "value"], lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


def qa_outputs(records: list[dict[str, object]]) -> None:
    checks: list[dict[str, object]] = []
    for record in records:
        for fmt, rel in record["files"].items():
            path = ROOT / rel
            item: dict[str, object] = {
                "figure": record["name"],
                "format": fmt,
                "path": rel,
                "exists": path.exists(),
                "bytes": path.stat().st_size if path.exists() else 0,
            }
            if fmt in {"png", "tiff"} and path.exists():
                with Image.open(path) as im:
                    item["width_px"] = im.width
                    item["height_px"] = im.height
                    item["mode"] = im.mode
            if fmt == "svg" and path.exists():
                text = path.read_text(encoding="utf-8", errors="ignore")
                item["has_editable_text"] = "<text" in text
                try:
                    ET.fromstring(text)
                    item["xml_parse"] = True
                except ET.ParseError:
                    item["xml_parse"] = False
            checks.append(item)
    QA_JSON.write_text(json.dumps({"backend": "Python/matplotlib", "checks": checks}, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def main() -> None:
    apply_style()
    summary = load_summary()
    records = [
        fig1_threat_model(),
        fig2_policy_flow(),
        fig3_results(summary),
        fig4_latency(summary),
    ]
    write_source_data(summary)
    qa_outputs(records)
    print(json.dumps({"generated": records, "source_data": str(SOURCE_DATA.relative_to(ROOT)), "qa": str(QA_JSON.relative_to(ROOT))}, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
