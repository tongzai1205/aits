<template>
  <div class="page-container project-detail-page" v-loading="projectStore.loading">
    <!-- Project Header -->
    <div class="project-header" v-if="project">
      <div class="header-left">
        <el-button text @click="$router.push('/projects')">
          <el-icon><ArrowLeft /></el-icon>
          返回列表
        </el-button>
        <div class="project-title-row">
          <div class="project-icon">
            <el-icon :size="24"><Folder /></el-icon>
          </div>
          <div class="project-title-info">
            <h2 class="project-title">{{ project.name }}</h2>
            <p class="project-desc">{{ project.description || '暂无描述' }}</p>
          </div>
          <el-tag
            :type="getStatusType(project.status)"
            effect="light"
            size="large"
          >
            {{ getStatusLabel(project.status) }}
          </el-tag>
        </div>
      </div>
      <div class="header-right">
        <el-button @click="openEditDialog">
          <el-icon><Edit /></el-icon>
          编辑
        </el-button>
        <el-button type="danger" plain @click="handleDelete">
          <el-icon><Delete /></el-icon>
          删除
        </el-button>
      </div>
    </div>

    <!-- Tabs -->
    <el-tabs v-model="activeTab" class="detail-tabs" v-if="project">
      <!-- Overview Tab -->
      <el-tab-pane label="概览" name="overview">
        <el-row :gutter="20">
          <el-col :xs="24" :md="16">
            <el-card class="aits-card">
              <template #header>
                <span>项目概览</span>
              </template>
              <el-descriptions :column="2" border>
                <el-descriptions-item label="项目名称">{{ project.name }}</el-descriptions-item>
                <el-descriptions-item label="项目状态">
                  <el-tag :type="getStatusType(project.status)" size="small">
                    {{ getStatusLabel(project.status) }}
                  </el-tag>
                </el-descriptions-item>
                <el-descriptions-item label="创建时间">{{ formatDate(project.created_at) }}</el-descriptions-item>
                <el-descriptions-item label="更新时间">{{ formatDate(project.updated_at) }}</el-descriptions-item>
                <el-descriptions-item label="项目描述" :span="2">
                  {{ project.description || '暂无描述' }}
                </el-descriptions-item>
              </el-descriptions>
            </el-card>
          </el-col>
          <el-col :xs="24" :md="8">
            <el-card class="aits-card">
              <template #header>
                <span>快速统计</span>
              </template>
              <div class="quick-stats">
                <div class="stat-item">
                  <el-icon :size="20" color="#409EFF"><Document /></el-icon>
                  <span class="stat-num">{{ overviewStats.apiCases }}</span>
                  <span class="stat-label">API用例</span>
                </div>
                <div class="stat-item">
                  <el-icon :size="20" color="#67C23A"><Monitor /></el-icon>
                  <span class="stat-num">{{ overviewStats.webCases }}</span>
                  <span class="stat-label">Web用例</span>
                </div>
                <div class="stat-item">
                  <el-icon :size="20" color="#E6A23C"><Connection /></el-icon>
                  <span class="stat-num">{{ overviewStats.environments }}</span>
                  <span class="stat-label">测试环境</span>
                </div>
                <div class="stat-item">
                  <el-icon :size="20" color="#9b59b6"><User /></el-icon>
                  <span class="stat-num">{{ overviewStats.members }}</span>
                  <span class="stat-label">项目成员</span>
                </div>
              </div>
            </el-card>
          </el-col>
        </el-row>
      </el-tab-pane>

      <!-- Environment Management Tab -->
      <el-tab-pane label="环境管理" name="environments">
        <div class="tab-header">
          <el-button type="primary" @click="openEnvDialog">
            <el-icon><Plus /></el-icon>
            新建环境
          </el-button>
        </div>
        <el-table
          :data="projectStore.environments"
          stripe
          border
          style="width: 100%"
        >
          <el-table-column prop="name" label="环境名称" min-width="120" />
          <el-table-column prop="env_type" label="类型" width="100">
            <template #default="{ row }">
              <el-tag size="small" :type="getEnvTypeTag(row.env_type)">
                {{ getEnvTypeLabel(row.env_type) }}
              </el-tag>
            </template>
          </el-table-column>
          <el-table-column prop="base_url" label="Base URL" min-width="200" show-overflow-tooltip />
          <el-table-column prop="description" label="描述" min-width="160" show-overflow-tooltip />
          <el-table-column label="操作" width="160" fixed="right">
            <template #default="{ row }">
              <el-button type="primary" link size="small" @click="openEnvDialog(row)">
                编辑
              </el-button>
              <el-button type="danger" link size="small" @click="handleDeleteEnv(row)">
                删除
              </el-button>
            </template>
          </el-table-column>
          <template #empty>
            <el-empty description="暂无环境配置" :image-size="80">
              <el-button type="primary" size="small" @click="openEnvDialog">添加环境</el-button>
            </el-empty>
          </template>
        </el-table>
      </el-tab-pane>

      <!-- API Test Tab (Placeholder) -->
      <el-tab-pane label="API测试" name="api-test">
        <div class="placeholder-content">
          <el-empty description="API测试功能即将上线">
            <template #image>
              <el-icon :size="64" color="var(--primary-color)"><Connection /></el-icon>
            </template>
            <p>支持接口管理、用例自动生成、批量执行和测试报告</p>
          </el-empty>
        </div>
      </el-tab-pane>

      <!-- Web Test Tab (Placeholder) -->
      <el-tab-pane label="Web测试" name="web-test">
        <div class="placeholder-content">
          <el-empty description="Web测试功能即将上线">
            <template #image>
              <el-icon :size="64" color="var(--primary-color)"><Monitor /></el-icon>
            </template>
            <p>支持页面元素定位、UI自动化、截图对比和兼容性测试</p>
          </el-empty>
        </div>
      </el-tab-pane>

      <!-- Member Management Tab -->
      <el-tab-pane label="成员管理" name="members">
        <div class="tab-header">
          <el-button type="primary" @click="showAddMemberDialog = true">
            <el-icon><Plus /></el-icon>
            添加成员
          </el-button>
        </div>
        <el-table
          :data="projectStore.members"
          stripe
          border
          style="width: 100%"
        >
          <el-table-column prop="user_detail.username" label="用户名" min-width="120">
            <template #default="{ row }">
              {{ row.user_detail?.username || row.user?.username || '-' }}
            </template>
          </el-table-column>
          <el-table-column prop="user_detail.email" label="邮箱" min-width="180">
            <template #default="{ row }">
              {{ row.user_detail?.email || row.user?.email || '-' }}
            </template>
          </el-table-column>
          <el-table-column prop="role" label="角色" width="120">
            <template #default="{ row }">
              <el-tag size="small" :type="row.role === 'owner' ? 'danger' : 'info'">
                {{ getMemberRoleLabel(row.role) }}
              </el-tag>
            </template>
          </el-table-column>
          <el-table-column prop="joined_at" label="加入时间" width="160">
            <template #default="{ row }">
              {{ formatDate(row.joined_at || row.created_at) }}
            </template>
          </el-table-column>
          <el-table-column label="操作" width="120" fixed="right">
            <template #default="{ row }">
              <el-button
                v-if="row.role !== 'owner'"
                type="danger"
                link
                size="small"
                @click="handleRemoveMember(row)"
              >
                移除
              </el-button>
            </template>
          </el-table-column>
          <template #empty>
            <el-empty description="暂无成员信息" :image-size="80" />
          </template>
        </el-table>
      </el-tab-pane>
    </el-tabs>

    <!-- Edit Project Dialog -->
    <el-dialog
      v-model="editDialogVisible"
      title="编辑项目"
      width="520px"
      class="aits-dialog"
      :close-on-click-modal="false"
    >
      <el-form
        ref="editFormRef"
        :model="editForm"
        :rules="editRules"
        label-width="80px"
      >
        <el-form-item label="项目名称" prop="name">
          <el-input v-model="editForm.name" placeholder="请输入项目名称" maxlength="100" show-word-limit />
        </el-form-item>
        <el-form-item label="项目描述" prop="description">
          <el-input v-model="editForm.description" type="textarea" :rows="4" placeholder="请输入项目描述" maxlength="500" show-word-limit />
        </el-form-item>
        <el-form-item label="项目状态" prop="status">
          <el-radio-group v-model="editForm.status">
            <el-radio-button value="active">进行中</el-radio-button>
            <el-radio-button value="inactive">未激活</el-radio-button>
            <el-radio-button value="archived">已归档</el-radio-button>
          </el-radio-group>
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="editDialogVisible = false">取消</el-button>
        <el-button type="primary" :loading="submitLoading" @click="handleEditSubmit">保存修改</el-button>
      </template>
    </el-dialog>

    <!-- Environment Dialog -->
    <el-dialog
      v-model="envDialogVisible"
      :title="isEditingEnv ? '编辑环境' : '新建环境'"
      width="520px"
      class="aits-dialog"
      :close-on-click-modal="false"
      @closed="resetEnvForm"
    >
      <el-form
        ref="envFormRef"
        :model="envForm"
        :rules="envRules"
        label-width="80px"
      >
        <el-form-item label="环境名称" prop="name">
          <el-input v-model="envForm.name" placeholder="如：开发环境、测试环境" />
        </el-form-item>
        <el-form-item label="环境类型" prop="env_type">
          <el-select v-model="envForm.env_type" placeholder="请选择环境类型" style="width: 100%">
            <el-option label="开发环境" value="development" />
            <el-option label="测试环境" value="testing" />
            <el-option label="预发布环境" value="staging" />
            <el-option label="生产环境" value="production" />
          </el-select>
        </el-form-item>
        <el-form-item label="Base URL" prop="base_url">
          <el-input v-model="envForm.base_url" placeholder="如：https://api.example.com" />
        </el-form-item>
        <el-form-item label="描述" prop="description">
          <el-input v-model="envForm.description" type="textarea" :rows="3" placeholder="环境描述（选填）" />
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="envDialogVisible = false">取消</el-button>
        <el-button type="primary" :loading="envSubmitLoading" @click="handleEnvSubmit">
          {{ isEditingEnv ? '保存修改' : '创建环境' }}
        </el-button>
      </template>
    </el-dialog>

    <!-- Add Member Dialog -->
    <el-dialog
      v-model="showAddMemberDialog"
      title="添加成员"
      width="420px"
      class="aits-dialog"
      :close-on-click-modal="false"
    >
      <el-form ref="memberFormRef" :model="memberForm" label-width="80px">
        <el-form-item label="用户ID" prop="user_id">
          <el-input v-model="memberForm.user_id" placeholder="请输入用户ID" />
        </el-form-item>
        <el-form-item label="角色" prop="role">
          <el-select v-model="memberForm.role" placeholder="请选择角色" style="width: 100%">
            <el-option label="管理员" value="admin" />
            <el-option label="成员" value="member" />
            <el-option label="观察者" value="viewer" />
          </el-select>
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="showAddMemberDialog = false">取消</el-button>
        <el-button type="primary" :loading="memberSubmitLoading" @click="handleAddMember">添加</el-button>
      </template>
    </el-dialog>
  </div>
