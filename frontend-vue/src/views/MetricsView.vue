<template>
  <div class="metrics-page">
    <h1 class="page-title">训练分析面板</h1>

    <!-- ===== 控制栏 ===== -->
    <el-card class="control-card">
      <div class="controls-row">
        <!-- Project -->
        <div class="control-group">
          <label class="control-label">项目</label>
          <el-select
            v-model="selectedProject"
            placeholder="请选择 project"
            @change="onProjectChange"
            style="width: 200px"
          >
            <el-option
              v-for="p in projects"
              :key="p"
              :label="p"
              :value="p"
            />
          </el-select>
        </div>

        <!-- 实验多选 -->
        <div class="control-group">
          <label class="control-label">
            实验（多选对比）
            <span v-if="checkedExps.length > 0" class="exp-badge">
              已选 {{ checkedExps.length }}
            </span>
          </label>
          <el-checkbox-group
            v-model="checkedExps"
            class="exp-check-group"
          >
            <el-checkbox
              v-for="exp in experiments"
              :key="exp"
              :label="exp"
              :value="exp"
              class="exp-check-item"
            />
          </el-checkbox-group>
          <div v-if="experiments.length === 0" class="empty-hint">暂无实验</div>
        </div>

        <!-- 按钮 -->
        <div class="control-group btn-group">
          <el-button type="primary" :loading="loadingMetrics" @click="doLoadMetrics">
            确认加载
          </el-button>
          <el-button @click="doClear">清空</el-button>
        </div>
      </div>
    </el-card>

    <!-- ===== 状态 ===== -->
    <div class="status-text">{{ statusText }}</div>

    <!-- ===== 图表 2×2 网格 ===== -->
    <div class="charts-grid">
      <el-card>
        <div class="chart-header">
          <h2 class="chart-title">Loss</h2>
          <el-switch
            v-model="chartModes.loss"
            active-value="advanced"
            inactive-value="simple"
            size="small"
            inline-prompt
            active-text="高级"
            inactive-text="简洁"
          />
        </div>
        <LossChart
          :series="seriesCache.loss"
          :x-data="xData"
          :mode="chartModes.loss"
        />
      </el-card>

      <el-card>
        <div class="chart-header">
          <h2 class="chart-title">Precision / Recall</h2>
          <el-switch
            v-model="chartModes.pr"
            active-value="advanced"
            inactive-value="simple"
            size="small"
            inline-prompt
            active-text="高级"
            inactive-text="简洁"
          />
        </div>
        <PRChart
          :series="seriesCache.pr"
          :x-data="xData"
          :mode="chartModes.pr"
        />
      </el-card>

      <el-card class="span-full">
        <div class="chart-header">
          <h2 class="chart-title">mAP</h2>
          <el-switch
            v-model="chartModes.map"
            active-value="advanced"
            inactive-value="simple"
            size="small"
            inline-prompt
            active-text="高级"
            inactive-text="简洁"
          />
        </div>
        <MapChart
          :series="seriesCache.map"
          :x-data="xData"
          :mode="chartModes.map"
        />
      </el-card>
    </div>

    <!-- ===== 数值卡片 ===== -->
    <div class="cards-grid">
      <MetricCard label="最终 mAP" :value="cardData.mapValue" :detail="cardData.mapDetail" />
      <MetricCard label="最佳 Precision" :value="cardData.precisionValue" :detail="cardData.precisionDetail" />
      <MetricCard label="最佳 Recall" :value="cardData.recallValue" :detail="cardData.recallDetail" />
      <MetricCard label="实验数" :value="String(cardData.expCount)" />
    </div>

    <!-- ===== 文件浏览器 ===== -->
    <el-card>
      <div class="file-controls">
        <div class="control-group">
          <label class="control-label">文件实验</label>
          <el-select
            v-model="fileExp"
            placeholder="请选择实验"
            style="width: 200px"
          >
            <el-option
              v-for="exp in experiments"
              :key="exp"
              :label="exp"
              :value="exp"
            />
          </el-select>
        </div>
        <el-button type="success" :loading="loadingFiles" @click="doLoadFiles">
          加载文件
        </el-button>
      </div>

      <FileBrowser :files="fileList" :loading="loadingFiles" />
    </el-card>
  </div>
