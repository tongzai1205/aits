<template>
  <div class="main-layout">
    <!-- Sidebar -->
    <aside
      class="sidebar"
      :class="{ collapsed: appStore.sidebarCollapsed }"
    >
      <!-- Logo -->
      <div class="sidebar-logo">
        <div class="logo-icon">AI</div>
        <span v-show="!appStore.sidebarCollapsed" class="logo-text">AITS</span>
      </div>

      <!-- Navigation Menu -->
      <el-menu
        :default-active="activeMenu"
        :collapse="appStore.sidebarCollapsed"
        :collapse-transition="false"
        router
        class="sidebar-menu"
      >
        <el-menu-item index="/dashboard">
          <el-icon><Odometer /></el-icon>
          <template #title>仪表盘</template>
        </el-menu-item>

        <el-menu-item index="/projects">
          <el-icon><Folder /></el-icon>
          <template #title>项目管理</template>
        </el-menu-item>

        <el-menu-item index="/test-cases">
          <el-icon><Document /></el-icon>
          <template #title>测试用例</template>
        </el-menu-item>

        <el-menu-item index="/api-test">
          <el-icon><Connection /></el-icon>
          <template #title>API测试</template>
        </el-menu-item>

        <el-menu-item index="/web-test">
          <el-icon><Monitor /></el-icon>
          <template #title>Web测试</template>
        </el-menu-item>

        <el-menu-item index="/http-test">
          <el-icon><Promotion /></el-icon>
          <template #title>HTTP测试</template>
        </el-menu-item>

        <el-menu-item index="/ai-config">
          <el-icon><Cpu /></el-icon>
          <template #title>AI配置</template>
        </el-menu-item>

        <el-menu-item index="/scheduled-tasks">
          <el-icon><Timer /></el-icon>
          <template #title>定时任务</template>
        </el-menu-item>
      </el-menu>
    </aside>

    <!-- Main Content Area -->
    <div
      class="main-wrapper"
      :style="{ marginLeft: appStore.sidebarWidth }"
    >
      <!-- Header -->
      <header class="app-header">
        <div class="header-left">
          <el-icon
            class="collapse-btn"
            @click="appStore.toggleSidebar"
          >
            <Fold v-if="!appStore.sidebarCollapsed" />
            <Expand v-else />
          </el-icon>

          <!-- Breadcrumbs -->
          <el-breadcrumb separator="/">
            <el-breadcrumb-item :to="{ path: '/dashboard' }">
              首页
            </el-breadcrumb-item>
            <el-breadcrumb-item
              v-for="item in appStore.breadcrumbs"
              :key="item.path"
              :to="item.path ? { path: item.path } : undefined"
            >
              {{ item.title }}
            </el-breadcrumb-item>
          </el-breadcrumb>
        </div>

        <div class="header-right">
          <!-- User dropdown -->
          <el-dropdown trigger="click" @command="handleCommand">
            <div class="user-info">
              <div class="user-avatar">
                {{ authStore.userName ? authStore.userName.charAt(0).toUpperCase() : 'U' }}
              </div>
              <span class="user-name">{{ authStore.userName || '用户' }}</span>
              <el-icon><ArrowDown /></el-icon>
            </div>
            <template #dropdown>
              <el-dropdown-menu>
                <el-dropdown-item disabled>
                  <el-icon><User /></el-icon>
                  {{ authStore.userEmail }}
                </el-dropdown-item>
                <el-dropdown-item divided command="profile">
                  <el-icon><Setting /></el-icon>
                  个人设置
                </el-dropdown-item>
                <el-dropdown-item command="logout" divided>
                  <el-icon><SwitchButton /></el-icon>
                  退出登录
                </el-dropdown-item>
              </el-dropdown-menu>
            </template>
          </el-dropdown>
        </div>
      </header>

      <!-- Page Content -->
      <main class="app-main">
        <router-view v-slot="{ Component }">
          <transition name="fade-transform" mode="out-in">
            <component :is="Component" :key="route.path" />
          </transition>
        </router-view>
      </main>
    </div>
  </div>
</template>

<script setup>
import { computed, watch } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { useAuthStore } from '@/stores/auth'
import { useAppStore } from '@/stores/app'
import {
  Odometer,
  Folder,
  Document,
  Connection,
  Monitor,
  Promotion,
  Cpu,
  Timer,
  Fold,
  Expand,
  ArrowDown,
  User,
  Setting,
  SwitchButton,
} from '@element-plus/icons-vue'

const route = useRoute()
const router = useRouter()
const authStore = useAuthStore()
const appStore = useAppStore()

// Active menu item based on current route
const activeMenu = computed(() => {
  const { path } = route
  // For project detail pages, highlight the projects menu
  if (path.startsWith('/projects')) {
    return '/projects'
  }
  return path
})

/**
 * Update breadcrumbs based on current route
 */
function updateBreadcrumbs(path) {
  const crumbs = []

  if (path === '/dashboard') {
    crumbs.push({ title: '仪表盘' })
  } else if (path === '/projects') {
    crumbs.push({ title: '项目管理' })
  } else if (path.startsWith('/projects/')) {
    crumbs.push({ title: '项目管理', path: '/projects' })
    crumbs.push({ title: '项目详情' })
  } else if (path === '/test-cases') {
    crumbs.push({ title: '测试用例' })
  } else if (path === '/api-test') {
    crumbs.push({ title: 'API测试' })
  } else if (path === '/web-test') {
    crumbs.push({ title: 'Web测试' })
  } else if (path === '/http-test') {
    crumbs.push({ title: 'HTTP测试' })
  } else if (path === '/ai-config') {
    crumbs.push({ title: 'AI配置' })
  } else if (path === '/scheduled-tasks') {
    crumbs.push({ title: '定时任务' })
  }

  appStore.setBreadcrumbs(crumbs)
}

// Watch route changes to update breadcrumbs
watch(
  () => route.path,
  (path) => {
    updateBreadcrumbs(path)
  },
  { immediate: true }
)

/**
 * Handle dropdown command
 */
const handleCommand = (command) => {
  switch (command) {
    case 'profile':
      // Future: navigate to profile settings
      break
    case 'logout':
      authStore.logout()
      break
    default:
      break
  }
}
</script>

<style lang="scss" scoped>
.main-layout {
  width: 100%;
  height: 100vh;
  overflow: hidden;
}

.main-wrapper {
  display: flex;
  flex-direction: column;
  height: 100vh;
  transition: margin-left 0.3s ease;
  overflow: hidden;
}

.app-main {
  flex: 1;
  overflow-y: auto;
  padding: 20px;
  background: var(--bg-color);
}

/* Route transition */
.fade-transform-enter-active,
.fade-transform-leave-active {
  transition: all 0.2s ease;
}

.fade-transform-enter-from {
  opacity: 0;
  transform: translateX(10px);
}

.fade-transform-leave-to {
  opacity: 0;
  transform: translateX(-10px);
}
</style>
