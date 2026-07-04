import request from '@/utils/request'

// ==================== 测试用例 CRUD ====================

/**
 * 获取测试用例列表（分页 + 筛选）
 * @param {Object} params - { project, page, page_size, case_type, priority, status, module, title, tags, source }
 */
export const getTestCases = (params = {}) => {
  return request.get('/test-cases/', { params })
}

/**
 * 获取单个测试用例详情
 * @param {number} id
 */
export const getTestCase = (id) => {
  return request.get(`/test-cases/${id}/`)
}

/**
 * 创建测试用例
 * @param {Object} data
 */
export const createTestCase = (data) => {
  return request.post('/test-cases/', data)
}

/**
 * 更新测试用例
 * @param {number} id
 * @param {Object} data
 */
export const updateTestCase = (id, data) => {
  return request.put(`/test-cases/${id}/`, data)
}

/**
 * 删除测试用例
 * @param {number} id
 */
export const deleteTestCase = (id) => {
  return request.delete(`/test-cases/${id}/`)
}

// ==================== 导入 ====================

/**
 * 导入测试用例（Excel / Markdown）
 * @param {FormData} formData - { project_id, file, file_type }
 */
export const importTestCases = (formData) => {
  return request.post('/test-cases/import/', formData, {
    headers: { 'Content-Type': 'multipart/form-data' },
  })
}

// ==================== AI 生成 ====================

/**
 * AI 生成测试用例
 * @param {Object} data - { project_id, model_config_id, requirement, case_type, test_scenario, count }
 */
export const aiGenerateTestCases = (data) => {
  return request.post('/test-cases/ai-generate/', data)
}

// ==================== 评审 ====================

/**
 * 提交评审
 * @param {number} id
 */
export const submitReview = (id) => {
  return request.post(`/test-cases/${id}/review/`)
}

/**
 * 审批操作（通过/驳回/需修改）
 * @param {number} id
 * @param {Object} data - { action: 'approve'|'reject'|'needs_revision', comment }
 */
export const approveTestCase = (id, data) => {
  return request.post(`/test-cases/${id}/approve/`, data)
}

// ==================== 批量操作 ====================

/**
 * 批量更新状态
 * @param {Object} data - { case_ids: number[], status: string }
 */
export const batchUpdateStatus = (data) => {
  return request.post('/test-cases/batch-update-status/', data)
}

/**
 * 批量删除测试用例
 * @param {Object} data - { case_ids: number[] }
 */
export const batchDeleteTestCases = (data) => {
  return request.post('/test-cases/batch-delete/', data)
}
