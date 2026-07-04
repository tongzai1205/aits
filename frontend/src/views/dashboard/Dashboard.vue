<template>
  <div class="page-container dashboard-page">
    <!-- Welcome Section -->
    <div class="welcome-section">
      <div class="welcome-text">
        <h1 class="welcome-title">
          {{ greeting }}，{{ authStore.userName || '用户' }}
        </h1>
        <p class="welcome-subtitle">欢迎回到 AITS AI智能测试平台，今天又是高效的一天！</p>
      </div>
      <div class="welcome-date">
        <el-icon><Calendar /></el-icon>
        <span>{{ currentDate }}</span>
      </div>
    </div>

    <!-- Statistics Cards -->
    <el-row :gutter="20" class="stats-row" v-loading="dashboardLoading" element-loading-text="加载中...">
      <el-col :xs="12" :sm="8" :md="4">
        <div class="stat-card">
          <div class="stat-icon blue">
            <el-icon><Folder /></el-icon>
          </div>
          <div class="stat-info">
            <div class="stat-label">项目总数</div>
            <div class="stat-value">{{ stats.projects }}</div>
          </div>
        </div>
      </el-col>
      <el-col :xs="12" :sm="8" :md="4">
        <div class="stat-card">
          <div class="stat-icon green">
            <el-icon><Document /></el-icon>
          </div>
          <div class="stat-info">
            <div class="stat-label">测试用例</div>
            <div class="stat-value">{{ stats.testCases }}</div>
          </div>
        </div>
      </el-col>
      <el-col :xs="12" :sm="8" :md="4">
        <div class="stat-card">
          <div class="stat-icon orange">
            <el-icon><VideoPlay /></el-icon>
          </div>
          <div class="stat-info">
            <div class="stat-label">测试执行</div>
            <div class="stat-value">{{ stats.testRuns }}</div>
          </div>
        </div>
      </el-col>
      <el-col :xs="12" :sm="8" :md="4">
        <div class="stat-card">
          <div class="stat-icon purple">
            <el-icon><Cpu /></el-icon>
          </div>
          <div class="stat-info">
            <div class="stat-label">AI任务</div>
            <div class="stat-value">{{ stats.aiTasks }}</div>
          </div>
        </div>
      </el-col>
      <el-col :xs="12" :sm="8" :md="4">
        <div class="stat-card">
          <div class="stat-icon cyan">
            <el-icon><Collection /></el-icon>
          </div>
          <div class="stat-info">
            <div class="stat-label">HTTP集合</div>
            <div class="stat-value">{{ stats.httpCollections }}</div>
          </div>
        </div>
      </el-col>
      <el-col :xs="12" :sm="8" :md="4">
        <div class="stat-card">
          <div class="stat-icon pink">
            <el-icon><Promotion /></el-icon>
          </div>
          <div class="stat-info">
            <div class="stat-label">HTTP请求</div>
            <div class="stat-value">{{ stats.httpRequests }}</div>
          </div>
        </div>
      </el-col>
    </el-row>

    <!-- Quick Actions & Recent Projects -->
    <el-row :gutter="20" class="content-row">
      <!-- Quick Actions -->
      <el-col :xs="24" :md="8">
        <el-card class="aits-card quick-actions-card">
          <template #header>
            <div class="card-header">
              <span>快捷操作</span>
            </div>
          </template>
          <div class="quick-actions">
            <div class="action-item" @click="$router.push('/projects')">
              <div class="action-icon" style="background: linear-gradient(135deg, #409EFF, #337ecc)">
                <el-icon><Plus /></el-icon>
              </div>
              <span class="action-label">新建项目</span>
            </div>
            <div class="action-item" @click="$router.push('/test-cases')">
              <div class="action-icon" style="background: linear-gradient(135deg, #20c997, #15966e)">
                <el-icon><Document /></el-icon>
              </div>
              <span class="action-label">测试用例</span>
            </div>
            <div class="action-item" @click="$router.push('/http-test')">
              <div class="action-icon" style="background: linear-gradient(135deg, #e6553a, #c0392b)">
                <el-icon><Promotion /></el-icon>
              </div>
              <span class="action-label">HTTP测试</span>
            </div>
            <div class="action-item" @click="$router.push('/api-test')">
              <div class="action-icon" style="background: linear-gradient(135deg, #67C23A, #4fa62c)">
                <el-icon><Connection /></el-icon>
              </div>
              <span class="action-label">API测试</span>
            </div>
            <div class="action-item" @click="$router.push('/web-test')">
              <div class="action-icon" style="background: linear-gradient(135deg, #E6A23C, #cf8a2e)">
                <el-icon><Monitor /></el-icon>
              </div>
              <span class="action-label">Web测试</span>
            </div>
            <div class="action-item" @click="$router.push('/ai-config')">
              <div class="action-icon" style="background: linear-gradient(135deg, #9b59b6, #764ba2)">
                <el-icon><Cpu /></el-icon>
              </div>
              <span class="action-label">AI配置</span>
            </div>
          </div>
        </el-card>
      </el-col>

      <!-- Recent Projects -->
      <el-col :xs="24" :md="16">
        <el-card class="aits-card recent-projects-card">
          <template #header>
            <div class="card-header">
              <span>最近项目</span>
              <el-button type="primary" link @click="$router.push('/projects')">
                查看全部
                <el-icon class="el-icon--right"><ArrowRight /></el-icon>
              </el-button>
            </div>
          </template>
          <div v-if="recentProjects.length" class="project-list">
            <div
              v-for="project in recentProjects"
              :key="project.id"
              class="project-item"
              @click="$router.push(`/projects/${project.id}`)"
            >
              <div class="project-icon">
                <el-icon :size="20"><Folder /></el-icon>
              </div>
              <div class="project-info">
                <div class="project-name">{{ project.name }}</div>
                <div class="project-desc">{{ project.description || '暂无描述' }}</div>
              </div>
              <el-tag
                :type="getStatusType(project.status)"
                size="small"
                effect="light"
              >
                {{ getStatusLabel(project.status) }}
              </el-tag>
              <span class="project-date">{{ formatDate(project.created_at) }}</span>
            </div>
          </div>
          <el-empty v-else description="暂无项目，快来创建一个吧">
            <el-button type="primary" @click="$router.push('/projects')">创建项目</el-button>
          </el-empty>
        </el-card>
      </el-col>
    </el-row>

    <!-- Activity & System Info -->
    <el-row :gutter="20" class="content-row">
      <el-col :xs="24" :md="16">
        <el-card class="aits-card">
          <template #header>
            <div class="card-header">
              <span>最近活动</span>
            </div>
          </template>
          <el-timeline>
            <el-timeline-item
              v-for="(activity, index) in recentActivities"
              :key="index"
              :timestamp="activity.time"
              :type="activity.type"
              placement="top"
            >
              <div class="activity-content">
                <span class="activity-text">{{ activity.content }}</span>
              </div>
            </el-timeline-item>
          </el-timeline>
          <el-empty v-if="!recentActivities.length" description="暂无活动记录" />
        </el-card>
      </el-col>

      <el-col :xs="24" :md="8">
        <el-card class="aits-card system-info-card">
          <template #header>
            <div class="card-header">
              <span>系统信息</span>
            </div>
          </template>
          <div class="system-info-list">
            <div class="info-item">
              <span class="info-label">平台版本</span>
              <el-tag size="small" effect="plain">v{{ systemInfo.version }}</el-tag>
            </div>
            <div class="info-item">
              <span class="info-label">AI模型</span>
              <span class="info-value">{{ systemInfo.ai_models }}</span>
            </div>
            <div class="info-item">
              <span class="info-label">运行状态</span>
              <el-tag :type="systemInfo.status === '正常' ? 'success' : 'danger'" size="small" effect="light">
                {{ systemInfo.status }}
              </el-tag>
            </div>
            <div class="info-item">
              <span class="info-label">最后更新</span>
              <span class="info-value">{{ lastUpdatedText }}</span>
            </div>
          </div>
        </el-card>
      </el-col>
    </el-row>
  </div>
