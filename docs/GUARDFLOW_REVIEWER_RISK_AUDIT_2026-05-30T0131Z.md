# GuardFlow reviewer-style risk audit

Timestamp: 2026-05-30T01:31Z

Purpose: preserve the latest reviewer-style critique for the GuardFlow manuscript
while shell-based file inspection is unavailable. These edits should be applied to
the manuscript source after the current worktree can be inspected.

## Top reviewer risks and wording fixes

| # | Reviewer risk | Exact wording fix |
|---|---|---|
| 1 | Evidence is too small for broad claims. Twelve synthetic samples cannot support robust, generalizable, or production-grade claims. | Replace `实验表明 GuardFlow 能有效防护 RAG/agent 应用` with `在 12 个合成测试样例上的初步结果显示，GuardFlow 原型能够识别部分敏感信息泄露与提示注入风险，并触发预设阻断策略。` |
| 2 | Metric inflation risk. F1 values are fragile under n=12 and need confusion matrices, precision/recall, label definitions, and thresholds. | Add `由于测试集规模较小，F1 分数仅用于描述该原型测试集上的表现，不作为统计显著或跨场景泛化结论。` |
| 3 | Blocking results can sound like a security proof. | Replace `成功阻止泄露和危险工具调用` with `在预设合成场景中，GuardFlow 对 9/9 个泄露输出与 3/3 个高风险模拟工具调用触发了阻断。` |
| 4 | Latency can be misleading if the exclusions are not prominent. | Replace `系统开销极低` with `网关本地检测与策略判定路径的平均耗时为 0.68 ms，P95 为 1.52 ms；该测量不包含 LLM 推理、检索、网络传输、持久化、真实工具执行或并发调度开销。` |
| 5 | Fingerprint tracing may be read as causal propagation proof. The current implementation is truncated SHA-256, not keyed HMAC. | Replace `可追踪敏感数据传播路径` with `可在同一会话内基于截断 SHA-256 指纹进行候选关联，用于辅助定位相似敏感片段；该机制不证明因果传播关系，也不提供 HMAC 级完整性或抗伪造保证。` |
| 6 | Tool-call enforcement is simulated. | Replace `阻断危险工具调用` with `在模拟工具调用接口中识别并阻断被标记为高风险的调用请求；真实工具链、权限系统与执行副作用仍需进一步验证。` |
| 7 | Threat model boundaries may be underspecified. | Add `本文关注运行时网关层面的输出审查、注入检测与工具调用策略控制，不覆盖模型权重安全、检索库投毒、长期记忆污染、操作系统级沙箱逃逸或已授权用户的恶意内部操作。` |
| 8 | Lack of baselines and ablations weakens the contribution. | Add `本文尚未与商业 guardrail、规则基线、LLM-as-judge 基线或无指纹/无工具策略消融进行系统比较，后续工作将补充更大规模基准与模块级消融。` |

## Missing figure, table, and citation expectations

- Threat model figure: RAG/agent app, user input, retrieval context, LLM output,
  GuardFlow gateway, tool-call gate, and block/log decisions.
- Dataset table: 12 samples split by sensitive leakage, prompt injection,
  benign/negative cases, tool-call cases, and label definitions.
- Confusion-matrix table: precision, recall, and F1 for sensitive detection and
  injection detection.
- Blocking-outcome table: leakage `9/9`, high-risk simulated tools `3/3`, and
  any false-positive/false-negative cases.
- Latency table: gateway-only average `0.68 ms` and P95 `1.52 ms`, with all
  exclusions listed in the caption.
- Limitations paragraph near the end of the manuscript, not only in a footnote.
- Citations for RAG security, prompt injection and indirect prompt injection,
  LLM data leakage/privacy, runtime guardrails or moderation, tool-using agents,
  reference-monitor/policy enforcement framing, and the SHA-256/HMAC distinction
  if cryptographic guarantees are discussed.

