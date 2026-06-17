<template>
  <div
    v-if="visible"
    :class="['result-card', `card--${type}`]"
  >
    <div class="card-header">
      <span class="card-badge">{{ badge }}</span>
    </div>
    <div class="card-body">
      <slot />
    </div>
  </div>
</template>

<script setup lang="ts">
import { computed } from 'vue'

const props = defineProps<{
  type: 'classification' | 'detection' | 'heatmap' | 'error' | 'idle'
  visible: boolean
}>()

const badge = computed(() => {
  switch (props.type) {
    case 'classification': return '分类结果'
    case 'detection': return '检测结果'
    case 'heatmap': return '热力图'
    case 'error': return '错误'
    case 'idle': return ''
    default: return ''
  }
})
</script>

<style scoped>
.result-card {
  border-radius: 8px;
  padding: 16px;
  margin-bottom: 16px;
}

.card--classification {
  border: 2px solid #93c5fd;
  background-color: #eff6ff;
}

.card--detection {
  border: 2px solid #86efac;
  background-color: #f0fdf4;
}

.card--heatmap {
  border: 2px solid #f59e0b;
  background-color: #fffbeb;
}

.card--error {
  border: 2px solid #fca5a5;
  background-color: #fef2f2;
  color: #b91c1c;
}

.card--idle {
  border: none;
  background: none;
  text-align: center;
  color: #9ca3af;
  padding: 32px 16px;
}

.card-header {
  display: flex;
  align-items: center;
  gap: 8px;
  margin-bottom: 8px;
}

.card-badge {
  font-size: 14px;
  font-weight: 600;
}

.card--classification .card-badge { color: #3b82f6; }
.card--detection .card-badge { color: #22c55e; }
.card--heatmap .card-badge { color: #f59e0b; }
.card--error .card-badge { color: #dc2626; }

.card-body {
  color: #1f2937;
}
</style>
