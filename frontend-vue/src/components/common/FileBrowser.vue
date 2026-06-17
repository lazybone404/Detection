<template>
  <div>
    <!-- 文件表格 -->
    <el-table
      :data="files"
      stripe
      border
      size="small"
      empty-text="暂无文件"
      style="width: 100%"
      v-loading="loading"
    >
      <el-table-column prop="name" label="文件名" />
      <el-table-column label="操作" width="180">
        <template #default="{ row }">
          <a :href="row.url" target="_blank" class="file-link">预览</a>
          <a :href="row.url" :download="row.name" class="file-link">下载</a>
        </template>
      </el-table-column>
    </el-table>

    <!-- CSV 预览（仅 results.csv） -->
    <div v-if="csvData" class="csv-preview">
      <h3 class="csv-title">results.csv 预览（前 5 行）</h3>
      <div class="csv-table-wrap">
        <table class="csv-table">
          <thead>
            <tr>
              <th v-for="h in csvData.header" :key="h" class="csv-th">{{ h }}</th>
            </tr>
          </thead>
          <tbody>
            <tr v-for="(row, ri) in csvData.rows" :key="ri">
              <td v-for="(col, ci) in row" :key="ci" class="csv-td">{{ col }}</td>
            </tr>
          </tbody>
        </table>
      </div>
    </div>
  </div>
</template>

<script setup lang="ts">
import { ref, watch } from 'vue'

const props = defineProps<{
  files: Array<{ name: string; path: string; url: string }>
  loading?: boolean
}>()

interface CsvPreview {
  header: string[]
  rows: string[][]
}

const csvData = ref<CsvPreview | null>(null)

watch(
  () => props.files,
  async (newFiles) => {
    // 如果有 results.csv，尝试加载预览
    const csv = newFiles.find(f => f.name === 'results.csv' || f.path.endsWith('results.csv'))
    if (!csv) {
      csvData.value = null
      return
    }

    try {
      const res = await fetch(csv.url)
      if (!res.ok) {
        csvData.value = null
        return
      }
      const text = await res.text()
      const lines = text.trim().split('\n')
      if (lines.length < 2) {
        csvData.value = null
        return
      }
      csvData.value = {
        header: lines[0].split(',').map(s => s.trim()),
        rows: lines.slice(1, 6).map(line => line.split(',').map(s => s.trim()))
      }
    } catch {
      csvData.value = null
    }
  },
  { immediate: true }
)
</script>

<style scoped>
.file-link {
  color: #3b82f6;
  text-decoration: none;
  margin-right: 8px;
  font-size: 14px;
}
.file-link:hover {
  text-decoration: underline;
}

.csv-preview {
  margin-top: 16px;
}

.csv-title {
  font-size: 14px;
  font-weight: 600;
  color: #4b5563;
  margin-bottom: 8px;
}

.csv-table-wrap {
  overflow-x: auto;
}

.csv-table {
  width: 100%;
  font-size: 12px;
  border-collapse: collapse;
}

.csv-th {
  padding: 4px 8px;
  text-align: left;
  border: 1px solid #e5e7eb;
  background: #f9fafb;
}

.csv-td {
  padding: 4px 8px;
  border: 1px solid #e5e7eb;
}
</style>