</template>

<script setup>
import { ref, computed, onMounted, onUnmounted } from 'vue'
import { useAuthStore } from '@/stores/auth'
import { useProjectStore } from '@/stores/projects'
import { getDashboardStats } from '@/api/dashboard'
import dayjs from 'dayjs'
import {
  Calendar,
  Folder,
  Document,
  VideoPlay,
  Cpu,
  Plus,
  Connection,
  Monitor,
  ArrowRight,
  Collection,
  Promotion,
  Refresh,
} from '@element-plus/icons-vue'

const authStore = useAuthStore()
const projectStore = useProjectStore()

// Greeting based on time of day
const greeting = computed(() => {
  const hour = new Date().getHours()
  if (hour < 6) return '夜深了'
  if (hour < 9) return '早上好'
  if (hour < 12) return '上午好'
  if (hour < 14) return '中午好'
  if (hour < 18) return '下午好'
  return '晚上好'
})

// Current date formatted
const currentDate = computed(() => {
  return dayjs().format('YYYY年MM月DD日 dddd')
})

// Statistics (from API)
const stats = ref({
  projects: 0,
  testCases: 0,
  testRuns: 0,
  aiTasks: 0,
  httpCollections: 0,
  httpRequests: 0,
  httpTestRuns: 0,
})