</template>

<script setup>
import { ref, reactive, computed, onMounted, watch } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { useProjectStore } from '@/stores/projects'
import { ElMessageBox } from 'element-plus'
import dayjs from 'dayjs'
import {
  ArrowLeft,
  Folder,
  Edit,
  Delete,
  Plus,
  Document,
  Monitor,
  Connection,
  User,
} from '@element-plus/icons-vue'

const route = useRoute()
const router = useRouter()
const projectStore = useProjectStore()

// Active tab
const activeTab = ref('overview')

// Computed project
const project = computed(() => projectStore.currentProject)

// Overview stats (mock data)
const overviewStats = ref({
  apiCases: 42,
  webCases: 18,
  environments: 3,
  members: 5,
})

// Helper functions
const getStatusType = (status) => {
  const map = { active: 'success', inactive: 'info', archived: 'warning' }
  return map[status] || 'info'
}

const getStatusLabel = (status) => {
  const map = { active: '进行中', inactive: '未激活', archived: '已归档' }
  return map[status] || status
}

const getEnvTypeTag = (type) => {
  const map = { development: '', testing: 'success', staging: 'warning', production: 'danger' }
  return map[type] || 'info'
}

const getEnvTypeLabel = (type) => {
  const map = { development: '开发', testing: '测试', staging: '预发布', production: '生产' }
  return map[type] || type
}

