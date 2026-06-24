<script setup>
import { computed, onMounted, ref, watch } from 'vue';
import { deleteAudit, exportAuditJson, fetchAuditDetail, fetchAudits } from '../api/client';
import FlowGraph from '../components/FlowGraph.vue';
import MetricCard from '../components/MetricCard.vue';
import RiskGauge from '../components/RiskGauge.vue';

const audits = ref([]);
const activeId = ref('');
const detail = ref(null);
const loading = ref(true);
const refreshing = ref(false);
const exporting = ref(false);
const deleting = ref(false);
const notice = ref('');
const actionFilter = ref('all');
const sourceFilter = ref('all');
const riskFilter = ref('all');

const filterOptions = computed(() => ({
  actions: Array.from(new Set(audits.value.map((audit) => audit.action).filter(Boolean))),
  sources: Array.from(new Set(audits.value.map((audit) => audit.mode).filter(Boolean))),
}));

const filteredAudits = computed(() =>
  audits.value.filter((audit) => {
    const actionMatch = actionFilter.value === 'all' || audit.action === actionFilter.value;
    const sourceMatch = sourceFilter.value === 'all' || audit.mode === sourceFilter.value;
    const riskMatch =
      riskFilter.value === 'all' ||
      (riskFilter.value === 'critical' && audit.riskScore >= 0.75) ||
      (riskFilter.value === 'elevated' && audit.riskScore >= 0.45 && audit.riskScore < 0.75) ||
      (riskFilter.value === 'controlled' && audit.riskScore < 0.45);
    return actionMatch && sourceMatch && riskMatch;
  }),
);

onMounted(async () => {
  await refreshAudits();
});

async function refreshAudits() {
  loading.value = true;
  notice.value = '';
  audits.value = await fetchAudits({
    action: actionFilter.value,
    source: sourceFilter.value,
    minRisk: riskFilter.value === 'critical' ? 75 : riskFilter.value === 'elevated' ? 45 : null,
  });
  activeId.value = filteredAudits.value[0]?.id || audits.value[0]?.id || '';
  loading.value = false;
}

watch(activeId, async (id) => {
  if (!id) {
    detail.value = null;
    return;
  }

  detail.value = await fetchAuditDetail(id);
});

watch(filteredAudits, (list) => {
  if (!list.length) {
    activeId.value = '';
    return;
  }

  if (!list.some((audit) => audit.id === activeId.value)) {
    activeId.value = list[0].id;
  }
});

watch([actionFilter, sourceFilter, riskFilter], async () => {
  await refreshList();
});

const activeAudit = computed(() => audits.value.find((audit) => audit.id === activeId.value));

async function refreshList() {
  refreshing.value = true;
  try {
    await refreshAudits();
  } finally {
    refreshing.value = false;
  }
}

async function downloadActiveAudit() {
  if (!activeId.value) return;

  exporting.value = true;
  notice.value = '';

  try {
    const exportPayload = await exportAuditJson(activeId.value, detail.value);
    const content = JSON.stringify(
      {
        exportedAt: new Date().toISOString(),
        source: exportPayload.source,
        audit: exportPayload.data,
      },
      null,
      2,
    );
    const blob = new Blob([content], { type: 'application/json' });
    const url = URL.createObjectURL(blob);
    const link = document.createElement('a');
    link.href = url;
    link.download = exportPayload.filename;
    link.style.display = 'none';
    document.body.appendChild(link);
    link.click();
    link.remove();
    window.setTimeout(() => URL.revokeObjectURL(url), 1000);
    notice.value =
      exportPayload.source === 'backend'
        ? 'Downloaded backend audit export.'
        : 'Downloaded normalized audit snapshot.';
  } finally {
    exporting.value = false;
  }
}

async function deleteActiveAudit() {
  if (!activeId.value) return;
  if (!window.confirm(`Delete audit ${activeId.value}? This will remove its stored trace.`)) return;

  deleting.value = true;
  notice.value = '';
  try {
    await deleteAudit(activeId.value);
    notice.value = 'Audit deleted from the retention store.';
    await refreshList();
  } finally {
    deleting.value = false;
  }
}
</script>

