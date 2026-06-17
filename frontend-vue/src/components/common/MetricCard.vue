<template>
  <el-card shadow="hover" class="metric-card">
    <div class="metric-label">{{ label }}</div>
    <div class="metric-value">{{ value }}</div>
    <div v-if="detail" class="metric-detail">{{ detail }}</div>
  </el-card>
</template>

<script setup lang="ts">
defineProps<{
  label: string
  value: string
  detail?: string
}>()
</script>

<style scoped>
.metric-card {
  text-align: center;
}

.metric-label {
  font-size: 14px;
  color: #6b7280;
  margin-bottom: 4px;
}

.metric-value {
  font-size: 28px;
  font-weight: 700;
  color: #1f2937;
}

.metric-detail {
  font-size: 12px;
  color: #9ca3af;
  margin-top: 4px;
  word-break: break-all;
}
</style>
