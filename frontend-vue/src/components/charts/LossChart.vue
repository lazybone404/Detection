<template>
  <div ref="chartRef" class="chart-box" />
</template>

<script setup lang="ts">
import { ref, watch, nextTick } from 'vue'
import * as echarts from 'echarts'
import { useChart } from '@/composables/useChart'
import {
  makeAdvancedChartOption,
  makeSimpleChartOption,
  makeUpdateOption
} from '@/utils/chartConfig'

const props = defineProps<{
  series: echarts.SeriesOption[]
  xData: number[]
  mode: 'advanced' | 'simple'
}>()

const chartRef = ref<HTMLElement | null>(null)
const { initChart, updateChart } = useChart(chartRef)

let lastMode: string | null = null

watch(
  [() => props.series, () => props.xData, () => props.mode],
  async () => {
    await nextTick()

    // 首次加载时初始化，模式切换时销毁重建
    const isFirstLoad = lastMode === null
    const modeChanged = lastMode !== null && lastMode !== props.mode

    if (isFirstLoad || modeChanged) {
      if (props.mode === 'simple') {
        initChart(makeSimpleChartOption('Loss'))
      } else {
        initChart(makeAdvancedChartOption('Loss'))
      }
    }
    lastMode = props.mode

    // 数据更新（含清空时 series: [] 清除旧图）
    if (props.series.length > 0 || !isFirstLoad) {
      updateChart(makeUpdateOption(props.series, props.xData))
    }
  },
  { deep: true, immediate: true }
)
</script>

<style scoped>
.chart-box {
  width: 100%;
  height: 320px;
}
</style>
