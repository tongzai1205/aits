import request from '@/utils/request'

// ==================== 测试套件 CRUD ====================

/**
 * 获取 API 测试套件列表
 */
export const getAPITestSuites = (params = {}) => {
  return request.get('/api-tests/', { params })
}

/**
 * 获取单个套件详情
 */
export const getAPITestSuite = (id) => {
  return request.get(`/api-tests/${id}/`)
}

/**
 * 创建测试套件
 */
export const createAPITestSuite = (data) => {
  return request.post('/api-tests/', data)
}

/**
 * 更新测试套件
 */
export const updateAPITestSuite = (id, data) => {
  return request.put(`/api-tests/${id}/`, data)
}

/**
 * 删除测试套件
 */
export const deleteAPITestSuite = (id) => {
  return request.delete(`/api-tests/${id}/`)
}

// ==================== API 文档解析 ====================

/**
 * 解析 API 文档（OpenAPI/Swagger/Postman）
 * @param {Object} data - { doc_format: 'openapi'|'openapi_yaml'|'postman', content: string }
 */
export const parseAPIDoc = (data) => {
  return request.post('/api-tests/parse-doc/', data)
}

// ==================== AI 生成 ====================

/**
 * AI 生成 API 测试代码
 * @param {Object} data - { suite_id, model_config_id, test_scenarios, code_language, custom_prompt }
 */
export const aiGenerateAPITest = (data) => {
  return request.post('/api-tests/ai-generate/', data, {
    timeout: 180000, // AI 生成可能耗时较长，设置 3 分钟超时
  })
}

/**
 * 下载生成的测试代码
 * @param {number} id - 套件 ID
 */
export const downloadAPITestCode = (id) => {
  return request.get(`/api-tests/${id}/download-code/`, {
    responseType: 'blob',
  })
}

// ==================== 测试用例管理 ====================

/**
 * 获取套件下的测试用例
 */
export const getSuiteCases = (suiteId) => {
  return request.get(`/api-tests/${suiteId}/cases/`)
}

/**
 * 在套件下创建测试用例
 */
export const createSuiteCase = (suiteId, data) => {
  return request.post(`/api-tests/${suiteId}/cases/`, data)
}
