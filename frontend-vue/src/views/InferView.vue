<template>
  <div class="infer-page">
    <el-card>
      <h1 class="page-title">AI 图像推理</h1>

      <!-- 图片上传 + 预览 -->
      <div class="section">
        <label class="section-label">选择图片</label>
        <ImagePreview @update:file="onFileChange" />
      </div>

      <!-- 模型选择 -->
      <div class="section">
        <label class="section-label">选择模型</label>
        <el-select
          v-model="selectedModel"
          placeholder="请选择模型"
          style="width: 100%"
        >
          <el-option-group label="内置模型">
            <el-option
              v-for="m in BUILTIN_MODELS"
              :key="m.value"
              :label="m.label"
              :value="m.value"
            />
          </el-option-group>

          <el-option-group v-if="customModels.length > 0" label="自定义模型">
            <el-option
              v-for="m in customModels"
              :key="m.name"
              :label="m.name"
              :value="m.name"
            />
          </el-option-group>
        </el-select>
      </div>

      <!-- 热力图 -->
      <div class="section">
        <el-checkbox v-model="heatmapEnabled">
          开启热力图（仅分类模型）
        </el-checkbox>
      </div>

      <!-- 操作按钮 -->
      <el-button
        type="primary"
        :loading="inferring"
        :disabled="!file || !selectedModel"
        @click="doInfer"
      >
        {{ inferring ? '推理中...' : '开始推理' }}
      </el-button>

      <!-- 结果区域 -->
      <div class="result-section">
        <h2 class="section-label">推理结果</h2>

        <!-- 空闲占位 -->
        <ResultCard type="idle" :visible="resultState === 'idle'">
          请选择图片和模型，然后点击"开始推理"
        </ResultCard>

        <!-- 分类结果（含热力图模式——旧逻辑中热力图与分类文字同时显示） -->
        <ResultCard type="classification" :visible="resultState === 'classification' || resultState === 'heatmap'">
          <p class="result-text">{{ classResultText }}</p>
          <p v-if="classProbability !== null" class="result-prob">
            置信度：<strong>{{ classProbability }}</strong>
          </p>
        </ResultCard>

        <!-- 检测 / 热力图 结果 -->
        <ResultCard
          :type="resultState === 'heatmap' ? 'heatmap' : 'detection'"
          :visible="resultState === 'detection' || resultState === 'heatmap'"
        >
          <img :src="imageResultUrl" class="result-image" alt="检测/热力图结果" />
        </ResultCard>

        <!-- 错误 -->
        <ResultCard type="error" :visible="resultState === 'error'">
          ❌ {{ errorMessage }}
        </ResultCard>
      </div>
    </el-card>
  </div>
</template>

<script setup lang="ts">
import { ref, onMounted } from 'vue'
import { ElMessage } from 'element-plus'
import { inferImage } from '@/api/modules/infer'
import { listModels } from '@/api/modules/model'
import ImagePreview from '@/components/common/ImagePreview.vue'
import ResultCard from '@/components/common/ResultCard.vue'
import type { ModelInfo } from '@/api/types'

// ---------- 内置模型 ----------
const BUILTIN_MODELS = [
  { value: 'yolo', label: 'YOLO — 胸部检测' },
  { value: 'yolo_brain', label: 'YOLO — 脑部检测' },
  { value: 'pneumonia', label: 'ResNet — 肺炎分类' },
  { value: 'brain_tumor', label: 'ResNet — 脑肿瘤分类' },
  { value: 'kidney', label: 'ResNet — 肾脏分类' }
]

// ---------- 响应式状态 ----------
const file = ref<File | null>(null)
const selectedModel = ref('yolo')
const heatmapEnabled = ref(false)
const inferring = ref(false)

const customModels = ref<ModelInfo[]>([])

// 结果状态
type ResultState = 'idle' | 'classification' | 'detection' | 'heatmap' | 'error'
const resultState = ref<ResultState>('idle')
const classResultText = ref('')
const classProbability = ref<number | null>(null)
const imageResultUrl = ref('')
const errorMessage = ref('')

// ---------- 文件变更 ----------
function onFileChange(f: File | null) {
  file.value = f
  // 重置结果
  resultState.value = 'idle'
}

// ---------- 加载自定义模型列表 ----------
async function loadModels() {
  try {
    const models = await listModels()
    customModels.value = models || []
  } catch {
    // 降级：只显示内置模型
    customModels.value = []
  }
}

// ---------- 推理 ----------
async function doInfer() {
  if (!file.value) {
    ElMessage.error('请先选择图片')
    return
  }
  if (!selectedModel.value) {
    ElMessage.error('请选择模型')
    return
  }

  inferring.value = true
  resultState.value = 'idle'

  try {
    const res = await inferImage(file.value, selectedModel.value, heatmapEnabled.value)

    if (res instanceof Blob) {
      // YOLO 检测结果图片
      URL.revokeObjectURL(imageResultUrl.value)  // 释放旧 URL
      imageResultUrl.value = URL.createObjectURL(res)
      resultState.value = 'detection'
      ElMessage.success('检测完成')
    } else {
      // 分类结果（已由 Axios 拦截器解包为 ClassificationResult）
      const data = res
      classResultText.value = data.result || '未知'

      const prob = data.probability
      classProbability.value = prob !== undefined ? parseFloat((prob * 100).toFixed(2)) : null

      resultState.value = 'classification'

      // 热力图
      const heatmapB64 = data.heatmap
      if (heatmapEnabled.value && heatmapB64) {
        URL.revokeObjectURL(imageResultUrl.value)
        imageResultUrl.value = 'data:image/png;base64,' + heatmapB64
        resultState.value = 'heatmap'
      }

      ElMessage.success('推理完成')
    }
  } catch (err) {
    const msg = err instanceof Error ? err.message : '推理失败'
    errorMessage.value = msg
    resultState.value = 'error'

    // 未检测到目标 → 提示用 info 级别（正常业务结果）
    if (msg.includes('未检测到目标')) {
      ElMessage.info(msg)
    } else {
      ElMessage.error('推理失败: ' + msg)
    }
  } finally {
    inferring.value = false
  }
}

// ---------- 初始化 ----------
onMounted(() => {
  loadModels()
})
</script>

<style scoped>
.infer-page {
  max-width: 800px;
  margin: 0 auto;
}

.page-title {
  font-size: 24px;
  font-weight: 700;
  margin-bottom: 24px;
}

.section {
  margin-bottom: 16px;
}

.section-label {
  font-weight: 600;
  display: block;
  margin-bottom: 8px;
  color: #374151;
}

.result-section {
  margin-top: 24px;
}

.result-text {
  font-size: 18px;
  font-weight: 700;
}

.result-prob {
  font-size: 14px;
  color: #6b7280;
  margin-top: 4px;
}

.result-image {
  max-width: 100%;
  border-radius: 6px;
}
</style>
