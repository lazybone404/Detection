<template>
  <div class="train-page">
    <el-card>
      <h1 class="page-title">YOLO 模型训练</h1>

      <!-- ===== 预设方案 ===== -->
      <div class="preset-row">
        <span class="preset-label">预设方案：</span>
        <el-button
          v-for="p in presets"
          :key="p.key"
          :type="activePreset === p.key ? 'primary' : 'default'"
          :plain="activePreset !== p.key"
          size="small"
          @click="applyPreset(p.key)"
        >
          {{ p.label }}
        </el-button>
      </div>

      <!-- ===== 状态 + 进度条 ===== -->
      <div class="status-bar">
        <StatusDot :state="trainState" :label="statusLabel" />
        <el-progress
          :percentage="progressPct"
          :stroke-width="10"
          :color="progressColor"
          style="flex: 1; margin: 0 16px"
        />
        <span class="progress-text">{{ `${currentEpoch} / ${totalEpochs}` }}</span>
      </div>

      <!-- ===== 数据集选择 ===== -->
      <el-form-item label="数据集选择" class="form-item">
        <el-select
          v-model="form.datasetPath"
          placeholder="请选择数据集"
          style="width: 100%"
          @change="onDatasetChange"
        >
          <el-option
            v-for="ds in datasets"
            :key="ds.id"
            :label="ds.name"
            :value="(ds as any).dataset_path || ds.id"
          />
        </el-select>
      </el-form-item>

      <!-- ===== 模型来源 ===== -->
      <el-form-item label="模型来源" class="form-item">
        <el-select v-model="form.modelSource" style="width: 100%">
          <el-option label="本地模型（YOLO 预训练）" value="local" />
          <el-option label="上传模型" value="upload" />
        </el-select>
      </el-form-item>

      <!-- ===== 模型大小（本地时显示） ===== -->
      <el-form-item v-if="form.modelSource === 'local'" label="模型大小" class="form-item">
        <el-select v-model="form.modelSize" style="width: 100%">
          <el-option label="n（最快）" value="n" />
          <el-option label="s" value="s" />
          <el-option label="m" value="m" />
          <el-option label="l" value="l" />
          <el-option label="x（最强）" value="x" />
        </el-select>
      </el-form-item>

      <!-- ===== 上传模型（上传时显示） ===== -->
      <el-form-item v-if="form.modelSource === 'upload'" label="上传模型（可选）" class="form-item">
        <el-upload
          :auto-upload="false"
          :show-file-list="true"
          :on-change="handleModelFile"
          :limit="1"
          accept=".pt"
        >
          <el-button size="small" type="primary" plain>选择 .pt 文件</el-button>
        </el-upload>
      </el-form-item>

      <!-- ===== 超参数（2 列网格） ===== -->
      <div class="param-grid">
        <el-form-item
          v-for="p in paramFields"
          :key="p.key"
          :label="p.label"
          class="form-item"
        >
          <template #label>
            <span :title="p.tip">{{ p.label }}</span>
          </template>
          <el-input v-model.number="form[p.key]" :placeholder="String(p.default)" size="small" />
        </el-form-item>
      </div>

      <!-- ===== 增强开关 ===== -->
      <div class="check-row">
        <el-checkbox v-for="c in toggleFields" :key="c.key" v-model="form[c.key]">
          {{ c.label }}
        </el-checkbox>
      </div>

      <!-- ===== 操作按钮 ===== -->
      <div class="action-row">
        <el-button
          type="primary"
          :loading="starting"
          :disabled="trainState === 'running'"
          @click="doStartTrain"
        >
          开始训练
        </el-button>
        <el-button
          type="danger"
          :disabled="trainState !== 'running'"
          @click="doStopTrain"
        >
          停止训练
        </el-button>
      </div>

      <!-- ===== 实时 Loss 图表 ===== -->
      <div class="chart-section">
        <div class="chart-header">
          <h2 class="section-title">训练 Loss 曲线</h2>
          <label class="mode-toggle">
            <el-switch
              :model-value="chartMode"
              active-value="advanced"
              inactive-value="simple"
              size="small"
              @change="onChartModeToggle"
            />
            <span class="toggle-label">{{ chartMode === 'advanced' ? '高级' : '简洁' }}</span>
          </label>
        </div>
        <LiveLossChart ref="liveChartRef" />
      </div>

      <!-- ===== 日志框 ===== -->
      <div class="log-box" ref="logBoxRef">{{ logText }}</div>
    </el-card>
  </div>
