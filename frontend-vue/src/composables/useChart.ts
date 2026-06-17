import { shallowRef, onMounted, onUnmounted, type Ref, type ShallowRef } from 'vue'
import * as echarts from 'echarts'

/**
 * ECharts 生命周期 composable。
 * 自动处理 init / setOption / resize / dispose。
 *
 * @param containerRef — 模板中 ref 绑定的 HTMLElement ref
 */
export function useChart(containerRef: Ref<HTMLElement | null>) {
  const chartInstance: ShallowRef<echarts.ECharts | null> = shallowRef(null)

  function initChart(option: echarts.EChartsOption) {
    if (!containerRef.value) return
    dispose()
    chartInstance.value = echarts.init(containerRef.value)
    chartInstance.value.setOption(option, true)
  }

  function updateChart(option: echarts.EChartsOption, notMerge = false) {
    chartInstance.value?.setOption(option, notMerge)
  }

  function resize() {
    chartInstance.value?.resize()
  }

  function dispose() {
    chartInstance.value?.dispose()
    chartInstance.value = null
  }

  let resizeHandler: (() => void) | null = null

  onMounted(() => {
    resizeHandler = () => resize()
    window.addEventListener('resize', resizeHandler)
  })

  onUnmounted(() => {
    if (resizeHandler) window.removeEventListener('resize', resizeHandler)
    dispose()
  })

  return { chartInstance, initChart, updateChart, resize, dispose }
}
