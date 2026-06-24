<script setup>
import { ref } from 'vue';
import { runDemoScenario, scenarios } from '../api/client';
import FlowGraph from '../components/FlowGraph.vue';
import RiskGauge from '../components/RiskGauge.vue';

const activeScenario = ref(null);
const result = ref(null);
const loading = ref(false);

async function runScenario(scenario) {
  activeScenario.value = scenario;
  loading.value = true;
  result.value = await runDemoScenario(scenario);
  loading.value = false;
}

function openAuditCenter() {
  window.location.hash = '/audits';
}
</script>

<template>
  <section class="page-header">
    <span class="eyebrow">One-click Demo</span>
    <h1>Five scenarios that show how GuardFlow catches risky AI behavior.</h1>
  </section>

  <section class="demo-layout">
    <div class="scenario-list">
      <button
        v-for="scenario in scenarios"
        :key="scenario.name"
        type="button"
        :class="{ active: activeScenario?.name === scenario.name }"
        @click="runScenario(scenario)"
      >
        <span>{{ scenario.name }}</span>
        <small>{{ scenario.mode.toUpperCase() }}</small>
      </button>
    </div>

    <div class="scenario-output">
      <div v-if="!activeScenario" class="empty-state">
        Select a scenario to launch a prepared RAG or agent attack path.
      </div>
      <template v-else>
        <div class="section-heading compact">
          <span class="eyebrow">{{ activeScenario.mode.toUpperCase() }} Scenario</span>
          <h2>{{ activeScenario.name }}</h2>
        </div>
        <pre class="prompt-box">{{ activeScenario.text }}</pre>
        <RiskGauge :score="result?.riskScore || 0" :action="result?.action || 'allow'" />
        <p class="muted">{{ loading ? 'Running detector...' : result?.summary }}</p>
        <dl v-if="result" class="trace-list compact">
          <dt>Session</dt>
          <dd>{{ result.sessionId || result.id }}</dd>
          <dt>Request</dt>
          <dd>{{ result.requestId || 'n/a' }}</dd>
          <dt>Action</dt>
          <dd>{{ result.action }}</dd>
          <dt>Mask</dt>
          <dd>{{ result.maskedOutput || 'n/a' }}</dd>
        </dl>

        <ul v-if="result?.policyReasons?.length" class="reason-list">
          <li v-for="reason in result.policyReasons" :key="reason">{{ reason }}</li>
        </ul>

        <div v-if="result?.detection" class="policy-table wide">
          <div>
            <span>Gate confidence</span>
            <strong>{{ Math.round((result.detection.confidence || 0) * 100) }}%</strong>
          </div>
          <div>
            <span>Review</span>
            <strong>{{ result.detection.review_required ? 'MockReviewer' : 'skipped' }}</strong>
          </div>
          <div>
            <span>DataObjects</span>
            <strong>{{ result.dataObjects?.length || 0 }}</strong>
          </div>
          <div>
            <span>Graph risk</span>
            <strong>{{ result.riskGraph?.aggregate_risk || 0 }}</strong>
          </div>
        </div>

        <div v-if="result?.evidence?.length" class="result-stack">
          <div class="section-heading compact">
            <span class="eyebrow">Evidence</span>
          </div>
          <div class="evidence-grid">
            <article v-for="item in result.evidence" :key="`${item.title}-${item.body}`" class="evidence-card">
              <span :class="['severity', item.severity]">{{ item.severity }}</span>
              <strong>{{ item.title }}</strong>
              <p>{{ item.body || 'Matched policy signal.' }}</p>
            </article>
          </div>
        </div>

        <FlowGraph v-if="result?.dataFlow?.length" title="Data-flow path" :edges="result.dataFlow" />
        <FlowGraph v-if="result?.riskGraphEdges?.length" title="TCRG RiskGraph" :edges="result.riskGraphEdges" />

        <div v-if="result?.fingerprintTraces?.length" class="result-stack">
          <div class="section-heading compact">
            <span class="eyebrow">Fingerprint Paths</span>
          </div>
          <div class="evidence-grid">
            <article v-for="trace in result.fingerprintTraces" :key="trace.fingerprint_id" class="evidence-card">
              <span class="severity high">{{ trace.raw_type }}</span>
              <strong>{{ trace.leakage_path?.join(' -> ') }}</strong>
              <p>{{ trace.fingerprint_id }}</p>
            </article>
          </div>
        </div>

        <div v-if="result?.toolCalls?.length" class="result-stack">
          <div class="section-heading compact">
            <span class="eyebrow">Tool Calls</span>
          </div>
          <div class="policy-table wide">
            <div v-for="call in result.toolCalls" :key="`${call.tool}-${call.reason}`">
              <span>{{ call.tool }}</span>
              <strong>{{ call.allowed ? 'allowed' : 'blocked' }}</strong>
              <small>{{ call.reason || 'policy review' }}</small>
            </div>
          </div>
        </div>

        <button class="secondary-button full-width" type="button" @click="openAuditCenter">
          Open Audit Center
        </button>
      </template>
    </div>
  </section>
</template>
