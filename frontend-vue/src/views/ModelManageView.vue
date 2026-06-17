<template>
  <div class="page-container">
    <el-card>
      <h1 class="page-title">模型管理</h1>

      <!-- 上传区域 -->
      <div class="upload-section">
        <el-upload
          :auto-upload="false"
          :show-file-list="true"
          :on-change="handleFileChange"
          :limit="1"
          accept=".pt"
          drag
        >
          <el-icon class="el-icon--upload"><UploadFilled /></el-icon>
          <div class="el-upload__text">
            将模型文件拖到此处或 <em>点击上传</em>
          </div>
          <template #tip>
            <div class="el-upload__tip">支持 .pt 权重文件</div>
          </template>
        </el-upload>

        <el-button
          type="primary"
          :loading="uploading"
          :disabled="!pendingFile"
          @click="doUpload"
          class="upload-btn"
        >
          {{ uploading ? '上传中...' : '上传模型' }}
        </el-button>
      </div>

      <!-- 模型列表 -->
      <div class="list-section">
        <div class="list-header">
          <h2 class="section-title">模型列表</h2>
          <el-button @click="loadModels" :loading="loading" size="small">
            刷新
          </el-button>
        </div>

        <el-table
          :data="models"
          stripe
          border
          v-loading="loading"
          empty-text="暂无模型"
          style="width: 100%"
        >
          <el-table-column prop="name" label="模型名" />
          <el-table-column prop="path" label="路径" />
          <el-table-column label="操作" width="100">
            <template #default="{ row }">
              <el-button
                type="danger"
                size="small"
                @click="doDelete(row.name)"
                :disabled="row.builtin"
              >
                删除
              </el-button>
            </template>
          </el-table-column>
        </el-table>
      </div>
    </el-card>
  </div>
</template>

<script setup lang="ts">
import { ref, onMounted } from 'vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import { UploadFilled } from '@element-plus/icons-vue'
import type { UploadFile } from 'element-plus'
import { listModels, uploadModel, deleteModel } from '@/api/modules/model'
import type { ModelInfo } from '@/api/types'

const models = ref<ModelInfo[]>([])
const loading = ref(false)
const uploading = ref(false)
const pendingFile = ref<File | null>(null)

// 文件选择
function handleFileChange(file: UploadFile) {
  pendingFile.value = file.raw as File | null
}

// 上传
async function doUpload() {
  if (!pendingFile.value) {
    ElMessage.error('请选择模型文件')
    return
  }

  uploading.value = true
  try {
    await uploadModel(pendingFile.value)
    ElMessage.success('上传成功')
    pendingFile.value = null
    await loadModels()
  } catch (err) {
    const msg = err instanceof Error ? err.message : '上传失败'
    ElMessage.error('上传失败: ' + msg)
  } finally {
    uploading.value = false
  }
}

// 加载模型列表
async function loadModels() {
  loading.value = true
  try {
    models.value = await listModels()
  } catch (err) {
    const msg = err instanceof Error ? err.message : '加载失败'
    ElMessage.error('加载模型列表失败: ' + msg)
    models.value = []
  } finally {
    loading.value = false
  }
}

// 删除模型
async function doDelete(name: string) {
  try {
    await ElMessageBox.confirm(`确定删除模型 "${name}"？`, '确认', {
      type: 'warning'
    })
    await deleteModel(name)
    ElMessage.success('删除成功')
    await loadModels()
  } catch (err) {
    if (err !== 'cancel') {
      const msg = err instanceof Error ? err.message : '删除失败'
      ElMessage.error('删除失败: ' + msg)
    }
  }
}

onMounted(() => {
  loadModels()
})
</script>

<style scoped>
.page-container {
  max-width: 900px;
  margin: 0 auto;
}

.page-title {
  font-size: 24px;
  font-weight: 700;
  margin-bottom: 24px;
}

.upload-section {
  margin-bottom: 32px;
  padding: 16px;
  border: 1px solid #e5e7eb;
  border-radius: 8px;
}

.upload-btn {
  margin-top: 12px;
}

.list-section {
  padding: 16px;
  border: 1px solid #e5e7eb;
  border-radius: 8px;
}

.list-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 12px;
}

.section-title {
  font-size: 16px;
  font-weight: 600;
  color: #374151;
  margin: 0;
}
</style>
