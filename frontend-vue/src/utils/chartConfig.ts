/**
 * ECharts 图表配置工厂函数和工具。
 * 移植自旧 frontend/js/utils/chart_utils.js。
 */
import * as echarts from 'echarts'

// ================= 调色板 =================
const PALETTE = ['#3b82f6', '#ef4444', '#10b981', '#f59e0b', '#8b5cf6', '#ec4899']

export function makeColorPalette(index: number): string {
  return PALETTE[index % PALETTE.length]
}

// ================= 渐变 =================
export function makeGradientColor(hex: string): echarts.graphic.LinearGradient {
  return new echarts.graphic.LinearGradient(0, 0, 0, 1, [
    { offset: 0, color: hex + '40' },
    { offset: 1, color: hex + '08' }
  ])
}

// ================= Grid 配置 =================
export const GRID_ADVANCED = { left: 50, right: 30, top: 60, bottom: 55 }
export const GRID_SIMPLE = { left: 40, right: 20, top: 50, bottom: 30 }

// ================= 高级图表初始化 =================
export function makeAdvancedChartOption(
  title: string
): echarts.EChartsOption {
  return {
    title: {
      text: title,
      left: 'center',
      top: 4,
      textStyle: { fontSize: 14, fontWeight: 600, color: '#374151', overflow: 'truncate', width: 200 }
    },
    tooltip: {
      trigger: 'axis' as const,
      valueFormatter: (val: unknown) => {
        if (val == null) return '-'
        return Number(val).toFixed(4)
      }
    },
    legend: { data: [], bottom: 0, textStyle: { fontSize: 11 } },
    toolbox: {
      right: 10,
      top: 0,
      feature: { saveAsImage: { title: '保存为图片', pixelRatio: 2 } }
    },
    grid: { ...GRID_ADVANCED },
    xAxis: { type: 'category' as const, data: [], nameTextStyle: { fontSize: 11 } },
    yAxis: {
      type: 'value' as const,
      nameTextStyle: { fontSize: 11 },
      splitLine: { lineStyle: { type: 'dashed' as const, color: '#e5e7eb' } }
    },
    dataZoom: [{
      type: 'slider' as const,
      start: 0, end: 100,
      height: 22, bottom: 30,
      borderColor: '#d1d5db',
      fillerColor: '#3b82f620',
      handleStyle: { color: '#3b82f6' }
    }],
    series: [],
    graphic: []
  }
}

// ================= 简洁图表初始化 =================
export function makeSimpleChartOption(
  title: string
): echarts.EChartsOption {
  return {
    title: {
      text: title,
      left: 'center',
      textStyle: { fontSize: 14, fontWeight: 600, color: '#374151', overflow: 'truncate', width: 200 }
    },
    tooltip: { trigger: 'axis' as const },
    legend: { data: [], bottom: 0, textStyle: { fontSize: 11 } },
    grid: { ...GRID_SIMPLE },
    xAxis: { type: 'category' as const, data: [] },
    yAxis: {
      type: 'value' as const,
      splitLine: { lineStyle: { color: '#e5e7eb' } }
    },
    series: [],
    graphic: []
  }
}

// ================= 构建系列数据 =================
export interface BuiltSeries {
  loss: echarts.SeriesOption[]
  pr: echarts.SeriesOption[]
  map: echarts.SeriesOption[]
}

export function buildSeries(
  exps: string[],
  results: Record<string, number[]>[]
): BuiltSeries {
  const loss: echarts.SeriesOption[] = []
  const pr: echarts.SeriesOption[] = []
  const mapSer: echarts.SeriesOption[] = []

  results.forEach((data, i) => {
    const name = exps[i]
    const color = makeColorPalette(i)
    const isSingle = results.length === 1

    const baseStyle: echarts.SeriesOption = {
      type: 'line',
      symbol: 'circle',
      symbolSize: 4,
      smooth: true,
      lineStyle: { width: 2, color },
      itemStyle: { color }
    }

    if (isSingle) {
      baseStyle.areaStyle = {
        color: makeGradientColor(color),
        opacity: 0.8
      }
    }

    // Loss
    loss.push({
      ...baseStyle,
      name: `[${name}] train`,
      data: data.train_box_loss || []
    })
    loss.push({
      ...baseStyle,
      name: `[${name}] val`,
      data: data.val_box_loss || [],
      lineStyle: { ...baseStyle.lineStyle, type: 'dashed' },
      areaStyle: isSingle ? { color: makeGradientColor(color), opacity: 0.4 } : undefined
    })

    // P/R
    pr.push({
      ...baseStyle,
      name: `[${name}] precision`,
      data: data.precision || []
    })
    pr.push({
      ...baseStyle,
      name: `[${name}] recall`,
      data: data.recall || [],
      lineStyle: { ...baseStyle.lineStyle, type: 'dashed' }
    })

    // mAP
    mapSer.push({
      ...baseStyle,
      name: `[${name}] mAP50`,
      data: data.map50 || []
    })
    mapSer.push({
      ...baseStyle,
      name: `[${name}] mAP50-95`,
      data: data.map5095 || [],
      lineStyle: { ...baseStyle.lineStyle, type: 'dashed' }
    })
  })

  return { loss, pr, map: mapSer }
}

// ================= 更新图表 option =================
export function makeUpdateOption(
  series: echarts.SeriesOption[],
  xData: number[] | null = null
): echarts.EChartsOption {
  const opt: echarts.EChartsOption = {
    legend: { data: series.map(s => (s as { name?: string }).name || '') },
    series
  }
  if (xData && xData.length > 0) {
    ;(opt as { xAxis?: Record<string, unknown> }).xAxis = { data: xData }
  }
  return opt
}
