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

    const isFirst = lastMode === null
    const changed = lastMode !== null && lastMode !== props.mode
    if (isFirst || changed) {
      if (props.mode === 'simple') {
        initChart(makeSimpleChartOption('Precision / Recall'))
      } else {
        initChart(makeAdvancedChartOption('Precision / Recall'))
      }
    }
    lastMode = props.mode

    if (props.series.length > 0 || !isFirst) {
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
