import request from '@/utils/request'

/**
 * Get dashboard statistics, system info, and recent activities
 * @returns {Promise} { stats, system_info, recent_activities }
 */
export const getDashboardStats = () => {
  return request.get('/dashboard/stats/')
}
