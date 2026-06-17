<template>
  <div class="page-container">
    <el-card>
      <h1 class="page-title">数据集管理</h1>

      <!-- 上传区域 -->
      <div class="upload-section">
        <el-upload
          :auto-upload="false"
          :show-file-list="true"
          :on-change="handleFileChange"
          :limit="1"
          accept=".zip,.yaml,.yml"
          drag
        >
          <el-icon class="el-icon--upload"><UploadFilled /></el-icon>
          <div class="el-upload__text">
            将文件拖到此处或 <em>点击上传</em>
          </div>
          <template #tip>
            <div class="el-upload__tip">支持 .zip 和 .yaml 文件</div>
          </template>
        </el-upload>

        <el-button
          type="primary"
          :loading="uploading"
          :disabled="!pendingFile"
          @click="doUpload"
          class="upload-btn"
        >
          {{ uploading ? '上传中...' : '上传数据集' }}
        </el-button>
      </div>

      <!-- 数据集列表 -->
      <h2 class="section-title">数据集列表</h2>
      <el-table
        :data="datasets"
        stripe
        border
        v-loading="loading"
        empty-text="暂无数据集"
        style="width: 100%"
      >
        <el-table-column prop="name" label="名称" />
        <el-table-column prop="id" label="ID" />
        <el-table-column prop="status" label="状态" width="100" />
        <el-table-column label="操作" width="200">
          <template #default="{ row }">
            <el-button
              type="danger"
              size="small"
              @click="doDelete(row.id)"
            >
              删除
            </el-button>
            <el-button
              type="warning"
              size="small"
              @click="doUpdate(row.id)"
            >
              标记完成
            </el-button>
          </template>
        </el-table-column>
      </el-table>
    </el-card>
  </div>
</template>

<script setup lang="ts">
import { ref, onMounted } from 'vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import { UploadFilled } from '@element-plus/icons-vue'
import type { UploadFile } from 'element-plus'
import { uploadDataset, listDatasets, deleteDataset, updateDataset } from '@/api/modules/dataset'
import type { DatasetInfo } from '@/api/types'

const datasets = ref<DatasetInfo[]>([])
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
    ElMessage.error('请选择文件')
    return
  }

  uploading.value = true
  try {
    await uploadDataset(pendingFile.value)
    ElMessage.success('上传成功')
    pendingFile.value = null
    await loadList()
  } catch (err) {
    const msg = err instanceof Error ? err.message : '上传失败'
    ElMessage.error('上传失败: ' + msg)
  } finally {
    uploading.value = false
  }
}

// 加载列表
async function loadList() {
  loading.value = true
  try {
    datasets.value = await listDatasets()
  } catch (err) {
    const msg = err instanceof Error ? err.message : '加载失败'
    ElMessage.error('加载数据集列表失败: ' + msg)
    datasets.value = []
  } finally {
    loading.value = false
  }
}

// 删除
async function doDelete(id: string) {
  try {
    await ElMessageBox.confirm('确定删除该数据集？', '确认', {
      type: 'warning'
    })
    await deleteDataset(id)
    ElMessage.success('删除成功')
    await loadList()
  } catch (err) {
    if (err !== 'cancel') {
      const msg = err instanceof Error ? err.message : '删除失败'
      ElMessage.error('删除失败: ' + msg)
    }
  }
}

// 更新状态
async function doUpdate(id: string) {
  try {
    await updateDataset(id, 'updated')
    ElMessage.success('更新成功')
    await loadList()
  } catch (err) {
    const msg = err instanceof Error ? err.message : '更新失败'
    ElMessage.error('更新失败: ' + msg)
  }
}

onMounted(() => {
  loadList()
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

.section-title {
  font-size: 16px;
  font-weight: 600;
  margin-bottom: 12px;
  color: #374151;
}
</style>
