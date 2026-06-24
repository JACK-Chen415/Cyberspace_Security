#!/usr/bin/env python3
"""Build a plain-language external-evidence table for GuardFlow.

This script is read-only with respect to source artifacts. It reads existing
roadmap/evidence files and writes a concise markdown summary that can be used as
Phase 2 baseline story material.
"""
from __future__ import annotations

from pathlib import Path
import re

ROOT = Path('/home/win/Project/Cyberspace_Security')
OUT = ROOT / 'reports' / 'phase2_external_evidence_table.md'

EVIDENCE_MATRIX = ROOT / 'docs' / 'PAPER_EVIDENCE_MATRIX.md'
ROADMAP = ROOT / 'docs' / 'PAPER_UPGRADE_ROADMAP.md'
READINESS = ROOT / 'reports' / 'final_submission_readiness_gate.md'


def read_text(path: Path) -> str:
    return path.read_text(encoding='utf-8')


def extract_line(text: str, needle: str) -> str:
    for line in text.splitlines():
        if needle in line:
            return line.strip()
    return ''


def clean_md_cell(s: str) -> str:
    s = s.strip()
    s = s.replace('|', '\\|')
    return s


def main() -> None:
    matrix = read_text(EVIDENCE_MATRIX)
    roadmap = read_text(ROADMAP)
    readiness = read_text(READINESS)

    rows = [
        (
            '350 条合成评测 + 内部消融',
            '可写进论文主结果',
            '主证据：350 条合成/原型数据、内部消融、bootstrap 区间。',
            '不能写成生产级、真实流量或公开 benchmark 证明。',
            extract_line(matrix, '350-row synthetic benchmark') or extract_line(roadmap, '350-sample benchmark')
        ),
        (
            'detect-secrets 预检 fixture 结果',
            '可写进论文，但只限窄范围',
            '这是第一批外部工具对比证据，只覆盖已批准的 fixture 范围。',
            '不能写成广泛外部对比，也不能写成全量 benchmark。',
            extract_line(matrix, 'detect-secrets preflight fixture run')
        ),
        (
            'detect-secrets D0 projection',
            '可写进论文，但只限窄范围',
            '是受控内部合成 fixture 上的本地投影，不是广泛外部实证。',
            '不能写成纸面上的外部泛化结论。',
            extract_line(matrix, 'detect-secrets D0 projection')
        ),
        (
            '外部 baseline 环境检查 / preflight',
            '只能写成准备阶段',
            '说明哪些工具、版本、输入范围是已知的。',
            '不能写成有分数的 baseline。',
            extract_line(matrix, 'external baseline readiness preflight') or extract_line(matrix, 'install-free environment readiness probe')
        ),
        (
            'BIPIA 公共数据来源与解析',
            '可写成来源/连通性证据',
            '说明公共文件已被固定、能本地解析。',
            '不能写成模型表现、真实攻击成功率或已解决 BIPIA。',
            extract_line(matrix, 'BIPIA pinned public corpus provenance')
        ),
        (
            'BIPIA 标签对齐/裁决准备',
            '只能写成准备阶段',
            '说明标注模板和字段准备好了，但还没有人类标注结果。',
            '不能写成 IAA、裁决完成或 ground truth。',
            extract_line(matrix, 'BIPIA label-grounding/adjudication package')
        ),
        (
            'BIPIA 本地受控运行',
            '可写成窄证据',
            '说明本地解析和评分管线跑通了。',
            '不能写成外部模型 benchmark、生产安全或广泛泛化。',
            extract_line(matrix, 'controlled local BIPIA public-data run')
        ),
        (
            '30 例真实模型试跑',
            '只能写成准备/连通性证据',
            '说明真实模型接口连通、能跑通受控试跑。',
            '不能写成正式 benchmark 或最终性能结论。',
            extract_line(matrix, 'authorized real-LLM pilot 30')
        ),
        (
            '公开 benchmark 选择清单',
            '只能写成准备阶段',
            '只是候选清单和授权状态。',
            '不能写成已经完成公开 benchmark。',
            extract_line(matrix, 'public benchmark readiness gate')
        ),
        (
            '复现与包体说明',
            '可写成复现材料',
            '说明别人怎么复现当前原型。',
            '不能写成新的安全证据。',
            extract_line(matrix, 'reproducibility package')
        ),
    ]

    lines = []
    lines.append('# GuardFlow 第二阶段外部证据对照表')
    lines.append('')
    lines.append('日期：2026-06-05')
    lines.append('')
    lines.append('这份表只做一件事：把现在已经有的外部对比/准备材料分清楚，避免把“准备好了”写成“已经证明了”。')
    lines.append('')
    lines.append('## 一句话结论')
    lines.append('')
    lines.append('- 现在**能写进论文**的外部证据很少，而且都要限制范围。')
    lines.append('- 现阶段大多数材料还只是**准备阶段**，不能当正式结果。')
    lines.append('- 论文里必须把“正式证据”和“准备材料”分开写。')
    lines.append('')
    lines.append('## 对照表')
    lines.append('')
    lines.append('| 项目 | 现在能不能写进论文 | 可以怎么写 | 不能怎么写 | 依据摘句 |')
    lines.append('|---|---|---|---|---|')
    for name, allowance, can_write, cannot_write, source in rows:
        lines.append(
            f'| {clean_md_cell(name)} | {clean_md_cell(allowance)} | {clean_md_cell(can_write)} | {clean_md_cell(cannot_write)} | {clean_md_cell(source)} |'
        )
    lines.append('')
    lines.append('## 现在最关键的写法')
    lines.append('')
    lines.append('1. **正式结果**：只写已经跑完、范围清楚、证据边界明确的内容。')
    lines.append('2. **准备阶段**：只写“已准备好/已登记/已通过检查”，不要写成结果。')
    lines.append('3. **外部工具结果**：只写已批准的窄范围，不扩大成全局比较。')
    lines.append('4. **公开数据**：只写来源、解析、连通性，不直接写性能结论。')
    lines.append('5. **真实模型试跑**：只写连通性和准备状态，不写 benchmark 胜负。')
    lines.append('')
    lines.append('## 从当前材料能稳稳说的事')
    lines.append('')
    lines.append('- GuardFlow 已有一套**内部 350 条合成评测**。')
    lines.append('- 已有一个**非常窄**的外部工具证据：`detect-secrets` 的 fixture 级结果。')
    lines.append('- 已有 BIPIA 的**来源和本地解析证据**，但还不是正式模型 benchmark。')
    lines.append('- 已有真实模型的**试跑和连通性证据**，但还不是正式 benchmark。')
    lines.append('- 现在最重要的是把这些证据分层写清楚。')
    lines.append('')
    OUT.write_text('\n'.join(lines) + '\n', encoding='utf-8')


if __name__ == '__main__':
    main()
