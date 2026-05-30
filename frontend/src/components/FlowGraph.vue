<script setup>
defineProps({
  title: { type: String, required: true },
  edges: { type: Array, default: () => [] },
});
</script>

<template>
  <section class="graph-panel">
    <div class="section-heading compact">
      <span class="eyebrow">{{ title }}</span>
    </div>
    <div class="flow-graph">
      <template v-for="(edge, index) in edges" :key="`${edge[0]}-${edge[1]}-${index}`">
        <span class="graph-node">{{ edge[0] }}</span>
        <span class="graph-edge">→</span>
        <span class="graph-node target">{{ edge[1] }}</span>
      </template>
    </div>
  </section>
</template>
