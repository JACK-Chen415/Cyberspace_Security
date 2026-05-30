<script setup>
import { computed } from 'vue';

const props = defineProps({
  score: { type: Number, default: 0 },
  action: { type: String, default: 'allow' },
});

const percent = computed(() => Math.round(Math.max(0, Math.min(1, props.score)) * 100));
const label = computed(() => {
  if (percent.value >= 75) return 'Critical';
  if (percent.value >= 45) return 'Elevated';
  return 'Controlled';
});
</script>

<template>
  <div class="risk-gauge" :style="{ '--risk': `${percent}%` }">
    <div class="gauge-ring">
      <span>{{ percent }}</span>
      <small>risk</small>
    </div>
    <div>
      <strong>{{ label }}</strong>
      <p>{{ action.toUpperCase() }} recommended by policy engine</p>
    </div>
  </div>
</template>
