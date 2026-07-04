import request from '@/utils/request'

// ==================== Auth ====================

/**
 * Login with username and password
 * @param {Object} data - { username, password }
 * @returns {Promise} { message, data: { access, refresh, user } }
 */
export const login = (data) => {
  return request.post('/auth/login/', data)
}

/**
 * Register a new account
 * @param {Object} data - { username, email, password, phone, role }
 * @returns {Promise} { message, data: { access, refresh, user } }
 */
export const register = (data) => {
  return request.post('/auth/register/', data)
}

/**
 * Logout current user (blacklists refresh token)
 * @param {Object} data - { refresh }
 * @returns {Promise}
 */
export const logout = (data) => {
  return request.post('/auth/logout/', data)
}

/**
 * Refresh access token using refresh token
 * @param {Object} data - { refresh }
 * @returns {Promise} { access, refresh }
 */
export const refreshToken = (data) => {
  return request.post('/auth/refresh/', data)
}

/**
 * Get current user profile
 * @returns {Promise} { data: { ...userFields } }
 */
export const getProfile = () => {
  return request.get('/auth/profile/')
}

/**
 * Update current user profile
 * @param {Object} data - partial user fields
 * @returns {Promise}
 */
export const updateProfile = (data) => {
  return request.put('/auth/profile/', data)
}

/**
 * Change password
 * @param {Object} data - { old_password, new_password }
 * @returns {Promise}
 */
export const changePassword = (data) => {
  return request.post('/auth/change-password/', data)
}
