import http from '../index'
import type { DatasetInfo } from '../types'

/** 上传数据集（ZIP 或 YAML） */
export function uploadDataset(file: File): Promise<DatasetInfo> {
  const form = new FormData()
  form.append('file', file)
  return http.post('/api/dataset/upload', form)
}

/** 获取数据集列表 */
export function listDatasets(): Promise<DatasetInfo[]> {
  return http.get('/api/dataset/list')
}

/** 删除数据集 */
export function deleteDataset(id: string): Promise<void> {
  return http.delete(`/api/dataset/${id}`)
}

/** 更新数据集状态 */
export function updateDataset(id: string, status: string): Promise<void> {
  return http.put(`/api/dataset/${id}`, { status })
}