</template>

<script setup lang="ts">
import { ref, reactive, onMounted } from 'vue'
import { ElMessage } from 'element-plus'
import * as echarts from 'echarts'
import { getProjects, getExperiments, getMetrics, getFiles, getFileUrl } from '@/api/modules/metrics'
import { buildSeries } from '@/utils/chartConfig'
import LossChart from '@/components/charts/LossChart.vue'
import PRChart from '@/components/charts/PRChart.vue'
import MapChart from '@/components/charts/MapChart.vue'
import MetricCard from '@/components/common/MetricCard.vue'
import FileBrowser from '@/components/common/FileBrowser.vue'

// ================= 项目 & 实验 =================
const projects = ref<string[]>([])
const selectedProject = ref('')
const experiments = ref<string[]>([])
const checkedExps = ref<string[]>([])

async function loadProjects() {
  try {
    projects.value = await getProjects()
  } catch {
    projects.value = []
  }
}

async function onProjectChange() {
  experiments.value = []
  checkedExps.value = []
  doClear()
  if (!selectedProject.value) return

  try {
    experiments.value = await getExperiments(selectedProject.value)
  } catch (err) {
    const msg = err instanceof Error ? err.message : '加载失败'
    ElMessage.error('加载实验列表失败: ' + msg)
  }
}

// ================= 图表数据 =================
const loadingMetrics = ref(false)
const statusText = ref('请选择项目和实验')
const xData = ref<number[]>([])
const chartModes = reactive({
  loss: 'advanced' as 'advanced' | 'simple',
  pr: 'advanced' as 'advanced' | 'simple',
  map: 'advanced' as 'advanced' | 'simple'
})

const seriesCache = reactive<{
  loss: echarts.SeriesOption[]
  pr: echarts.SeriesOption[]
  map: echarts.SeriesOption[]
}>({
  loss: [],
  pr: [],
  map: []
})

const cardData = reactive({
  mapValue: '-',
  mapDetail: '',
  precisionValue: '-',
  precisionDetail: '',
  recallValue: '-',
  recallDetail: '',
  expCount: 0
})

async function doLoadMetrics() {
  if (!selectedProject.value) {
    statusText.value = '请先选择项目'
    ElMessage.info('请先选择项目')
    return
  }
  if (checkedExps.value.length === 0) {
    statusText.value = '请至少勾选一个实验'
    ElMessage.info('请至少勾选一个实验')
    return
  }

  loadingMetrics.value = true
  statusText.value = '加载中...'

  try {
    const results = await Promise.all(
      checkedExps.value.map(exp => getMetrics(selectedProject.value, exp))
    )

    const built = buildSeries(checkedExps.value, results)
    seriesCache.loss = built.loss
    seriesCache.pr = built.pr
    seriesCache.map = built.map
    xData.value = results[0]?.epoch || []

    // 计算卡片数据
    updateCards(checkedExps.value, results)
    statusText.value = `已加载：${checkedExps.value.join(', ')}`
  } catch (err) {
    const msg = err instanceof Error ? err.message : '加载失败'
    statusText.value = '加载失败'
    ElMessage.error('加载指标失败: ' + msg)
  } finally {
    loadingMetrics.value = false
  }
}

function updateCards(exps: string[], results: Record<string, number[]>[]) {
  cardData.expCount = exps.length

  if (results.length === 0) return

  const mapLines: string[] = []
  const precLines: string[] = []
  const recLines: string[] = []

  let bestMap = '-'
  let bestPrecision = 0
  let bestRecall = 0

  results.forEach((data, i) => {
    const name = exps[i]
    const mapVal = data.map50?.slice(-1)[0]
    const precMax = Math.max(...(data.precision || [0]))
    const recMax = Math.max(...(data.recall || [0]))

    if (mapVal !== undefined && mapVal !== null) {
      mapLines.push(`${name}: ${mapVal.toFixed(3)}`)
      if (i === results.length - 1) bestMap = mapVal.toFixed(3)
    }
    if (precMax > bestPrecision) bestPrecision = precMax
    if (recMax > bestRecall) bestRecall = recMax

    precLines.push(`${name}: ${precMax.toFixed(3)}`)
    recLines.push(`${name}: ${recMax.toFixed(3)}`)
  })

  cardData.mapValue = bestMap
  cardData.mapDetail = mapLines.join('  |  ')
  cardData.precisionValue = bestPrecision.toFixed(3)
  cardData.precisionDetail = precLines.join('  |  ')
  cardData.recallValue = bestRecall.toFixed(3)
  cardData.recallDetail = recLines.join('  |  ')
}

