import http from '../index'
import type { ClassificationResult } from '../types'

/**
 * 推理上传图片。
 * 返回 Blob（YOLO 检测图）或 ClassificationResult（分类结果）。
 *
 * 关键：同一端点可能返回 image/png 或 application/json，
 * 必须用 responseType: 'blob' 避免 axios 对二进制数据执行 JSON.parse。
 * 拦截器根据 content-type 自动分流。
 */
export function inferImage(
  file: File,
  model: string,
  heatmap = false
): Promise<Blob | ClassificationResult> {
  const form = new FormData()
  form.append('image', file)
  return http.post('/api/infer/upload', form, {
    params: { model, heatmap },
    responseType: 'blob'
  })
}
