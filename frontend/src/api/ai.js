import request from '@/utils/request'

// ==================== Provider Registry ====================

/**
 * Get all supported AI providers (with presets, base URLs, model lists)
 * @returns {Promise} provider list
 */
export const getProviders = () => {
  return request.get('/ai/providers/')
}

/**
 * Get recommended models for a specific provider
 * @param {string} providerId - e.g., 'openai', 'qwen', 'deepseek'
 * @returns {Promise} provider detail with models
 */
export const getProviderModels = (providerId) => {
  return request.get(`/ai/providers/${providerId}/models/`)
}

// ==================== Model Configs ====================

/**
 * Get all AI model configurations
 * @returns {Promise} model config list
 */
export const getModelConfigs = () => {
  return request.get('/ai/models/')
}

/**
 * Get a single model config by ID
 * @param {number|string} id
 * @returns {Promise} model config detail
 */
export const getModelConfig = (id) => {
  return request.get(`/ai/models/${id}/`)
}

/**
 * Create a new model configuration
 * @param {Object} data - { name, provider, model_name, api_key, api_base_url, temperature, max_tokens, top_p }
 * @returns {Promise} created config
 */
export const createModelConfig = (data) => {
  return request.post('/ai/models/', data)
}

/**
 * Update a model configuration
 * @param {number|string} id
 * @param {Object} data
 * @returns {Promise} updated config
 */
export const updateModelConfig = (id, data) => {
  return request.put(`/ai/models/${id}/`, data)
}

/**
 * Delete a model configuration
 * @param {number|string} id
 * @returns {Promise}
 */
export const deleteModelConfig = (id) => {
  return request.delete(`/ai/models/${id}/`)
}

// ==================== Test Connection ====================

/**
 * Test connection to an AI model provider (without saving)
 * @param {Object} data - { provider, model_name, api_key, api_base_url }
 * @returns {Promise} test result { success, message }
 */
export const testModelConnection = (data) => {
  return request.post('/ai/test-connection/', data)
}

// ==================== AI Tasks ====================

/**
 * Run an AI task using a saved model config
 * @param {Object} data - { model_config_id, prompt, task_type, async_mode }
 * @returns {Promise} task result or task_log_id (if async)
 */
export const generateAITask = (data) => {
  return request.post('/ai/test/generate/', data)
}

/**
 * Get AI task execution logs (paginated)
 * @param {Object} params - { page, page_size, task_type, status }
 * @returns {Promise} paginated task logs
 */
export const getTaskLogs = (params = {}) => {
  return request.get('/ai/logs/', { params })
}

/**
 * Get a single task log by ID
 * @param {number|string} id
 * @returns {Promise} task log detail
 */
export const getTaskLog = (id) => {
  return request.get(`/ai/logs/${id}/`)
}