// System info (from API)
const systemInfo = ref({
  version: '0.1.0',
  ai_models: '未配置',
  status: '正常',
})

// Recent projects
const recentProjects = ref([])

// Recent activities (from API)
const recentActivities = ref([])

// Dashboard loading state
const dashboardLoading = ref(false)

// Last data refresh timestamp
const lastUpdated = ref(null)

// Display text for last updated time
const lastUpdatedText = computed(() => {
  if (!lastUpdated.value) return '尚未刷新'
  return dayjs(lastUpdated.value).format('HH:mm:ss')
})

// Auto-refresh timer (30 minutes)
const REFRESH_INTERVAL = 30 * 60 * 1000
let refreshTimer = null

// Helper functions
const getStatusType = (status) => {
  const map = { active: 'success', inactive: 'info', archived: 'warning' }
  return map[status] || 'info'
}

const getStatusLabel = (status) => {
  const map = { active: '进行中', inactive: '未激活', archived: '已归档' }
  return map[status] || status
}

const formatDate = (date) => {
  if (!date) return ''
  return dayjs(date).format('MM-DD')
}

// Core data loading function (reusable for initial load + auto-refresh)
const loadDashboardData = async (showLoading = false) => {
  if (showLoading) dashboardLoading.value = true
  try {
    // Fetch projects
    await projectStore.fetchProjects({ page: 1, page_size: 5 })
    recentProjects.value = projectStore.projectList.slice(0, 5)

    // Fetch dashboard stats, system info, and activities
    const data = await getDashboardStats()
    const result = data.data || data
    if (result.stats) {
      stats.value = {
        projects: result.stats.projects || 0,
        testCases: result.stats.testCases || 0,
        testRuns: result.stats.testRuns || 0,
        aiTasks: result.stats.aiTasks || 0,
        httpCollections: result.stats.httpCollections || 0,
        httpRequests: result.stats.httpRequests || 0,
        httpTestRuns: result.stats.httpTestRuns || 0,
      }
    }
    if (result.system_info) {
      systemInfo.value = result.system_info
    }
    if (result.recent_activities) {
      recentActivities.value = result.recent_activities
    }
    // Update last refresh timestamp
    lastUpdated.value = new Date()
  } catch (e) {
    console.error('Failed to load dashboard data:', e)
  } finally {
    if (showLoading) dashboardLoading.value = false
  }
}

// Manual refresh handler
const handleRefresh = () => {
  loadDashboardData(true)
}

