<template>
  <div>
    <el-upload
      class="upload-area"
      :auto-upload="false"
      :show-file-list="false"
      :on-change="handleChange"
      accept="image/*"
      drag
    >
      <el-icon class="el-icon--upload"><UploadFilled /></el-icon>
      <div class="el-upload__text">
        将图片拖到此处或 <em>点击上传</em>
      </div>
    </el-upload>

    <div v-if="previewUrl" class="preview-box">
      <img :src="previewUrl" alt="预览" class="preview-image" />
      <el-button type="danger" size="small" @click="clear" class="clear-btn">
        清除
      </el-button>
    </div>
  </div>
</template>

<script setup lang="ts">
import { ref } from 'vue'
import { UploadFilled } from '@element-plus/icons-vue'
import { ElMessage } from 'element-plus'
import type { UploadFile, UploadRawFile } from 'element-plus'

const previewUrl = ref<string | null>(null)
const selectedFile = ref<File | null>(null)

const emit = defineEmits<{
  'update:file': [file: File | null]
}>()

function handleChange(file: UploadFile) {
  const raw = file.raw as UploadRawFile | undefined
  if (!raw) return

  // 仅允许图片
  if (!raw.type.startsWith('image/')) {
    ElMessage.error('请选择图片文件')
    return
  }

  const reader = new FileReader()
  reader.onload = (e) => {
    previewUrl.value = e.target?.result as string
  }
  reader.readAsDataURL(raw)

  selectedFile.value = raw
  emit('update:file', raw)
}

function clear() {
  previewUrl.value = null
  selectedFile.value = null
  emit('update:file', null)
}
</script>

<style scoped>
.upload-area {
  margin-bottom: 12px;
}

.preview-box {
  position: relative;
  display: inline-block;
  margin-top: 12px;
}

.preview-image {
  max-width: 320px;
  max-height: 200px;
  border: 1px solid #d1d5db;
  border-radius: 6px;
}

.clear-btn {
  position: absolute;
  top: -8px;
  right: -8px;
}
</style>
