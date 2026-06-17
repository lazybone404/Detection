/** 后端标准响应体 */
export interface ApiResponse<T = unknown> {
  code: number
  msg: string
  data: T
}

/** 模型信息 */
export interface ModelInfo {
  name: string
  path: string
  type: 'classification' | 'detection'
  builtin: boolean
}

/** 数据集信息 */
export interface DatasetInfo {
  id: string
  name: string
  status: string
  created_at: string
}

/** 训练配置 */
export interface TrainConfig {
  modelName: string
  dataset: string
  datasetPath: string
  modelSource: 'local' | 'upload'
  modelSize: string
  modelFile?: File
  epochs: number
  batch: number
  imgsz: number
  lr0: number
  momentum: number
  weight_decay: number
  optimizer: string
  warmup_epochs: number
  warmup_momentum: number
  warmup_bias_lr: number
  hsv_h: number
  hsv_s: number
  hsv_v: number
  iou: number
  cls: number
  mosaic: boolean
  mixup: boolean
  augment: boolean
  rect: boolean
  cache: boolean
  project: string
}

/** 训练日志条目 */
export interface LogEntry {
  type: 'start' | 'epoch' | 'end' | 'error' | 'log' | 'batch'
  epoch?: number
  loss?: number
  message?: string
  total_epochs?: number
}

/** 训练状态 */
export interface TrainingStatus {
  running: boolean
  pid: number | null
  latest_epoch: number
  latest_loss: number | null
  log_count: number
}

/** 训练历史项 */
export interface TrainHistory {
  task_id: string
  model_name: string
  project: string
  status: 'completed' | 'stopped' | 'running'
  created_at: string
}

/** 推理结果（分类） */
export interface ClassificationResult {
  result: string
  probability?: number
  heatmap?: string  // base64 PNG
}

/** 指标数据 */
export interface MetricData {
  epoch: number[]
  train_box_loss: number[]
  val_box_loss: number[]
  precision: number[]
  recall: number[]
  map50: number[]
  map5095: number[]
}
