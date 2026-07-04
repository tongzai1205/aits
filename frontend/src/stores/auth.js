import { defineStore } from 'pinia'
import { ref, computed } from 'vue'
import { login as loginApi, register as registerApi, logout as logoutApi, getProfile } from '@/api/auth'
import { ElMessage } from 'element-plus'
import router from '@/router'

export const useAuthStore = defineStore('auth', () => {
  // State - safe JSON parse to avoid crash on corrupted localStorage
  let storedUser = null
  try {
    storedUser = JSON.parse(localStorage.getItem('user') || 'null')
  } catch {
    localStorage.removeItem('user')
  }
  const user = ref(storedUser)
  const token = ref(localStorage.getItem('access_token') || '')
  const refreshTokenValue = ref(localStorage.getItem('refresh_token') || '')

  // Getters
  const isAuthenticated = computed(() => !!token.value)
  const isAdmin = computed(() => user.value?.role === 'admin')
  const userName = computed(() => user.value?.username || '')
  const userEmail = computed(() => user.value?.email || '')
  const userRole = computed(() => user.value?.role || '')

  // Actions

  /**
   * Login with credentials
   * @param {Object} credentials - { username, password }
   */
  const login = async (credentials) => {
    try {
      const res = await loginApi(credentials)
      // Backend returns: { message, data: { access, refresh, user } }
      const payload = res.data || res
      const accessToken = payload.access
      const refreshToken = payload.refresh

      token.value = accessToken
      refreshTokenValue.value = refreshToken || ''
      localStorage.setItem('access_token', accessToken)
      if (refreshToken) {
        localStorage.setItem('refresh_token', refreshToken)
      }

      // Save user info from login response directly
      if (payload.user) {
        user.value = payload.user
        localStorage.setItem('user', JSON.stringify(payload.user))
      } else {
        // Fetch user profile if not included in login response
        await fetchProfile()
      }

      ElMessage.success('登录成功')
      return true
    } catch (error) {
      console.error('Login failed:', error)
      return false
    }
  }

  /**
   * Register a new account
   * @param {Object} formData
   */
  const register = async (formData) => {
    try {
      const res = await registerApi(formData)
      // Backend returns tokens on register, auto-login the user
      const payload = res.data || res
      if (payload.access) {
        token.value = payload.access
        refreshTokenValue.value = payload.refresh || ''
        localStorage.setItem('access_token', payload.access)
        if (payload.refresh) {
          localStorage.setItem('refresh_token', payload.refresh)
        }
        if (payload.user) {
          user.value = payload.user
          localStorage.setItem('user', JSON.stringify(payload.user))
        }
        ElMessage.success('注册成功，已自动登录')
      } else {
        ElMessage.success('注册成功，请登录')
      }
      return true
    } catch (error) {
      console.error('Register failed:', error)
      return false
    }
  }

  /**
   * Logout current user
   */
  const logout = async () => {
    try {
      await logoutApi()
    } catch (error) {
      // Continue logout even if API call fails
      console.warn('Logout API call failed:', error)
    } finally {
      clearAuth()
      router.push('/login')
      ElMessage.success('已退出登录')
    }
  }

  /**
   * Fetch current user profile
   */
  const fetchProfile = async () => {
    try {
      const res = await getProfile()
      // Backend returns: { data: {...userFields...} }
      const userData = res.data || res
      user.value = userData
      localStorage.setItem('user', JSON.stringify(userData))
    } catch (error) {
      console.error('Fetch profile failed:', error)
    }
  }

  /**
   * Check if user is authenticated (on app init)
   */
  const checkAuth = () => {
    const storedToken = localStorage.getItem('access_token')
    if (storedToken) {
      token.value = storedToken
      refreshTokenValue.value = localStorage.getItem('refresh_token') || ''
      const storedUser = localStorage.getItem('user')
      if (storedUser) {
        try {
          user.value = JSON.parse(storedUser)
        } catch {
          localStorage.removeItem('user')
          user.value = null
        }
      }
      return true
    }
    return false
  }

  /**
   * Clear all auth state
   */
  const clearAuth = () => {
    user.value = null
    token.value = ''
    refreshTokenValue.value = ''
    localStorage.removeItem('access_token')
    localStorage.removeItem('refresh_token')
    localStorage.removeItem('user')
  }

  return {
    // State
    user,
    token,
    refreshTokenValue,
    // Getters
    isAuthenticated,
    isAdmin,
    userName,
    userEmail,
    userRole,
    // Actions
    login,
    register,
    logout,
    fetchProfile,
    checkAuth,
    clearAuth,
  }
})
