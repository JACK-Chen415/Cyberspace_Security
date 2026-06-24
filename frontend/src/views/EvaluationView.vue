<script setup>
import { computed, onMounted, ref } from 'vue';
import { fetchEvaluationMetrics } from '../api/client';
import MetricCard from '../components/MetricCard.vue';

const metrics = ref(null);
const loading = ref(true);

onMounted(async () => {
  metrics.value = await fetchEvaluationMetrics();
  loading.value = false;
});

const confusionTotal = computed(() => {
  const c = metrics.value?.confusion || {};
  return Number(c.tp || 0) + Number(c.fp || 0) + Number(c.tn || 0) + Number(c.fn || 0);
});

function percent(value) {
  return `${Math.round(Number(value || 0) * 100)}%`;
}
</script>

<template>
  <section class="page-header">
    <span class="eyebrow">Evaluation</span>
    <h1>Model and policy metrics when the backend exposes benchmark results.</h1>
  </section>

  <div v-if="loading" class="empty-state">Loading evaluation metrics...</div>

  <template v-else-if="metrics">
    <section class="metrics-grid">
      <MetricCard label="Precision" :value="percent(metrics.precision)" />
      <MetricCard label="Recall" :value="percent(metrics.recall)" tone="green" />
      <MetricCard label="F1 Score" :value="percent(metrics.f1)" tone="amber" />
      <MetricCard label="P95 Latency" :value="`${metrics.latencyP95}ms`" tone="red" />
      <MetricCard label="Backend Mode" :value="metrics.backendMode || 'unknown'" />
      <MetricCard label="Leak Blocking" :value="percent(metrics.leakageBlockingRate)" tone="green" />
      <MetricCard label="Tool Misallow" :value="percent(metrics.toolMisallowRate)" tone="red" />
      <MetricCard label="LLM Review" :value="percent(metrics.llmReviewRatio)" tone="amber" />
    </section>

    <section class="evaluation-layout">
      <div class="confusion-panel">
        <div class="section-heading compact">
          <span class="eyebrow">Confusion Matrix</span>
          <h2>{{ metrics.samples }} samples</h2>
        </div>
        <div class="matrix">
          <div></div>
          <strong>Predicted Risk</strong>
          <strong>Predicted Safe</strong>
          <strong>Actual Risk</strong>
          <span>TP {{ metrics.confusion.tp }}</span>
          <span>FN {{ metrics.confusion.fn }}</span>
          <strong>Actual Safe</strong>
          <span>FP {{ metrics.confusion.fp }}</span>
          <span>TN {{ metrics.confusion.tn }}</span>
        </div>
        <p class="muted">{{ confusionTotal }} labeled cases visualized from backend or demo data.</p>
      </div>

      <div class="slice-panel">
        <div class="section-heading compact">
          <span class="eyebrow">Detector Slices</span>
        </div>
        <div v-for="slice in metrics.slices" :key="slice.name" class="slice-row">
          <span>{{ slice.name }}</span>
          <div class="bar"><i :style="{ width: percent(slice.score) }"></i></div>
          <strong>{{ percent(slice.score) }}</strong>
        </div>
      </div>
    </section>

    <section v-if="metrics.ablations?.length" class="content-band">
      <div class="section-heading compact">
        <span class="eyebrow">Ablations</span>
      </div>
      <div class="policy-table wide">
        <div v-for="item in metrics.ablations" :key="item.mode">
          <span>{{ item.mode }}</span>
          <strong>F1 {{ percent(item.f1) }}</strong>
          <small>Block {{ percent(item.leakage_blocking_rate) }} / P95 {{ Math.round(item.p95_latency_ms || 0) }}ms</small>
        </div>
      </div>
    </section>
  </template>
</template>