const getMemberRoleLabel = (role) => {
  const map = { owner: '所有者', admin: '管理员', member: '成员', viewer: '观察者' }
  return map[role] || role
}

const formatDate = (date) => {
  if (!date) return '-'
  return dayjs(date).format('YYYY-MM-DD HH:mm')
}

// Fetch project data
const fetchProjectData = async () => {
  const projectId = route.params.id
  if (!projectId) return

  await projectStore.fetchProject(projectId)
  await Promise.all([
    projectStore.fetchEnvironments(projectId),
    projectStore.fetchMembers(projectId),
  ])
}

// ==================== Edit Project ====================
const editDialogVisible = ref(false)
const submitLoading = ref(false)
const editFormRef = ref(null)

const editForm = reactive({
  name: '',
  description: '',
  status: 'active',
})

const editRules = {
  name: [
    { required: true, message: '请输入项目名称', trigger: 'blur' },
    { min: 2, max: 100, message: '项目名称长度为2-100个字符', trigger: 'blur' },
  ],
}

const openEditDialog = () => {
  if (!project.value) return
  Object.assign(editForm, {
    name: project.value.name,
    description: project.value.description || '',
    status: project.value.status || 'active',
  })
  editDialogVisible.value = true
}

const handleEditSubmit = async () => {
  const formEl = editFormRef.value
  if (!formEl) return
  await formEl.validate(async (valid) => {
    if (!valid) return
    submitLoading.value = true
    try {
      await projectStore.updateProject(project.value.id, editForm)
      editDialogVisible.value = false
    } finally {
      submitLoading.value = false
    }
  })
}