</template>

<script setup lang="ts">
import { ref, reactive, computed, onMounted, onBeforeUnmount } from 'vue'
import { ElMessage } from 'element-plus'
import type { UploadFile } from 'element-plus'
import { startTrain, stopTrain, getLogs } from '@/api/modules/train'
import { listDatasets } from '@/api/modules/dataset'
import StatusDot from '@/components/common/StatusDot.vue'
import LiveLossChart from '@/components/charts/LiveLossChart.vue'
import type { DatasetInfo } from '@/api/types'

// ===================== 预设 =====================
const presets = [
  { key: 'quick', label: '快速测试' },
  { key: 'standard', label: '标准训练' },
  { key: 'fine', label: '精细训练' }
] as const

const PRESET_VALUES: Record<string, Record<string, unknown>> = {
  quick: {
    epochs: 10, batch: 8, lr0: 0.01, modelName: 'quick_test',
    warmup_epochs: 1, augment: false, mosaic: false, mixup: false
  },
  standard: {
    epochs: 100, batch: 16, lr0: 0.01, modelName: 'exp',
    warmup_epochs: 3, augment: true, mosaic: false, mixup: false
  },
  fine: {
    epochs: 300, batch: 32, lr0: 0.005, modelName: 'fine_tune',
    warmup_epochs: 5, augment: true, mosaic: true, mixup: true
  }
}

const activePreset = ref<string | null>(null)

function applyPreset(key: string) {
  const p = PRESET_VALUES[key]
  if (!p) return
  Object.entries(p).forEach(([k, v]) => {
    ;(form as Record<string, unknown>)[k] = v
  })
  activePreset.value = key
  ElMessage.info(`已应用「${presets.find(x => x.key === key)?.label}」预设`)
}

// ===================== 表单数据 =====================
const form = reactive<Record<string, unknown>>({
  datasetPath: '',
  modelSource: 'local',
  modelSize: 'n',
  modelFile: null as File | null,
  modelName: 'exp',
  epochs: 100,
  batch: 16,
  imgsz: 640,
  lr0: 0.01,
  momentum: 0.937,
  weight_decay: 0.0005,
  optimizer: 'SGD',
  warmup_epochs: 3,
  warmup_momentum: 0.8,
  warmup_bias_lr: 0.1,
  hsv_h: 0.015,
  hsv_s: 0.7,
  hsv_v: 0.4,
  iou_t: 0.2,
  cls_pw: 1.0,
  mosaic: false,
  mixup: false,
  augment: true,
  rect: false,
  cache: false,
  project: 'runs'
})

// 参数字段定义
const paramFields = [
  { key: 'modelName', label: '模型名称', tip: '用于区分训练任务', default: 'exp' },
  { key: 'epochs', label: 'epochs', tip: '训练轮数：推荐 50~300', default: 100 },
  { key: 'batch', label: 'batch size', tip: '显存越大可调越高', default: 16 },
  { key: 'imgsz', label: 'imgsz', tip: '输入图片尺寸（默认 640）', default: 640 },
  { key: 'lr0', label: 'lr0', tip: '学习率：影响收敛速度', default: 0.01 },
  { key: 'momentum', label: 'momentum', tip: '动量参数', default: 0.937 },
  { key: 'weight_decay', label: 'weight_decay', tip: '防止过拟合的权重衰减', default: 0.0005 },
  { key: 'optimizer', label: 'optimizer', tip: '优化器：SGD / Adam', default: 'SGD' },
  { key: 'warmup_epochs', label: 'warmup_epochs', tip: 'warmup 阶段轮数', default: 3 },
  { key: 'warmup_momentum', label: 'warmup_momentum', tip: 'warmup 动量', default: 0.8 },
  { key: 'warmup_bias_lr', label: 'warmup_bias_lr', tip: 'warmup 学习率', default: 0.1 },
  { key: 'hsv_h', label: 'hsv_h', tip: '色调增强', default: 0.015 },
  { key: 'hsv_s', label: 'hsv_s', tip: '饱和度增强', default: 0.7 },
  { key: 'hsv_v', label: 'hsv_v', tip: '亮度增强', default: 0.4 },
  { key: 'iou_t', label: 'iou_t', tip: 'IoU 阈值', default: 0.2 },
  { key: 'cls_pw', label: 'cls_pw', tip: '分类损失权重', default: 1.0 },
  { key: 'project', label: 'project', tip: '训练输出目录', default: 'runs' }
]

