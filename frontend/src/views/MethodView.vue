<script setup>
const methodSteps = [
  {
    title: 'Trust-boundary DataObjects',
    signal: 'source_type / trust_level / stage',
    detail: 'Inputs, RAG chunks, model outputs, and tool arguments enter one typed runtime object model before detection.',
  },
  {
    title: 'Confidence-gated two-stage detection',
    signal: 'rule / format / entropy / context',
    detail: 'Fast local detectors score confidence first; uncertain or boundary-risk samples trigger deterministic MockReviewer review.',
  },
  {
    title: 'Contextual RiskGraph',
    signal: 'nodes / edges / path risk',
    detail: 'Runtime evidence is aggregated across prompt inclusion, data flow, fingerprint match, policy trigger, and tool-call edges.',
  },
  {
    title: 'Sensitive fingerprint propagation',
    signal: 'exact SHA256 / fuzzy n-gram',
    detail: 'Synthetic sensitive fragments are traced from user or retrieval sources into model output and Agent tool parameters.',
  },
  {
    title: 'Agent tool policy firewall',
    signal: 'allow / confirm / mask / block',
    detail: 'Simulated email, HTTP, file-write, and shell tools are gated without real egress or dangerous execution.',
  },
];

const innovationClaims = [
  '可信边界感知的数据对象建模',
  '双阶段置信门控与上下文风险图谱检测',
  '面向 Agent 的敏感数据流追踪与工具防火墙',
];
</script>

<template>
  <section class="page-header">
    <span class="eyebrow">GuardFlow-TCRG</span>
    <h1>可信边界感知的上下文风险图谱运行时防护方法</h1>
  </section>

  <section class="method-layout">
    <article v-for="(step, index) in methodSteps" :key="step.title" class="method-card">
      <span class="method-index">{{ String(index + 1).padStart(2, '0') }}</span>
      <strong>{{ step.title }}</strong>
      <small>{{ step.signal }}</small>
      <p>{{ step.detail }}</p>
    </article>
  </section>

  <section class="content-band two-column">
    <div>
      <span class="eyebrow">Paper Claims</span>
      <h2>Three method innovations map directly to implementation evidence.</h2>
    </div>
    <div class="policy-table">
      <div v-for="claim in innovationClaims" :key="claim">
        <span>Innovation</span>
        <strong>{{ claim }}</strong>
      </div>
    </div>
  </section>
</template>
