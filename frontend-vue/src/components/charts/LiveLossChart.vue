<template>
  <div class="chart-wrapper">
    <div ref="chartRef" class="chart-container" />
  </div>
</template>

<script setup lang="ts">
import { ref, nextTick } from 'vue'
import * as echarts from 'echarts'
import { useChart } from '@/composables/useChart'

const chartRef = ref<HTMLElement | null>(null)
const { initChart, updateChart, dispose } = useChart(chartRef)

const LIVE_COLOR = '#3b82f6'

// 模式：'advanced' | 'simple'
const mode = ref<'advanced' | 'simple'>('advanced')
const epochs = ref<number[][]>([])

// ---- 高级模式初始化 ----
function initAdvanced() {
  initChart({
    tooltip: {
      trigger: 'axis',
      valueFormatter: (val: unknown) => {
        if (val == null) return '-'
        return Number(val).toFixed(5)
      }
    },
    toolbox: {
      right: 10,
      top: 4,
      feature: { saveAsImage: { title: '保存', pixelRatio: 2 } }
    },
    grid: { left: 50, right: 30, top: 40, bottom: 55 },
    xAxis: {
      type: 'value',
      name: 'Epoch',
      minInterval: 1,
      splitLine: { show: false }
    },
    yAxis: {
      type: 'value',
      name: 'Loss',
      min: 0,
      splitLine: { lineStyle: { type: 'dashed', color: '#e5e7eb' } }
    },
    dataZoom: [{
      type: 'slider',
      start: 0,
      end: 100,
      height: 22,
      bottom: 30,
      borderColor: '#d1d5db',
      fillerColor: '#3b82f620',
      handleStyle: { color: LIVE_COLOR }
    }],
    series: [{
      name: 'train_loss',
      type: 'line',
      smooth: true,
      symbol: 'circle',
      symbolSize: 5,
      lineStyle: { width: 2, color: LIVE_COLOR },
      itemStyle: { color: LIVE_COLOR },
      areaStyle: {
        color: new echarts.graphic.LinearGradient(0, 0, 0, 1, [
          { offset: 0, color: LIVE_COLOR + '40' },
          { offset: 1, color: LIVE_COLOR + '08' }
        ])
      },
      data: []
    }],
    graphic: {
      type: 'text',
      left: 'center',
      top: 'middle',
      style: { text: '等待训练开始...', fill: '#999', fontSize: 14 }
    }
  })
}

// ---- 简洁模式初始化 ----
function initSimple() {
  initChart({
    title: {
      text: '训练 Loss 曲线',
      left: 'center',
      textStyle: { fontSize: 14, fontWeight: 600, color: '#374151' }
    },
    tooltip: { trigger: 'axis' },
    legend: { data: [], bottom: 0, textStyle: { fontSize: 11 } },
    grid: { left: 40, right: 20, top: 50, bottom: 30 },
    xAxis: { type: 'category', data: [] },
    yAxis: {
      type: 'value',
      splitLine: { lineStyle: { color: '#e5e7eb' } }
    },
    series: [],
    graphic: []
  })
}

// ---- 追加第 N 个 epoch 的损失 ----
function appendPoint(epoch: number, loss: number) {
  epochs.value.push([epoch, loss])
  const losses = epochs.value.map(d => d[1])
  const yMax = Math.max(...losses, 0.01) * 1.2

  updateChart({
    yAxis: { max: yMax },
    series: [{ data: [...epochs.value] }],
    graphic: undefined,
    dataZoom: epochs.value.length > 10 ? [{
      start: Math.max(0, 100 - (10 / epochs.value.length) * 100),
      end: 100
    }] : [{ start: 0, end: 100 }]
  })
}

// ---- 切换模式 ----
function toggleMode(newMode: 'advanced' | 'simple') {
  mode.value = newMode
  const saved = [...epochs.value]
  epochs.value = []
  if (newMode === 'simple') {
    initSimple()
    if (saved.length > 0) {
      updateChart({
        xAxis: { type: 'value', name: 'Epoch', minInterval: 1 },
        series: [{
          name: 'train_loss',
          type: 'line',
          smooth: true,
          symbol: 'circle',
          symbolSize: 5,
          lineStyle: { width: 2, color: LIVE_COLOR },
          itemStyle: { color: LIVE_COLOR },
          data: saved
        }],
        graphic: undefined
      })
    }
  } else {
    initAdvanced()
    saved.forEach(([ep, loss]) => appendPoint(ep, loss))
  }
  epochs.value = saved
}

// 暴露给父组件
defineExpose({
  initAdvanced,
  initSimple,
  appendPoint,
  toggleMode,
  /** 重置图表数据 */
  reset() {
    epochs.value = []
    if (mode.value === 'advanced') initAdvanced()
    else initSimple()
  },
  resize() {
    dispose()
    nextTick(() => {
      if (mode.value === 'advanced') initAdvanced()
      else initSimple()
    })
  }
})
</script>

<style scoped>
.chart-wrapper {
  width: 100%;
}

.chart-container {
  width: 100%;
  height: 320px;
}
</style>