const toggleFields = [
  { key: 'mosaic', label: 'Mosaic 增强' },
  { key: 'mixup', label: 'MixUp 增强' },
  { key: 'augment', label: '数据增强' },
  { key: 'rect', label: '矩形训练' },
  { key: 'cache', label: '图像缓存' }
]

// ===================== 数据集 =====================
const datasets = ref<(DatasetInfo & { dataset_path?: string })[]>([])

async function loadDatasets() {
  try {
    const list = await listDatasets()
    datasets.value = list || []
  } catch { /* 降级 */ }
}

function onDatasetChange(val: string) {
  form.datasetPath = val
}

function handleModelFile(file: UploadFile) {
  form.modelFile = (file.raw as File) || null
}

// ===================== 训练状态机 =====================
const trainState = ref<'idle' | 'running' | 'error'>('idle')
const starting = ref(false)
const currentEpoch = ref(0)
const totalEpochs = ref(0)

const statusLabel = computed(() => {
  switch (trainState.value) {
    case 'running': return '运行中'
    case 'error': return '出错'
    default: return '空闲'
  }
})

const progressPct = computed(() => {
  if (totalEpochs.value === 0) return 0
  return Math.round((currentEpoch.value / totalEpochs.value) * 100)
})

const progressColor = computed(() => {
  if (trainState.value === 'error') return '#ef4444'
  return '#3b82f6'
})

// ===================== 图表 =====================
const liveChartRef = ref<InstanceType<typeof LiveLossChart> | null>(null)
const chartMode = ref<'advanced' | 'simple'>('advanced')

function onChartModeToggle(val: 'advanced' | 'simple') {
  chartMode.value = val
  liveChartRef.value?.toggleMode(val)
}

// ===================== 日志 =====================
const logText = ref('')
const logBoxRef = ref<HTMLElement | null>(null)
let logTimer: ReturnType<typeof setInterval> | null = null

function appendLog(msg: string) {
  logText.value += msg
  // 滚动到底部（nextTick）
  requestAnimationFrame(() => {
    if (logBoxRef.value) {
      logBoxRef.value.scrollTop = logBoxRef.value.scrollHeight
    }
  })
}

// ===================== 开始训练 =====================
async function doStartTrain() {
  if (!form.datasetPath) {
    ElMessage.error('请先选择数据集')
    return
  }

  starting.value = true

  try {
    // 构建请求体（与旧 train.js 中 config 字段映射一致）
    const config: Record<string, unknown> = {
      dataset_path: form.datasetPath,
      model_name: form.modelName,
      model_size: form.modelSize,
      epochs: form.epochs,
      batch: form.batch,
      imgsz: form.imgsz,
      lr0: form.lr0,
      momentum: form.momentum,
      weight_decay: form.weight_decay,
      optimizer: form.optimizer,
      warmup_epochs: form.warmup_epochs,
      warmup_momentum: form.warmup_momentum,
      warmup_bias_lr: form.warmup_bias_lr,
      hsv_h: form.hsv_h,
      hsv_s: form.hsv_s,
      hsv_v: form.hsv_v,
      iou_t: form.iou_t,
      cls_pw: form.cls_pw,
      mosaic: form.mosaic,
      mixup: form.mixup,
      augment: form.augment,
      rect: form.rect,
      cache: form.cache,
      project: form.project
    }

    // 重置图表和状态
    liveChartRef.value?.reset()
    currentEpoch.value = 0
    totalEpochs.value = Number(form.epochs) || 0
    trainState.value = 'running'
    logText.value = '发送训练请求...\n'

    const res = await startTrain(config)
    appendLog(`训练已启动\nPID: ${res.pid}\ntask_id: ${res.task_id}\n`)
    ElMessage.success('训练已启动')

    startLogPolling()
  } catch (err) {
    const msg = err instanceof Error ? err.message : '启动失败'
    appendLog(`\n错误：${msg}`)
    trainState.value = 'error'
    ElMessage.error('训练启动失败: ' + msg)
  } finally {
    starting.value = false
  }
}

