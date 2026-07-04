import request from '@/utils/request'

// ==================== 测试套件 CRUD ====================

/**
 * 获取 Web/UI 测试套件列表
 */
export const getWebTestSuites = (params = {}) => {
  return request.get('/web-tests/', { params })
}

/**
 * 获取单个套件详情
 */
export const getWebTestSuite = (id) => {
  return request.get(`/web-tests/${id}/`)
}

/**
 * 创建测试套件
 */
export const createWebTestSuite = (data) => {
  return request.post('/web-tests/', data)
}

/**
 * 更新测试套件
 */
export const updateWebTestSuite = (id, data) => {
  return request.put(`/web-tests/${id}/`, data)
}

/**
 * 删除测试套件
 */
export const deleteWebTestSuite = (id) => {
  return request.delete(`/web-tests/${id}/`)
}

// ==================== AI 生成 ====================

/**
 * AI 生成 Web/UI 测试代码
 * @param {Object} data - { suite_id, model_config_id, test_scenarios, code_language, custom_prompt }
 */
export const aiGenerateWebTest = (data) => {
  return request.post('/web-tests/ai-generate/', data, {
    timeout: 180000, // AI 生成可能耗时较长，设置 3 分钟超时
  })
}

/**
 * 下载生成的测试代码
 * @param {number} id - 套件 ID
 */
export const downloadWebTestCode = (id) => {
  return request.get(`/web-tests/${id}/download-code/`, {
    responseType: 'blob',
  })
}

// ==================== 测试用例管理 ====================

/**
 * 获取套件下的测试用例
 */
export const getSuiteCases = (suiteId) => {
  return request.get(`/web-tests/${suiteId}/cases/`)
}

/**
 * 在套件下创建测试用例
 */
export const createSuiteCase = (suiteId, data) => {
  return request.post(`/web-tests/${suiteId}/cases/`, data)
}