const handleDelete = async () => {
  try {
    await ElMessageBox.confirm(
      `确定要删除项目「${project.value.name}」吗？此操作不可恢复。`,
      '删除确认',
      { confirmButtonText: '确定删除', cancelButtonText: '取消', type: 'warning' }
    )
    const success = await projectStore.deleteProject(project.value.id)
    if (success) {
      router.push('/projects')
    }
  } catch (e) {
    // cancelled
  }
}

// ==================== Environment CRUD ====================
const envDialogVisible = ref(false)
const isEditingEnv = ref(false)
const editingEnvId = ref(null)
const envSubmitLoading = ref(false)
const envFormRef = ref(null)

const envForm = reactive({
  name: '',
  env_type: '',
  base_url: '',
  description: '',
})

const envRules = {
  name: [{ required: true, message: '请输入环境名称', trigger: 'blur' }],
  env_type: [{ required: true, message: '请选择环境类型', trigger: 'change' }],
  base_url: [
    { required: true, message: '请输入Base URL', trigger: 'blur' },
    { type: 'url', message: '请输入正确的URL格式', trigger: 'blur' },
  ],
}

const openEnvDialog = (env = null) => {
  if (env) {
    isEditingEnv.value = true
    editingEnvId.value = env.id
    Object.assign(envForm, {
      name: env.name,
      env_type: env.env_type,
      base_url: env.base_url,
      description: env.description || '',
    })
  } else {
    isEditingEnv.value = false
    editingEnvId.value = null
  }
  envDialogVisible.value = true
}

const resetEnvForm = () => {
  Object.assign(envForm, { name: '', env_type: '', base_url: '', description: '' })
  isEditingEnv.value = false
  editingEnvId.value = null
}

