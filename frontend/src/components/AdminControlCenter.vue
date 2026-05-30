<script setup>
import { computed } from 'vue';

const props = defineProps({
  overview: { type: Object, default: () => ({}) },
  policy: { type: Object, default: () => ({}) },
  auditStats: { type: Object, default: () => ({}) },
  workspaceId: { type: String, default: 'default' },
  projectId: { type: String, default: 'default' },
  retentionDays: { type: [Number, String], default: 30 },
  dryRunMode: { type: String, default: 'rag' },
  refreshing: { type: Boolean, default: false },
  notice: { type: String, default: '' },
});

const emit = defineEmits(['refresh']);

const tenantName = computed(
  () =>
    props.overview?.workspace?.name ||
    props.overview?.tenant?.name ||
    props.overview?.tenant_name ||
    props.overview?.workspace?.id ||
    props.workspaceId ||
    'Default tenant',
);

const projectName = computed(
  () => props.overview?.project?.name || props.overview?.project_name || props.overview?.project_id || props.projectId || 'Default project',
);
const workspaceLabel = computed(
  () => props.workspaceId || props.overview?.workspace?.id || props.overview?.workspace_id || props.policy?.workspace_id || 'default',
);
const projectLabel = computed(
  () => props.projectId || props.overview?.project?.id || props.overview?.project_id || props.policy?.project_id || 'default',
);
const environmentLabel = computed(() => props.overview?.environment || 'local runtime');
const systemStatus = computed(() => props.overview?.status || 'unknown');
const statusClass = computed(() => `status-${systemStatus.value}`);
const serviceLabel = computed(() => [props.overview?.service || 'guardflow', props.overview?.version].filter(Boolean).join(' '));
const policyName = computed(() => props.policy?.name || props.overview?.policy?.name || 'Runtime policy');
const policyVersion = computed(
  () => props.policy?.policy_version || props.overview?.policy?.policy_version || props.policy?.rule_version || 'fixture',
);
const policyState = computed(() => props.policy?.status || props.overview?.policy?.status || 'active');
const totalAudits = computed(() => props.auditStats?.total_sessions || props.auditStats?.total || 0);

const averageRisk = computed(() => {
  const risk = Number(props.auditStats?.risk?.average || 0);
  if (!Number.isFinite(risk)) return '0';
  return risk > 1 ? risk.toFixed(risk % 1 ? 1 : 0) : `${Math.round(risk * 100)}%`;
});

const retentionLabel = computed(() => {
  const days = Number(props.retentionDays || props.policy?.retention?.days || props.overview?.audit?.retention_days || 30);
  return `${days} days`;
});

const generatedLabel = computed(() => {
  if (!props.overview?.generated_at) return 'Awaiting status';
  return new Date(props.overview.generated_at).toLocaleString();
});

const systemItems = computed(() => [
  {
    label: 'Workspace',
    value: workspaceLabel.value,
    detail: 'audit isolation header',
  },
  {
    label: 'Project',
    value: projectLabel.value,
    detail: projectName.value,
  },
  {
    label: 'Database',
    value: props.overview?.checks?.database?.ok ? 'Ready' : 'Check',
    detail: props.overview?.checks?.database?.database_url || props.overview?.checks?.database?.error || 'audit store',
  },
  {
    label: 'Auth',
    value: props.overview?.checks?.auth?.enabled ? 'Token' : 'Local',
    detail: 'Bearer / GuardFlow token',
  },
  {
    label: 'Raw audit',
    value: props.overview?.checks?.privacy?.audit_persist_raw ? 'On' : 'Off',
    detail: props.overview?.checks?.privacy?.audit_persist_raw ? 'raw payload persisted' : 'privacy-minimized',
  },
]);
</script>

<template>
  <section class="admin-command-center" aria-label="Workspace, policy, and system entry points">
    <aside class="tenant-rail" :class="statusClass">
      <div class="tenant-heading">
        <span class="tenant-mark">GF</span>
        <div>
          <span class="eyebrow">Workspace</span>
          <h2>{{ tenantName }}</h2>
          <p>{{ projectName }} · {{ environmentLabel }} · {{ serviceLabel }}</p>
        </div>
      </div>

      <dl class="tenant-summary">
        <dt>Workspace</dt>
        <dd>{{ workspaceLabel }}</dd>
        <dt>Project</dt>
        <dd>{{ projectLabel }}</dd>
        <dt>System</dt>
        <dd>{{ systemStatus.toUpperCase() }}</dd>
        <dt>Active policy</dt>
        <dd>{{ policyVersion }}</dd>
        <dt>Audit risk</dt>
        <dd>{{ averageRisk }}</dd>
        <dt>Retention</dt>
        <dd>{{ retentionLabel }}</dd>
      </dl>

      <button class="secondary-button full-width" type="button" :disabled="refreshing" @click="emit('refresh')">
        {{ refreshing ? 'Refreshing...' : 'Refresh Workspace Context' }}
      </button>
      <p class="tenant-updated">{{ notice || `Updated ${generatedLabel}` }}</p>
    </aside>

    <div class="ops-entry-grid">
      <a class="ops-entry-card" href="#system-status">
        <span>Workspace</span>
        <strong>{{ workspaceLabel }}</strong>
        <small>{{ tenantName }}</small>
      </a>

      <a class="ops-entry-card" href="#policy-profile">
        <span>Project</span>
        <strong>{{ projectLabel }}</strong>
        <small>{{ projectName }}</small>
      </a>

      <a class="ops-entry-card" href="#policy-profile">
        <span>Active policy</span>
        <strong>{{ policyName }}</strong>
        <small>{{ policyState }} · {{ policyVersion }}</small>
      </a>

      <a class="ops-entry-card" href="#audit-analytics">
        <span>Audit stats</span>
        <strong>{{ totalAudits }}</strong>
        <small>avg risk {{ averageRisk }}</small>
      </a>

      <a class="ops-entry-card action-entry" href="#retention-governance">
        <span>Retention</span>
        <strong>{{ retentionLabel }}</strong>
        <small>dry-run before cleanup</small>
      </a>

      <a class="ops-entry-card action-entry" href="#policy-dry-run">
        <span>Dry-run</span>
        <strong>{{ dryRunMode.toUpperCase() }}</strong>
        <small>evaluate without audit writes</small>
      </a>

      <div class="ops-health-strip">
        <div v-for="item in systemItems" :key="item.label">
          <span>{{ item.label }}</span>
          <strong>{{ item.value }}</strong>
          <small>{{ item.detail }}</small>
        </div>
      </div>
    </div>
  </section>
</template>
