<template>
  <span class="status-dot-wrapper">
    <span :class="['dot', `dot--${state}`]" />
    <span class="label">{{ label }}</span>
  </span>
</template>

<script setup lang="ts">
defineProps<{
  state: 'idle' | 'running' | 'error'
  label: string
}>()
</script>

<style scoped>
.status-dot-wrapper {
  display: inline-flex;
  align-items: center;
  gap: 6px;
}

.dot {
  width: 12px;
  height: 12px;
  border-radius: 50%;
  display: inline-block;
}

.dot--idle { background-color: #9ca3af; }
.dot--running { background-color: #22c55e; animation: pulse 1.5s infinite; }
.dot--error { background-color: #ef4444; }

@keyframes pulse {
  0%, 100% { opacity: 1; }
  50% { opacity: 0.4; }
}

.label {
  font-size: 14px;
  color: #4b5563;
}
</style>
