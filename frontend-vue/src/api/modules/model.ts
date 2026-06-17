import http from '../index'
import type { ModelInfo } from '../types'

/** 获取模型列表 */
export function listModels(): Promise<ModelInfo[]> {
  return http.get('/api/model/list')
}

/** 上传自定义模型 */
export function uploadModel(file: File): Promise<ModelInfo> {
  const form = new FormData()
  form.append('model', file)
  return http.post('/api/model/upload', form)
}

/** 删除模型 */
export function deleteModel(name: string): Promise<void> {
  return http.post('/api/model/delete', { name })
}