const handleEnvSubmit = async () => {
  const formEl = envFormRef.value
  if (!formEl) return
  await formEl.validate(async (valid) => {
    if (!valid) return
    envSubmitLoading.value = true
    try {
      const projectId = route.params.id
      let success
      if (isEditingEnv.value) {
        success = await projectStore.updateEnvironment(projectId, editingEnvId.value, envForm)
      } else {
        success = await projectStore.createEnvironment(projectId, envForm)
      }
      if (success) {
        envDialogVisible.value = false
      }
    } finally {
      envSubmitLoading.value = false
    }
  })
}

const handleDeleteEnv = async (env) => {
  try {
    await ElMessageBox.confirm(
      `确定要删除环境「${env.name}」吗？`,
      '删除确认',
      { confirmButtonText: '确定删除', cancelButtonText: '取消', type: 'warning' }
    )
    await projectStore.deleteEnvironment(route.params.id, env.id)
  } catch (e) {
    // cancelled
  }
}

// ==================== Member Management ====================
const showAddMemberDialog = ref(false)
const memberSubmitLoading = ref(false)
const memberFormRef = ref(null)

const memberForm = reactive({
  user_id: '',
  role: 'member',
})

const handleAddMember = async () => {
  memberSubmitLoading.value = true
  try {
    await projectStore.addMember(route.params.id, {
      user: memberForm.user_id,
      role: memberForm.role,
    })
    showAddMemberDialog.value = false
    memberForm.user_id = ''
    memberForm.role = 'member'
  } finally {
    memberSubmitLoading.value = false
  }
}

const handleRemoveMember = async (member) => {
  try {
    await ElMessageBox.confirm(
      `确定要移除成员「${member.user?.username || member.user_id}」吗？`,
      '移除确认',
      { confirmButtonText: '确定移除', cancelButtonText: '取消', type: 'warning' }
    )
    await projectStore.removeMember(route.params.id, member.id)
  } catch (e) {
    // cancelled
  }
}

// Watch route changes
watch(() => route.params.id, (newId) => {
  if (newId) fetchProjectData()
})

onMounted(() => {
  fetchProjectData()
})
</script>

<style lang="scss" scoped>
.project-detail-page {
  .project-header {
    display: flex;
    align-items: flex-start;
    justify-content: space-between;
    margin-bottom: 20px;
    padding: 20px 24px;
    background: var(--bg-white);
    border-radius: var(--radius-medium);
    box-shadow: var(--shadow-card);

    .header-left {
      flex: 1;

      .project-title-row {
        display: flex;
        align-items: center;
        gap: 16px;
        margin-top: 12px;
      }

      .project-icon {
        width: 48px;
        height: 48px;
        border-radius: 12px;
        background: rgba(64, 158, 255, 0.1);
        display: flex;
        align-items: center;
        justify-content: center;
        color: var(--primary-color);
        flex-shrink: 0;
      }

      .project-title {
        font-size: 22px;
        font-weight: 700;
        color: var(--text-primary);
        margin-bottom: 4px;
      }

      .project-desc {
        font-size: 13px;
        color: var(--text-secondary);
      }
    }

    .header-right {
      display: flex;
      gap: 8px;
      flex-shrink: 0;
    }
  }

  .detail-tabs {
    background: var(--bg-white);
    border-radius: var(--radius-medium);
    padding: 8px 24px 24px;
    box-shadow: var(--shadow-card);
  }

  .tab-header {
    display: flex;
    justify-content: flex-end;
    margin-bottom: 16px;
  }

  .quick-stats {
    display: grid;
    grid-template-columns: 1fr 1fr;
    gap: 16px;

    .stat-item {
      display: flex;
      flex-direction: column;
      align-items: center;
      gap: 6px;
      padding: 16px;
      border-radius: var(--radius-medium);
      background: var(--bg-color);

      .stat-num {
        font-size: 24px;
        font-weight: 700;
        color: var(--text-primary);
      }

      .stat-label {
        font-size: 12px;
        color: var(--text-secondary);
      }
    }
  }

  .placeholder-content {
    padding: 60px 0;
    text-align: center;

    p {
      color: var(--text-secondary);
      font-size: 14px;
    }
  }
}
</style>
