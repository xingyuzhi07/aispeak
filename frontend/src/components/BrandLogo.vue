<script setup lang="ts">
defineProps<{ inverse?: boolean; compact?: boolean }>()
</script>

<template>
  <div class="brand" :class="{ 'brand--inverse': inverse }" aria-label="AISpeak爱说">
    <svg class="brand__mark" viewBox="0 0 40 40" fill="none" aria-hidden="true">
      <path d="M9 6.5h17.5A7.5 7.5 0 0 1 34 14v10a7.5 7.5 0 0 1-7.5 7.5H20l-8.5 5v-5.4A7.5 7.5 0 0 1 6 24V14a7.5 7.5 0 0 1 3-7.5Z" fill="currentColor"/>
      <path d="M13 19v3M18 15v11M23 12v17M28 17v7" stroke="var(--brand-mark-line, #DDF66F)" stroke-width="2.4" stroke-linecap="round"/>
    </svg>
    <span v-if="!compact" class="brand__word">AISpeak<span>爱说</span></span>
  </div>
</template>

<style scoped>
.brand { display: inline-flex; align-items: center; gap: 10px; color: var(--forest); }
.brand__mark { width: 35px; height: 35px; flex: 0 0 auto; }
.brand__word { color: var(--ink); font-size: 20px; font-weight: 780; letter-spacing: -0.7px; }
.brand__word span { margin-left: 3px; font-weight: 650; }
.brand--inverse { --brand-mark-line: var(--forest); color: var(--lime); }
.brand--inverse .brand__word { color: white; }
</style>
