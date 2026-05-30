<script setup>
import MetricCard from '../components/MetricCard.vue';

defineProps({
  navigate: { type: Function, required: true },
  systemStatus: { type: Object, default: () => ({}) },
  workspaceId: { type: String, default: 'default' },
});

const capabilities = [
  'Prompt injection detection for RAG and agent workflows',
  'Sensitive data discovery, masking, and evidence capture',
  'Tool-call policy gates with audit-ready decision traces',
  'Evaluation metrics for competition demos and regression checks',
];

const architecture = [
  ['User input', 'Precheck'],
  ['Precheck', 'Retriever / Agent'],
  ['Retriever / Agent', 'Policy engine'],
  ['Policy engine', 'Masking'],
  ['Masking', 'Audit trace'],
];
</script>

<template>
  <section class="hero-section">
    <div class="hero-copy">
      <span class="eyebrow">Runtime security gateway</span>
      <h1>GuardFlow secures RAG and agent pipelines before unsafe context escapes.</h1>
      <p>
        A control plane for testing prompts, tracing policy decisions, governing audit data, and
        presenting measurable AI application security controls.
      </p>
      <div class="hero-actions">
        <button class="primary-button" type="button" @click="navigate('/workbench')">
          Open Workbench
        </button>
        <button class="secondary-button" type="button" @click="navigate('/demo')">
          Run Demo Scenarios
        </button>
      </div>
    </div>

    <div class="hero-radar" aria-label="GuardFlow signal map">
      <div class="radar-grid"></div>
      <span class="radar-dot dot-a"></span>
      <span class="radar-dot dot-b"></span>
      <span class="radar-dot dot-c"></span>
      <div class="radar-core">
        <strong>GuardFlow</strong>
        <small>detect • mask • audit</small>
      </div>
    </div>
  </section>

  <section class="metrics-grid">
    <MetricCard label="Controls" value="4" detail="RAG, agent, PII, audit" />
    <MetricCard label="Demo Paths" value="5" tone="green" detail="one-click scenarios" />
    <MetricCard label="Policy Actions" value="4" tone="amber" detail="allow, confirm, mask, block" />
    <MetricCard label="Backend" value="Proxy" tone="red" detail="OpenAI-compatible facade" />
  </section>

  <section class="status-band">
    <div>
      <span class="eyebrow">Runtime Status</span>
      <h2>{{ systemStatus.label || 'Checking' }} API connection</h2>
      <p class="muted">{{ systemStatus.summary || 'Health and readiness probes are loading.' }}</p>
      <p class="muted">Workspace {{ workspaceId }}</p>
    </div>
    <div class="status-grid">
      <article>
        <span>Health</span>
        <strong>{{ systemStatus.health?.ok ? 'PASS' : 'FALLBACK' }}</strong>
        <small>{{ systemStatus.health?.status || 'n/a' }} / {{ systemStatus.health?.latencyMs ?? '-' }}ms</small>
      </article>
      <article>
        <span>Readiness</span>
        <strong>{{ systemStatus.ready?.ok ? 'READY' : 'WAITING' }}</strong>
        <small>{{ systemStatus.ready?.status || 'n/a' }} / {{ systemStatus.ready?.latencyMs ?? '-' }}ms</small>
      </article>
      <article>
        <span>Auth</span>
        <strong>{{ systemStatus.authConfigured ? 'TOKEN' : 'NONE' }}</strong>
        <small>VITE_GUARDFLOW_API_TOKEN</small>
      </article>
    </div>
  </section>

  <section class="content-band">
    <div class="section-heading">
      <span class="eyebrow">Capabilities</span>
      <h2>Built for a judge-facing security story</h2>
    </div>
    <div class="capability-grid">
      <article v-for="item in capabilities" :key="item" class="capability-card">
        <span class="card-icon">✦</span>
        <p>{{ item }}</p>
      </article>
    </div>
  </section>

  <section class="content-band two-column">
    <div>
      <span class="eyebrow">Architecture Flow</span>
      <h2>Every response is routed through policy and evidence collection.</h2>
      <p class="muted">
        GuardFlow visualizes where the gateway intercepts unsafe instructions, sensitive fields, and
        tool calls so the full control loop is easy to explain during a live demo.
      </p>
    </div>
    <div class="architecture-flow">
      <template v-for="(edge, index) in architecture" :key="edge.join('-')">
        <span>{{ edge[0] }}</span>
        <b>→</b>
        <span>{{ edge[1] }}</span>
        <i v-if="index < architecture.length - 1"></i>
      </template>
    </div>
  </section>
</template>
