import http from '../index'

/** 获取训练项目列表 */
export function getProjects(): Promise<string[]> {
  return http.get('/api/metrics/projects')
}

/** 获取指定项目的实验列表 */
export function getExperiments(project: string): Promise<string[]> {
  return http.get('/api/metrics/experiments', { params: { project } })
}

/** 获取某实验的指标数据（results.csv） */
export function getMetrics(project: string, exp: string): Promise<Record<string, number[]>> {
  return http.get('/api/metrics/metrics', { params: { project, exp } })
}

/** 获取实验输出的文件列表 */
export function getFiles(project: string, exp: string): Promise<Array<{ name: string; path: string }>> {
  return http.get('/api/metrics/files', { params: { project, exp } })
}

/** 构造文件下载/预览 URL */
export function getFileUrl(project: string, exp: string, path: string): string {
  return `/api/metrics/file?project=${encodeURIComponent(project)}&exp=${encodeURIComponent(exp)}&path=${encodeURIComponent(path)}`
}