<template>
  <section class="page-header">
    <span class="eyebrow">Audit Center</span>
    <h1>Trace every detection decision from payload to policy action.</h1>
  </section>

  <section class="audit-toolbar">
    <div class="filter-group">
      <label>
        <span>Action</span>
        <select v-model="actionFilter">
          <option value="all">All actions</option>
          <option v-for="action in filterOptions.actions" :key="action" :value="action">
            {{ action.toUpperCase() }}
          </option>
        </select>
      </label>
      <label>
        <span>Source</span>
        <select v-model="sourceFilter">
          <option value="all">All sources</option>
          <option v-for="source in filterOptions.sources" :key="source" :value="source">
            {{ source.toUpperCase() }}
          </option>
        </select>
      </label>
      <label>
        <span>Risk</span>
        <select v-model="riskFilter">
          <option value="all">All risk levels</option>
          <option value="critical">Critical</option>
          <option value="elevated">Elevated</option>
          <option value="controlled">Controlled</option>
        </select>
      </label>
    </div>

    <div class="audit-actions">
      <button class="secondary-button" type="button" :disabled="refreshing" @click="refreshList">
        {{ refreshing ? 'Refreshing...' : 'Refresh' }}
      </button>
      <button class="primary-button" type="button" :disabled="exporting || !detail" @click="downloadActiveAudit">
        {{ exporting ? 'Exporting...' : 'Export JSON' }}
      </button>
      <button class="secondary-button" type="button" :disabled="deleting || !detail" @click="deleteActiveAudit">
        {{ deleting ? 'Deleting...' : 'Delete' }}
      </button>
    </div>
  </section>

  <section class="audit-layout">
    <aside class="audit-list" aria-label="Audit traces">
      <div v-if="loading" class="empty-state">Loading audit traces...</div>
      <div v-else-if="!filteredAudits.length" class="empty-state">
        No audits match the current filters.
      </div>
      <button
        v-for="audit in filteredAudits"
        :key="audit.id"
        type="button"
        :class="{ active: audit.id === activeId }"
        @click="activeId = audit.id"
      >
        <strong>{{ audit.title }}</strong>
        <small>{{ audit.mode.toUpperCase() }} • {{ audit.action.toUpperCase() }}</small>
        <span>{{ new Date(audit.createdAt).toLocaleString() }}</span>
      </button>
    </aside>

    <article v-if="detail" class="audit-detail">
      <div class="audit-title-row">
        <div>
          <span class="eyebrow">{{ activeAudit?.mode?.toUpperCase() || detail.mode?.toUpperCase() }}</span>
          <h2>{{ detail.title }}</h2>
          <p class="muted" v-if="notice">{{ notice }}</p>
        </div>
        <RiskGauge :score="detail.riskScore" :action="detail.action" />
      </div>

      <dl class="trace-list compact">
        <dt>Request ID</dt>
        <dd>{{ detail.requestId || 'n/a' }}</dd>
        <dt>Session ID</dt>
        <dd>{{ detail.id }}</dd>
        <dt>Created</dt>
        <dd>{{ new Date(detail.createdAt).toLocaleString() }}</dd>
        <dt>Action</dt>
        <dd>{{ detail.action.toUpperCase() }}</dd>
        <dt>Policy</dt>
        <dd>{{ detail.policyVersion || 'n/a' }}</dd>
        <dt>Rules</dt>
        <dd>{{ detail.ruleVersion || 'n/a' }}</dd>
        <dt>Payload</dt>
        <dd>{{ detail.payloadHash || 'n/a' }}</dd>
      </dl>

      <div class="metrics-grid compact-grid">
        <MetricCard label="Sensitive" :value="detail.stats?.sensitive || 0" tone="red" />
        <MetricCard label="Injection" :value="detail.stats?.injection || 0" tone="amber" />
        <MetricCard label="Masked" :value="detail.stats?.masked || 0" tone="green" />
        <MetricCard label="Tool Calls" :value="detail.stats?.toolCalls || 0" />
      </div>

      <section v-if="detail.detection" class="content-band compact-band">
        <div class="section-heading compact">
          <span class="eyebrow">TCRG Gate</span>
        </div>
        <div class="policy-table wide">
          <div>
            <span>Confidence</span>
            <strong>{{ Math.round((detail.detection.confidence || 0) * 100) }}%</strong>
          </div>
          <div>
            <span>Review</span>
            <strong>{{ detail.detection.review_required ? 'required' : 'skipped' }}</strong>
          </div>
          <div>
            <span>Graph Risk</span>
            <strong>{{ detail.riskGraph?.aggregate_risk || 0 }}</strong>
          </div>
          <div>
            <span>Path Risk</span>
            <strong>{{ detail.riskGraph?.path_risk || 0 }}</strong>
          </div>
        </div>
      </section>

      <section class="timeline">
        <div class="section-heading compact">
          <span class="eyebrow">Timeline</span>
        </div>
        <div v-for="item in detail.timeline" :key="`${item.at}-${item.label}`" class="timeline-item">
          <time>{{ item.at }}</time>
          <div>
            <strong>{{ item.label }}</strong>
            <p>{{ item.detail }}</p>
          </div>
        </div>
      </section>

      <section class="evidence-grid">
        <article v-for="item in detail.evidence" :key="item.title" class="evidence-card">
          <span :class="['severity', item.severity]">{{ item.severity }}</span>
          <strong>{{ item.title }}</strong>
          <p>{{ item.body }}</p>
        </article>
      </section>

      <div class="graph-grid">
        <FlowGraph title="Data-flow graph" :edges="detail.dataFlow || []" />
        <FlowGraph title="Tool-call graph" :edges="detail.toolGraph || []" />
      </div>

      <FlowGraph v-if="detail.riskGraphEdges?.length" title="Contextual RiskGraph" :edges="detail.riskGraphEdges" />

      <section v-if="detail.fingerprintTraces?.length" class="evidence-grid">
        <article v-for="trace in detail.fingerprintTraces" :key="trace.fingerprint_id" class="evidence-card">
          <span class="severity high">{{ trace.raw_type }}</span>
          <strong>{{ trace.leakage_path?.join(' -> ') }}</strong>
          <p>{{ trace.fingerprint_id }}</p>
        </article>
      </section>
    </article>
  </section>
</template>