// Fetch dashboard data on mount
onMounted(async () => {
  await loadDashboardData(true)
  // Set up 30-minute auto-refresh
  refreshTimer = setInterval(() => {
    loadDashboardData(false)
  }, REFRESH_INTERVAL)
})

// Cleanup timer on unmount
onUnmounted(() => {
  if (refreshTimer) {
    clearInterval(refreshTimer)
    refreshTimer = null
  }
})
</script>

<style lang="scss" scoped>
.dashboard-page {
  .welcome-section {
    display: flex;
    align-items: center;
    justify-content: space-between;
    margin-bottom: 24px;
    padding: 24px 28px;
    background: linear-gradient(135deg, #409EFF 0%, #764ba2 100%);
    border-radius: var(--radius-medium);
    color: #fff;

    .welcome-title {
      font-size: 24px;
      font-weight: 700;
      margin-bottom: 6px;
    }

    .welcome-subtitle {
      font-size: 14px;
      opacity: 0.85;
    }

    .welcome-date {
      display: flex;
      align-items: center;
      gap: 8px;
      font-size: 14px;
      opacity: 0.9;
      white-space: nowrap;
    }
  }

  .stats-row {
    margin-bottom: 20px;
  }

  .content-row {
    margin-bottom: 20px;
  }

  .card-header {
    display: flex;
    align-items: center;
    justify-content: space-between;
    font-weight: 600;
    font-size: 15px;
  }

  // Quick Actions
  .quick-actions {
    display: grid;
    grid-template-columns: 1fr 1fr;
    gap: 16px;
  }

  .action-item {
    display: flex;
    flex-direction: column;
    align-items: center;
    gap: 10px;
    padding: 20px 12px;
    border-radius: var(--radius-medium);
    cursor: pointer;
    transition: all 0.3s ease;
    background: var(--bg-color);

    &:hover {
      transform: translateY(-3px);
      box-shadow: var(--shadow-card);
    }

    .action-icon {
      width: 48px;
      height: 48px;
      border-radius: 12px;
      display: flex;
      align-items: center;
      justify-content: center;
      color: #fff;
      font-size: 22px;
    }

    .action-label {
      font-size: 13px;
      color: var(--text-regular);
      font-weight: 500;
    }
  }

  // Project List
  .project-list {
    .project-item {
      display: flex;
      align-items: center;
      gap: 12px;
      padding: 12px 16px;
      border-radius: var(--radius-base);
      cursor: pointer;
      transition: background 0.2s;

      &:hover {
        background: var(--bg-color);
      }

      & + .project-item {
        border-top: 1px solid var(--border-lighter);
      }

      .project-icon {
        width: 40px;
        height: 40px;
        border-radius: 8px;
        background: rgba(64, 158, 255, 0.1);
        display: flex;
        align-items: center;
        justify-content: center;
        color: var(--primary-color);
        flex-shrink: 0;
      }

      .project-info {
        flex: 1;
        min-width: 0;

        .project-name {
          font-size: 14px;
          font-weight: 500;
          color: var(--text-primary);
          margin-bottom: 2px;
        }

        .project-desc {
          font-size: 12px;
          color: var(--text-secondary);
          overflow: hidden;
          text-overflow: ellipsis;
          white-space: nowrap;
        }
      }

      .project-date {
        font-size: 12px;
        color: var(--text-secondary);
        white-space: nowrap;
      }
    }
  }

  // Activity Timeline
  .activity-content {
    .activity-text {
      font-size: 14px;
      color: var(--text-regular);
    }
  }

  // System Info
  .system-info-list {
    .info-item {
      display: flex;
      align-items: center;
      justify-content: space-between;
      padding: 12px 0;

      & + .info-item {
        border-top: 1px solid var(--border-lighter);
      }

      .info-label {
        font-size: 13px;
        color: var(--text-secondary);
      }

      .info-value {
        font-size: 13px;
        color: var(--text-primary);
        font-weight: 500;
      }
    }
  }
}
</style>
