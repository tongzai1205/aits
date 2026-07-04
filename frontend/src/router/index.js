import { createRouter, createWebHistory } from 'vue-router'

const routes = [
  {
    path: '/login',
    name: 'Login',
    component: () => import('@/views/auth/Login.vue'),
    meta: { public: true, title: '登录' },
  },
  {
    path: '/register',
    name: 'Register',
    component: () => import('@/views/auth/Register.vue'),
    meta: { public: true, title: '注册' },
  },
  {
    path: '/',
    component: () => import('@/layouts/MainLayout.vue'),
    meta: { requiresAuth: true },
    children: [
      {
        path: '',
        redirect: '/dashboard',
      },
      {
        path: 'dashboard',
        name: 'Dashboard',
        component: () => import('@/views/dashboard/Dashboard.vue'),
        meta: { title: '仪表盘', icon: 'Odometer' },
      },
      {
        path: 'projects',
        name: 'ProjectList',
        component: () => import('@/views/projects/ProjectList.vue'),
        meta: { title: '项目管理', icon: 'Folder' },
      },
      {
        path: 'projects/:id',
        name: 'ProjectDetail',
        component: () => import('@/views/projects/ProjectDetail.vue'),
        meta: { title: '项目详情', icon: 'Folder', hidden: true },
      },
      {
        path: 'test-cases',
        name: 'TestCases',
        component: () => import('@/views/test-cases/TestCaseList.vue'),
        meta: { title: '测试用例', icon: 'Document' },
      },
      {
        path: 'api-test',
        name: 'ApiTest',
        component: () => import('@/views/api-test/ApiTestList.vue'),
        meta: { title: 'API测试', icon: 'Connection' },
      },
      {
        path: 'web-test',
        name: 'WebTest',
        component: () => import('@/views/web-test/WebTestList.vue'),
        meta: { title: 'Web测试', icon: 'Monitor' },
      },
      {
        path: 'http-test',
        name: 'HttpTest',
        component: () => import('@/views/http-test/HttpTest.vue'),
        meta: { title: 'HTTP测试', icon: 'Promotion' },
      },
      {
        path: 'ai-config',
        name: 'AIConfig',
        component: () => import('@/views/ai-config/AIConfig.vue'),
        meta: { title: 'AI配置', icon: 'Cpu' },
      },
      {
        path: 'scheduled-tasks',
        name: 'ScheduledTasks',
        component: () => import('@/views/scheduled-tasks/ScheduledTaskList.vue'),
        meta: { title: '定时任务', icon: 'Timer' },
      },
    ],
  },
  {
    path: '/:pathMatch(.*)*',
    name: 'NotFound',
    component: () => import('@/views/NotFound.vue'),
    meta: { public: true, title: '页面未找到' },
  },
]

const router = createRouter({
  history: createWebHistory(),
  routes,
})

// Navigation guard
router.beforeEach((to, from, next) => {
  // Set document title
  const title = to.meta.title ? `${to.meta.title} - AITS` : 'AITS - AI智能测试平台'
  document.title = title

  const token = localStorage.getItem('access_token')
  const isPublic = to.meta.public
  const requiresAuth = to.matched.some((record) => record.meta.requiresAuth)

  if (requiresAuth && !token) {
    // Redirect to login if auth required but no token
    next({ path: '/login', query: { redirect: to.fullPath } })
  } else if (isPublic && token && (to.name === 'Login' || to.name === 'Register')) {
    // Redirect to dashboard if already logged in and trying to access auth pages
    next('/dashboard')
  } else {
    next()
  }
})

export default router
