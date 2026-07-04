import request from '@/utils/request'

// ==================== 集合管理 ====================

/** 获取集合列表 */
export const getCollections = (projectId, params = {}) => {
  return request.get(`/projects/${projectId}/http/collections/`, { params })
}

/** 获取集合详情 */
export const getCollection = (projectId, id) => {
  return request.get(`/projects/${projectId}/http/collections/${id}/`)
}

/** 获取集合树形结构 */
export const getCollectionTree = (projectId, id) => {
  return request.get(`/projects/${projectId}/http/collections/${id}/tree/`)
}

/** 创建集合 */
export const createCollection = (projectId, data) => {
  return request.post(`/projects/${projectId}/http/collections/`, data)
}

/** 更新集合 */
export const updateCollection = (projectId, id, data) => {
  return request.patch(`/projects/${projectId}/http/collections/${id}/`, data)
}

/** 删除集合 */
export const deleteCollection = (projectId, id) => {
  return request.delete(`/projects/${projectId}/http/collections/${id}/`)
}

// ==================== 文件夹管理 ====================

/** 获取集合下的文件夹列表 */
export const getFolders = (projectId, collectionId) => {
  return request.get(`/projects/${projectId}/http/collections/${collectionId}/folders/`)
}

/** 创建文件夹 */
export const createFolder = (projectId, collectionId, data) => {
  return request.post(`/projects/${projectId}/http/collections/${collectionId}/folders/`, data)
}

/** 更新文件夹 */
export const updateFolder = (projectId, collectionId, id, data) => {
  return request.patch(`/projects/${projectId}/http/collections/${collectionId}/folders/${id}/`, data)
}

/** 删除文件夹 */
export const deleteFolder = (projectId, collectionId, id) => {
  return request.delete(`/projects/${projectId}/http/collections/${collectionId}/folders/${id}/`)
}

// ==================== HTTP 请求管理 ====================

/** 获取集合下的请求列表 */
export const getRequests = (projectId, collectionId, params = {}) => {
  return request.get(`/projects/${projectId}/http/collections/${collectionId}/requests/`, { params })
}

/** 获取请求详情 */
export const getRequest = (projectId, collectionId, id) => {
  return request.get(`/projects/${projectId}/http/collections/${collectionId}/requests/${id}/`)
}

/** 创建请求 */
export const createRequest = (projectId, collectionId, data) => {
  return request.post(`/projects/${projectId}/http/collections/${collectionId}/requests/`, data)
}

/** 更新请求 */
export const updateRequest = (projectId, collectionId, id, data) => {
  return request.patch(`/projects/${projectId}/http/collections/${collectionId}/requests/${id}/`, data)
}

/** 删除请求 */
export const deleteRequest = (projectId, collectionId, id) => {
  return request.delete(`/projects/${projectId}/http/collections/${collectionId}/requests/${id}/`)
}

/** 执行已保存的请求 */
export const executeRequest = (projectId, collectionId, id, data = {}) => {
  return request.post(`/projects/${projectId}/http/collections/${collectionId}/requests/${id}/execute/`, data, {
    timeout: 60000,
  })
}

// ==================== 直接发送请求 ====================

/** 直接发送 HTTP 请求 (不依赖已保存的请求定义) */
export const sendRequest = (projectId, data) => {
  return request.post(`/projects/${projectId}/http/execute/`, data, {
    timeout: 60000,
  })
}

// ==================== 环境变量 ====================

/** 获取环境变量列表 */
export const getEnvironments = (projectId, params = {}) => {
  return request.get(`/projects/${projectId}/http/environments/`, { params })
}

/** 创建环境变量 */
export const createEnvironment = (projectId, data) => {
  return request.post(`/projects/${projectId}/http/environments/`, data)
}

/** 更新环境变量 */
export const updateEnvironment = (projectId, id, data) => {
  return request.patch(`/projects/${projectId}/http/environments/${id}/`, data)
}

/** 删除环境变量 */
export const deleteEnvironment = (projectId, id) => {
  return request.delete(`/projects/${projectId}/http/environments/${id}/`)
}

/** 激活环境变量 */
export const activateEnvironment = (projectId, id) => {
  return request.post(`/projects/${projectId}/http/environments/${id}/activate/`)
}

// ==================== 测试套件 ====================

/** 获取集合下的测试套件列表 */
export const getTestSuites = (projectId, collectionId, params = {}) => {
  return request.get(`/projects/${projectId}/http/collections/${collectionId}/suites/`, { params })
}

/** 获取测试套件详情 (含步骤) */
export const getTestSuite = (projectId, collectionId, id) => {
  return request.get(`/projects/${projectId}/http/collections/${collectionId}/suites/${id}/`)
}

/** 创建测试套件 */
export const createTestSuite = (projectId, collectionId, data) => {
  return request.post(`/projects/${projectId}/http/collections/${collectionId}/suites/`, data)
}

/** 更新测试套件 */
export const updateTestSuite = (projectId, collectionId, id, data) => {
  return request.patch(`/projects/${projectId}/http/collections/${collectionId}/suites/${id}/`, data)
}

/** 删除测试套件 */
export const deleteTestSuite = (projectId, collectionId, id) => {
  return request.delete(`/projects/${projectId}/http/collections/${collectionId}/suites/${id}/`)
}

/** 添加步骤到套件 */
export const addSuiteStep = (projectId, collectionId, suiteId, data) => {
  return request.post(`/projects/${projectId}/http/collections/${collectionId}/suites/${suiteId}/steps/`, data)
}

/** 更新套件步骤 */
export const updateSuiteStep = (projectId, collectionId, suiteId, stepId, data) => {
  return request.put(`/projects/${projectId}/http/collections/${collectionId}/suites/${suiteId}/steps/${stepId}/`, data)
}

/** 移除套件步骤 */
export const removeSuiteStep = (projectId, collectionId, suiteId, stepId) => {
  return request.delete(`/projects/${projectId}/http/collections/${collectionId}/suites/${suiteId}/steps/${stepId}/remove/`)
}

/** 执行测试套件 */
export const runTestSuite = (projectId, collectionId, suiteId, data = {}) => {
  return request.post(`/projects/${projectId}/http/collections/${collectionId}/suites/${suiteId}/run/`, data, {
    timeout: 300000,
  })
}

// ==================== 执行记录 ====================

/** 获取测试执行记录列表 */
export const getTestRuns = (projectId, params = {}) => {
  return request.get(`/projects/${projectId}/http/test-runs/`, { params })
}

/** 获取执行记录详情 */
export const getTestRun = (projectId, id) => {
  return request.get(`/projects/${projectId}/http/test-runs/${id}/`)
}

// ==================== 请求历史 ====================

/** 获取请求历史 */
export const getRequestHistory = (projectId, params = {}) => {
  return request.get(`/projects/${projectId}/http/history/`, { params })
}

/** 获取历史详情 */
export const getRequestHistoryDetail = (projectId, id) => {
  return request.get(`/projects/${projectId}/http/history/${id}/`)
}

// ==================== 测试报告 ====================

/** 获取测试报告列表 */
export const getTestReports = (projectId, params = {}) => {
  return request.get(`/projects/${projectId}/http/reports/`, { params })
}

/** 获取报告详情 */
export const getTestReport = (projectId, id) => {
  return request.get(`/projects/${projectId}/http/reports/${id}/`)
}
