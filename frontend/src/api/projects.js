import request from '@/utils/request'

// ==================== Projects ====================

/**
 * Get all projects (paginated)
 * @param {Object} params - { page, page_size, search, status }
 * @returns {Promise}
 */
export const getProjects = (params = {}) => {
  return request.get('/projects/', { params })
}

/**
 * Get a single project by ID
 * @param {number|string} id
 * @returns {Promise}
 */
export const getProject = (id) => {
  return request.get(`/projects/${id}/`)
}

/**
 * Create a new project
 * @param {Object} data - { name, description, status }
 * @returns {Promise}
 */
export const createProject = (data) => {
  return request.post('/projects/', data)
}

/**
 * Update a project
 * @param {number|string} id
 * @param {Object} data
 * @returns {Promise}
 */
export const updateProject = (id, data) => {
  return request.put(`/projects/${id}/`, data)
}

/**
 * Delete a project
 * @param {number|string} id
 * @returns {Promise}
 */
export const deleteProject = (id) => {
  return request.delete(`/projects/${id}/`)
}

// ==================== Environments (nested under project) ====================

/**
 * Get all environments for a project
 * @param {number|string} projectId
 * @param {Object} params
 * @returns {Promise}
 */
export const getEnvironments = (projectId, params = {}) => {
  return request.get(`/projects/${projectId}/environments/`, { params })
}

/**
 * Get a single environment
 * @param {number|string} projectId
 * @param {number|string} envId
 * @returns {Promise}
 */
export const getEnvironment = (projectId, envId) => {
  return request.get(`/projects/${projectId}/environments/${envId}/`)
}

/**
 * Create a new environment for a project
 * @param {number|string} projectId
 * @param {Object} data - { name, base_url, variables, description }
 * @returns {Promise}
 */
export const createEnvironment = (projectId, data) => {
  return request.post(`/projects/${projectId}/environments/`, data)
}

/**
 * Update an environment
 * @param {number|string} projectId
 * @param {number|string} envId
 * @param {Object} data
 * @returns {Promise}
 */
export const updateEnvironment = (projectId, envId, data) => {
  return request.put(`/projects/${projectId}/environments/${envId}/`, data)
}

/**
 * Delete an environment
 * @param {number|string} projectId
 * @param {number|string} envId
 * @returns {Promise}
 */
export const deleteEnvironment = (projectId, envId) => {
  return request.delete(`/projects/${projectId}/environments/${envId}/`)
}

// ==================== Project Members (nested under project) ====================

/**
 * Get all members of a project
 * @param {number|string} projectId
 * @param {Object} params
 * @returns {Promise}
 */
export const getProjectMembers = (projectId, params = {}) => {
  return request.get(`/projects/${projectId}/members/`, { params })
}

/**
 * Add a member to a project
 * @param {number|string} projectId
 * @param {Object} data - { user, role }
 * @returns {Promise}
 */
export const addProjectMember = (projectId, data) => {
  return request.post(`/projects/${projectId}/members/`, data)
}

/**
 * Update a member's role
 * @param {number|string} projectId
 * @param {number|string} memberId
 * @param {Object} data - { role }
 * @returns {Promise}
 */
export const updateProjectMember = (projectId, memberId, data) => {
  return request.put(`/projects/${projectId}/members/${memberId}/`, data)
}

/**
 * Remove a member from a project
 * @param {number|string} projectId
 * @param {number|string} memberId
 * @returns {Promise}
 */
export const removeProjectMember = (projectId, memberId) => {
  return request.delete(`/projects/${projectId}/members/${memberId}/`)
}
