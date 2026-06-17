import { createApp } from 'vue'
import ElementPlus, { ElMessage } from 'element-plus'
import 'element-plus/dist/index.css'
import './styles/theme.css'
import App from './App.vue'
import router from './router'

const app = createApp(App)

app.use(ElementPlus, { size: 'default' })
app.use(router)

// 全局 Vue 错误处理 — 替代旧 error_boundary.js
app.config.errorHandler = (err, _instance, info) => {
  console.error('[Vue Error]', err, info)
  const msg = err instanceof Error ? err.message : String(err)
  ElMessage.error(msg)
}

// 未捕获 Promise rejection（Vue errorHandler 不覆盖 Promise 异常）
window.addEventListener('unhandledrejection', (event) => {
  const reason = event.reason
  let message = '未知异步错误'
  if (reason instanceof Error) {
    message = reason.message
  } else if (typeof reason === 'string') {
    message = reason
  }
  console.error('[ErrorBoundary] 未捕获的异步异常:', reason)
  ElMessage.error(message)
})

// 未捕获同步异常
window.addEventListener('error', (event) => {
  if (!(event instanceof ErrorEvent)) return
  const { message, filename } = event
  // 过滤浏览器扩展 / CDN 脚本错误
  if (filename && (filename.includes('extension://') || filename.includes('moz-extension://'))) return
  console.error(`[ErrorBoundary] 未捕获的同步异常: ${filename} → ${message}`)
  ElMessage.error(message || '未知同步错误')
})

app.mount('#app')
