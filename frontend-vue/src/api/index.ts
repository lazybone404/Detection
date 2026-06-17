import axios from 'axios'
import { ElMessage } from 'element-plus'
import type { ApiResponse } from './types'
import type { AxiosResponse } from 'axios'

const http = axios.create({
  baseURL: '',
  timeout: 120000
})

// 响应拦截器 — 复刻旧 request.js 行为
http.interceptors.response.use(
  (async (response: AxiosResponse): Promise<any> => {
    const ct = response.headers['content-type']?.toString() || ''

    // 图片 / 二进制响应 → 原样返回 Blob
    if (ct.includes('image')) {
      if (response.data instanceof Blob) return response.data
      return new Blob([response.data], { type: ct })
    }

    // responseType='blob' 时 JSON 响应也是 Blob，需手动解析
    let body: ApiResponse
    if (response.data instanceof Blob) {
      const text = await response.data.text()
      try {
        body = JSON.parse(text)
      } catch {
        throw new Error('后端返回非 JSON 数据')
      }
    } else {
      body = response.data as ApiResponse
    }

    if (body.code !== 200) {
      const errMsg = body.msg || '请求失败'
      ElMessage.error(errMsg)
      return Promise.reject(new Error(errMsg))
    }

    // 自动解包 data.data
    return body.data
  }) as any,

  (async (error: any): Promise<any> => {
    let data = error.response?.data

    // responseType='blob' 时，错误响应也是 Blob，需手动解析
    if (data instanceof Blob) {
      try {
        const text = await data.text()
        data = JSON.parse(text)
      } catch {
        // 无法解析则保留原始 Blob，继续走 fallback
      }
    }

    // 提取后端业务错误消息（兼容 msg / message 两种字段）
    const msg =
      data?.message ||  // 后端异常响应用 message 字段
      data?.msg ||      // 成功响应但 code!=200 用 msg 字段
      error.message ||
      '网络错误'

    // 根据 HTTP 状态码 / 错误码决定提示级别
    const status = error.response?.status || 0
    const errorCode = data?.error_code || 0

    // 未检测到目标(DeteztionError 2002) 或 400 类 → 警告
    if (errorCode === 2002 || (status >= 400 && status < 500)) {
      ElMessage.warning(msg)
    } else {
      ElMessage.error(msg)
    }

    // 返回带有友好消息的 Error（InferView 等可展示具体原因）
    return Promise.reject(new Error(msg))
  }) as any,
)

export default http
