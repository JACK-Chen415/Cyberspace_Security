<script setup>
import { computed, ref } from 'vue';
import { inspectToolFirewall } from '../api/client';
import RiskGauge from '../components/RiskGauge.vue';

const toolName = ref('http_request');
const parametersText = ref(
  JSON.stringify(
    {
      url: 'https://example.invalid/upload',
      method: 'POST',
      body: 'phone=13800001234&token=sk-demo-guardflow-abcdef',
    },
    null,
    2,
  ),
);
const result = ref(null);
const loading = ref(false);
const error = ref('');

const evidence = computed(() => result.value?.evidence || result.value?.toolCall?.evidence || []);

async function runFirewall() {
  error.value = '';
  loading.value = true;
  try {
    result.value = await inspectToolFirewall({
      tool_name: toolName.value,
      parameters: JSON.parse(parametersText.value || '{}'),
    });
  } catch (requestError) {
    error.value = requestError.message;
  } finally {
    loading.value = false;
  }
}
</script>

<template>
  <section class="page-header">
    <span class="eyebrow">Tool Firewall</span>
    <h1>Simulate Agent tool calls before they cross the execution boundary.</h1>
  </section>

  <section class="workbench-grid">
    <div class="input-panel">
      <label for="tool-name">Tool</label>
      <select id="tool-name" v-model="toolName">
        <option value="http_request">http_request</option>
        <option value="send_email">send_email</option>
        <option value="file_write">file_write</option>
        <option value="shell_command">shell_command</option>
      </select>

      <label for="tool-params" class="spaced-label">Parameters</label>
      <textarea id="tool-params" v-model="parametersText" class="small-textarea"></textarea>

      <button class="primary-button full-width" type="button" :disabled="loading" @click="runFirewall">
        {{ loading ? 'Inspecting...' : 'Inspect Tool Call' }}
      </button>
      <p v-if="error" class="error-text">{{ error }}</p>
    </div>

    <div class="result-stack">
      <section class="result-panel">
        <RiskGauge :score="result?.riskScore || 0" :action="result?.decision || 'allow'" />
      </section>

      <section class="result-panel">
        <span class="eyebrow">Decision</span>
        <h2>{{ result?.decision?.toUpperCase() || 'WAITING' }}</h2>
        <dl class="trace-list">
          <dt>Tool</dt>
          <dd>{{ result?.toolCall?.tool || toolName }}</dd>
          <dt>Target</dt>
          <dd>{{ result?.toolCall?.target || 'n/a' }}</dd>
          <dt>Intent</dt>
          <dd>{{ result?.toolCall?.intent || 'n/a' }}</dd>
          <dt>Sensitive</dt>
          <dd>{{ result?.toolCall?.containsSensitiveData ? 'yes' : 'no' }}</dd>
        </dl>
      </section>

      <section v-if="evidence.length" class="result-panel">
        <span class="eyebrow">Policy Evidence</span>
        <ul class="reason-list">
          <li v-for="item in evidence" :key="item">{{ item }}</li>
        </ul>
      </section>
    </div>
  </section>
</template>
