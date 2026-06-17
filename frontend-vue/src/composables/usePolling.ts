import { ref, onUnmounted } from 'vue'

/**
 * 通用轮询 composable — 自动在组件卸载时清理 timer
 *
 * @param fn    要重复执行的异步函数
 * @param intervalMs 轮询间隔（毫秒）
 * @param immediate  是否立即执行第一次（默认 true）
 */
export function usePolling(
  fn: () => Promise<void>,
  intervalMs = 3000,
  immediate = true
) {
  const isActive = ref(false)
  const failures = ref(0)
  let timer: ReturnType<typeof setInterval> | null = null

  function start() {
    if (timer) return
    isActive.value = true
    failures.value = 0

    if (immediate) {
      fn().catch(() => {
        failures.value++
      })
    }

    timer = setInterval(async () => {
      try {
        await fn()
        failures.value = 0
      } catch {
        failures.value++
      }
    }, intervalMs)
  }

  function stop() {
    if (timer) {
      clearInterval(timer)
      timer = null
    }
    isActive.value = false
  }

  onUnmounted(() => {
    stop()
  })

  return { isActive, failures, start, stop }
}