function doClear() {
  seriesCache.loss = []
  seriesCache.pr = []
  seriesCache.map = []
  xData.value = []
  cardData.mapValue = '-'
  cardData.mapDetail = ''
  cardData.precisionValue = '-'
  cardData.precisionDetail = ''
  cardData.recallValue = '-'
  cardData.recallDetail = ''
  cardData.expCount = 0
  checkedExps.value = []
  statusText.value = '已清空'
}

// ================= 文件浏览 =================
const fileExp = ref('')
const fileList = ref<Array<{ name: string; path: string; url: string }>>([])
const loadingFiles = ref(false)

async function doLoadFiles() {
  if (!selectedProject.value) {
    ElMessage.info('请先选择项目')
    return
  }
  if (!fileExp.value) {
    ElMessage.info('请先在下拉框中选择实验')
    return
  }

  loadingFiles.value = true
  try {
    const files = await getFiles(selectedProject.value, fileExp.value)
    fileList.value = (files || []).map(f => ({
      ...f,
      url: getFileUrl(selectedProject.value, fileExp.value, f.path)
    }))
  } catch (err) {
    const msg = err instanceof Error ? err.message : '加载失败'
    ElMessage.error('加载文件列表失败: ' + msg)
    fileList.value = []
  } finally {
    loadingFiles.value = false
  }
}

// ================= 初始化 =================
onMounted(() => {
  loadProjects()
})
</script>

<style scoped>
.metrics-page {
  max-width: 1400px;
  margin: 0 auto;
}

.page-title {
  font-size: 28px;
  font-weight: 700;
  margin-bottom: 24px;
}

.control-card {
  margin-bottom: 16px;
}

.controls-row {
  display: flex;
  flex-wrap: wrap;
  gap: 20px;
  align-items: flex-end;
}

.control-group {
  display: flex;
  flex-direction: column;
  gap: 4px;
}

.control-label {
  font-size: 14px;
  color: #6b7280;
}

.exp-badge {
  font-size: 12px;
  color: #3b82f6;
  margin-left: 4px;
}

.exp-check-group {
  border: 1px solid #e5e7eb;
  border-radius: 4px;
  padding: 4px 8px;
  min-width: 220px;
  max-height: 160px;
  overflow-y: auto;
  display: flex;
  flex-direction: column;
  gap: 4px;
}

.exp-check-item {
  margin-right: 0 !important;
}

.empty-hint {
  font-size: 14px;
  color: #9ca3af;
  padding: 8px;
}

.btn-group {
  align-self: flex-end;
}

.status-text {
  font-size: 14px;
  color: #6b7280;
  margin-bottom: 16px;
}

.charts-grid {
  display: grid;
  grid-template-columns: 1fr 1fr;
  gap: 16px;
  margin-bottom: 24px;
}

.span-full {
  grid-column: 1 / -1;
}

.chart-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 8px;
}

.chart-title {
  font-size: 16px;
  font-weight: 600;
  color: #374151;
  margin: 0;
}

.cards-grid {
  display: grid;
  grid-template-columns: repeat(4, 1fr);
  gap: 16px;
  margin-bottom: 24px;
}

@media (max-width: 768px) {
  .cards-grid { grid-template-columns: repeat(2, 1fr); }
  .charts-grid { grid-template-columns: 1fr; }
}

.file-controls {
  display: flex;
  gap: 16px;
  align-items: flex-end;
  margin-bottom: 16px;
}
</style>