// ===================== 停止训练 =====================
async function doStopTrain() {
  appendLog('\n正在停止训练...\n')
  try {
    await stopTrain()
    appendLog('已停止训练\n')
    trainState.value = 'idle'
    ElMessage.info('训练已停止')
  } catch (err) {
    const msg = err instanceof Error ? err.message : '停止失败'
    appendLog(`停止失败：${msg}\n`)
    ElMessage.error('停止失败: ' + msg)
  }
  stopLogPolling()
}

// ===================== 日志轮询 =====================
function startLogPolling() {
  stopLogPolling()

  let pollFailures = 0
  const MAX_FAILURES = 5

  logTimer = setInterval(async () => {
    try {
      const logs = await getLogs()
      pollFailures = 0

      for (const item of (logs || [])) {
        switch (item.type) {
          case 'start':
            if (item.total_epochs) totalEpochs.value = item.total_epochs
            appendLog(`\n${item.message} (共 ${totalEpochs.value} 轮)\n`)
            break

          case 'epoch': {
            const ep = item.epoch || 0
            const loss = item.loss ?? 0
            if (item.total_epochs) totalEpochs.value = item.total_epochs
            liveChartRef.value?.appendPoint(ep, loss)
            currentEpoch.value = ep
            appendLog(`epoch=${ep}/${totalEpochs.value} avg_loss=${loss.toFixed(5)}\n`)
            break
          }

          case 'end':
            appendLog(`\n${item.message}\n`)
            trainState.value = 'idle'
            currentEpoch.value = totalEpochs.value
            ElMessage.success('训练完成！')
            stopLogPolling()
            break

          case 'error':
            appendLog(`\n错误：${item.message}\n`)
            trainState.value = 'error'
            ElMessage.error('训练出错: ' + item.message)
            stopLogPolling()
            break

          default:
            // batch / log 等类型忽略
            break
        }
      }
    } catch {
      pollFailures++
      if (pollFailures >= MAX_FAILURES) {
        stopLogPolling()
        appendLog(`\n⚠️ 日志连接中断（连续 ${MAX_FAILURES} 次失败），训练可能仍在后台运行\n`)
        ElMessage.error('日志连接中断，请检查网络或刷新页面')
      }
    }
  }, 3000)
}

function stopLogPolling() {
  if (logTimer) {
    clearInterval(logTimer)
    logTimer = null
  }
}

// ===================== 初始化 =====================
onMounted(() => {
  loadDatasets()
})

onBeforeUnmount(() => {
  stopLogPolling()
})
</script>

<style scoped>
.train-page {
  max-width: 1100px;
  margin: 0 auto;
}

.page-title {
  font-size: 24px;
  font-weight: 700;
  margin-bottom: 24px;
}

.preset-row {
  display: flex;
  align-items: center;
  gap: 8px;
  margin-bottom: 16px;
}

.preset-label {
  font-size: 14px;
  color: #6b7280;
  margin-right: 8px;
}

.status-bar {
  display: flex;
  align-items: center;
  background: #f9fafb;
  border-radius: 8px;
  padding: 12px 16px;
  margin-bottom: 16px;
}

.progress-text {
  font-size: 14px;
  color: #6b7280;
  min-width: 80px;
  text-align: right;
}

.form-item {
  margin-bottom: 12px;
}

:deep(.el-form-item__label) {
  font-weight: 600;
  color: #374151;
}

.param-grid {
  display: grid;
  grid-template-columns: 1fr 1fr;
  gap: 8px 20px;
}

.check-row {
  display: flex;
  flex-wrap: wrap;
  gap: 16px;
  margin: 16px 0;
}

.action-row {
  display: flex;
  gap: 12px;
  margin: 16px 0;
}

.chart-section {
  margin-top: 24px;
  padding: 16px;
  border: 1px solid #e5e7eb;
  border-radius: 8px;
  background: #fff;
}

.chart-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 8px;
}

.section-title {
  font-size: 16px;
  font-weight: 600;
  color: #374151;
  margin: 0;
}

.mode-toggle {
  display: flex;
  align-items: center;
  gap: 6px;
  cursor: pointer;
}

.toggle-label {
  font-size: 12px;
  color: #9ca3af;
}

.log-box {
  margin-top: 24px;
  background: #f3f4f6;
  padding: 12px;
  height: 192px;
  overflow-y: auto;
  font-size: 14px;
  font-family: monospace;
  color: #374151;
  white-space: pre-wrap;
  border-radius: 6px;
}
</style>
