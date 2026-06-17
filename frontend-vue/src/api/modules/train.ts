import http from '../index'
import type { LogEntry, TrainingStatus, TrainHistory } from '../types'

/** 启动训练 */
export function startTrain(config: Record<string, unknown>): Promise<{
  pid: number
  task_id: string
}> {
  return http.post('/api/train/train', config)
}

/** 停止当前训练 */
export function stopTrain(): Promise<void> {
  return http.post('/api/train/stop')
}

/** 获取日志队列（前端 3s 轮询消费） */
export function getLogs(): Promise<LogEntry[]> {
  return http.get('/api/train/logs')
}

/** 获取训练状态（文件持久化兜底） */
export function getTrainStatus(): Promise<TrainingStatus> {
  return http.get('/api/train/status')
}

/** 历史训练任务 */
export function getTrainHistory(): Promise<TrainHistory[]> {
  return http.get('/api/train/history')
}
