import request from '@/utils/request'

// ==================== 定时任务管理 ====================

/** 获取定时任务列表 */
export const getScheduledTasks = (projectId, params = {}) => {
  return request.get(`/projects/${projectId}/tasks/`, { params })
}

/** 获取定时任务详情 */
export const getScheduledTask = (projectId, id) => {
  return request.get(`/projects/${projectId}/tasks/${id}/`)
}

/** 创建定时任务 */
export const createScheduledTask = (projectId, data) => {
  return request.post(`/projects/${projectId}/tasks/`, data)
}

/** 更新定时任务 */
export const updateScheduledTask = (projectId, id, data) => {
  return request.patch(`/projects/${projectId}/tasks/${id}/`, data)
}

/** 删除定时任务 */
export const deleteScheduledTask = (projectId, id) => {
  return request.delete(`/projects/${projectId}/tasks/${id}/`)
}

/** 手动触发定时任务 */
export const executeScheduledTask = (projectId, id) => {
  return request.post(`/projects/${projectId}/tasks/${id}/execute/`)
}

/** 获取定时任务执行历史 */
export const getScheduledTaskHistory = (projectId, id) => {
  return request.get(`/projects/${projectId}/tasks/${id}/history/`)
}

// ==================== CI/CD 令牌管理 ====================

/** 获取CI/CD令牌列表 */
export const getCICDTokens = (projectId, params = {}) => {
  return request.get(`/projects/${projectId}/tasks/tokens/`, { params })
}

/** 创建CI/CD令牌 */
export const createCICDToken = (projectId, data) => {
  return request.post(`/projects/${projectId}/tasks/tokens/`, data)
}

/** 删除CI/CD令牌 */
export const deleteCICDToken = (projectId, id) => {
  return request.delete(`/projects/${projectId}/tasks/tokens/${id}/`)
}
