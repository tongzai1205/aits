<template>
  <div class="page-container project-list-page">
    <!-- Page Header -->
    <div class="page-header">
      <h2 class="page-title">项目管理</h2>
      <div class="page-actions">
        <el-input
          v-model="searchKeyword"
          placeholder="搜索项目名称..."
          :prefix-icon="Search"
          clearable
          style="width: 260px"
          @input="handleSearch"
        />
        <el-button type="primary" @click="openCreateDialog">
          <el-icon><Plus /></el-icon>
          新建项目
        </el-button>
      </div>
    </div>

    <!-- Project Cards Grid -->
    <el-row :gutter="20" v-loading="projectStore.loading">
      <el-col
        v-for="project in projectStore.projectList"
        :key="project.id"
        :xs="24"
        :sm="12"
        :md="8"
        :lg="6"
        class="project-col"
      >
        <el-card class="aits-card project-card" shadow="hover">
          <template #header>
            <div class="card-header">
              <div class="project-name-row">
                <el-icon class="project-card-icon"><Folder /></el-icon>
                <span class="project-name text-ellipsis">{{ project.name }}</span>
              </div>
              <el-dropdown trigger="click" @command="(cmd) => handleCommand(cmd, project)">
                <el-icon class="more-btn"><MoreFilled /></el-icon>
                <template #dropdown>
                  <el-dropdown-menu>
                    <el-dropdown-item command="view">
                      <el-icon><View /></el-icon>查看详情
                    </el-dropdown-item>
                    <el-dropdown-item command="edit">
                      <el-icon><Edit /></el-icon>编辑
                    </el-dropdown-item>
                    <el-dropdown-item command="delete" divided>
                      <el-icon color="var(--danger-color)"><Delete /></el-icon>
                      <span style="color: var(--danger-color)">删除</span>
                    </el-dropdown-item>
                  </el-dropdown-menu>
                </template>
              </el-dropdown>
            </div>
          </template>

          <div class="project-card-body" @click="$router.push(`/projects/${project.id}`)">
            <p class="project-desc">
              {{ project.description || '暂无描述信息' }}
            </p>
            <div class="project-meta">
              <el-tag
                :type="getStatusType(project.status)"
                size="small"
                effect="light"
              >
                {{ getStatusLabel(project.status) }}
              </el-tag>
              <span class="meta-item">
                <el-icon><User /></el-icon>
                {{ project.member_count || 0 }} 人
              </span>
            </div>
            <div class="project-footer">
              <span class="created-date">
                <el-icon><Calendar /></el-icon>
                {{ formatDate(project.created_at) }}
              </span>
            </div>
          </div>
        </el-card>
      </el-col>

      <!-- Empty state -->
      <el-col :span="24" v-if="!projectStore.loading && !projectStore.projectList.length">
        <el-empty description="暂无项目">
          <el-button type="primary" @click="openCreateDialog">创建第一个项目</el-button>
        </el-empty>
      </el-col>
    </el-row>

    <!-- Pagination -->
    <div class="pagination-wrapper" v-if="projectStore.total > pageSize">
      <el-pagination
        v-model:current-page="currentPage"
        :page-size="pageSize"
        :total="projectStore.total"
        layout="total, prev, pager, next"
        @current-change="handlePageChange"
      />
    </div>

    <!-- Create/Edit Dialog -->
    <el-dialog
      v-model="dialogVisible"
      :title="isEditing ? '编辑项目' : '新建项目'"
      width="520px"
      class="aits-dialog"
      :close-on-click-modal="false"
      @closed="resetForm"
    >
      <el-form
        ref="projectFormRef"
        :model="projectForm"
        :rules="projectRules"
        label-width="80px"
      >
        <el-form-item label="项目名称" prop="name">
          <el-input
            v-model="projectForm.name"
            placeholder="请输入项目名称"
            maxlength="100"
            show-word-limit
          />
        </el-form-item>
        <el-form-item label="项目描述" prop="description">
          <el-input
            v-model="projectForm.description"
            type="textarea"
            :rows="4"
            placeholder="请输入项目描述"
            maxlength="500"
            show-word-limit
          />
        </el-form-item>
        <el-form-item label="项目状态" prop="status">
          <el-radio-group v-model="projectForm.status">
            <el-radio-button value="active">进行中</el-radio-button>
            <el-radio-button value="inactive">未激活</el-radio-button>
            <el-radio-button value="archived">已归档</el-radio-button>
          </el-radio-group>
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="dialogVisible = false">取消</el-button>
        <el-button type="primary" :loading="submitLoading" @click="handleSubmit">
          {{ isEditing ? '保存修改' : '创建项目' }}
        </el-button>
      </template>
    </el-dialog>
  </div>
</template>

<script setup>
import { ref, reactive, onMounted } from 'vue'
import { useRouter } from 'vue-router'
import { useProjectStore } from '@/stores/projects'
import { ElMessageBox } from 'element-plus'
import dayjs from 'dayjs'
import {
  Search,
  Plus,
  Folder,
  MoreFilled,
  View,
  Edit,
  Delete,
  User,
  Calendar,
} from '@element-plus/icons-vue'

const router = useRouter()
const projectStore = useProjectStore()

// Search & pagination
const searchKeyword = ref('')
const currentPage = ref(1)
const pageSize = ref(12)

// Dialog state
const dialogVisible = ref(false)
const isEditing = ref(false)
const editingId = ref(null)
const submitLoading = ref(false)
const projectFormRef = ref(null)

const projectForm = reactive({
  name: '',
  description: '',
  status: 'active',
})

const projectRules = {
  name: [
    { required: true, message: '请输入项目名称', trigger: 'blur' },
    { min: 2, max: 100, message: '项目名称长度为2-100个字符', trigger: 'blur' },
  ],
  status: [{ required: true, message: '请选择项目状态', trigger: 'change' }],
}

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
  return dayjs(date).format('YYYY-MM-DD')
}

// Fetch projects
const fetchProjects = () => {
  projectStore.fetchProjects({
    page: currentPage.value,
    page_size: pageSize.value,
    keyword: searchKeyword.value || undefined,
  })
}

// Search handler
let searchTimer = null
const handleSearch = () => {
  clearTimeout(searchTimer)
  searchTimer = setTimeout(() => {
    currentPage.value = 1
    fetchProjects()
  }, 300)
}

// Pagination handler
const handlePageChange = (page) => {
  currentPage.value = page
  fetchProjects()
}

// Open create dialog
const openCreateDialog = () => {
  isEditing.value = false
  editingId.value = null
  Object.assign(projectForm, { name: '', description: '', status: 'active' })
  dialogVisible.value = true
}

// Open edit dialog
const openEditDialog = (project) => {
  isEditing.value = true
  editingId.value = project.id
  Object.assign(projectForm, {
    name: project.name,
    description: project.description || '',
    status: project.status || 'active',
  })
  dialogVisible.value = true
}

// Reset form
const resetForm = () => {
  projectFormRef.value?.resetFields()
  Object.assign(projectForm, { name: '', description: '', status: 'active' })
  isEditing.value = false
  editingId.value = null
}

// Handle dropdown commands
const handleCommand = (command, project) => {
  switch (command) {
    case 'view':
      router.push(`/projects/${project.id}`)
      break
    case 'edit':
      openEditDialog(project)
      break
    case 'delete':
      handleDelete(project)
      break
  }
}

// Handle delete
const handleDelete = async (project) => {
  try {
    await ElMessageBox.confirm(
      `确定要删除项目「${project.name}」吗？此操作不可恢复。`,
      '删除确认',
      {
        confirmButtonText: '确定删除',
        cancelButtonText: '取消',
        type: 'warning',
      }
    )
    await projectStore.deleteProject(project.id)
  } catch (e) {
    // User cancelled or delete failed
  }
}

// Handle form submit
const handleSubmit = async () => {
  const formEl = projectFormRef.value
  if (!formEl) return

  await formEl.validate(async (valid) => {
    if (!valid) return

    submitLoading.value = true
    try {
      let success
      if (isEditing.value) {
        success = await projectStore.updateProject(editingId.value, projectForm)
      } else {
        success = await projectStore.createProject(projectForm)
      }
      if (success) {
        dialogVisible.value = false
      }
    } finally {
      submitLoading.value = false
    }
  })
}

onMounted(() => {
  fetchProjects()
})
</script>

<style lang="scss" scoped>
.project-list-page {
  .project-col {
    margin-bottom: 20px;
  }

  .project-card {
    height: 100%;

    .card-header {
      display: flex;
      align-items: center;
      justify-content: space-between;
    }

    .project-name-row {
      display: flex;
      align-items: center;
      gap: 8px;
      flex: 1;
      min-width: 0;
    }

    .project-card-icon {
      color: var(--primary-color);
      font-size: 18px;
      flex-shrink: 0;
    }

    .project-name {
      font-size: 15px;
      font-weight: 600;
      color: var(--text-primary);
    }

    .more-btn {
      cursor: pointer;
      font-size: 16px;
      color: var(--text-secondary);
      padding: 4px;
      border-radius: 4px;
      transition: all 0.2s;

      &:hover {
        background: var(--bg-color);
        color: var(--text-primary);
      }
    }
  }

  .project-card-body {
    cursor: pointer;

    .project-desc {
      font-size: 13px;
      color: var(--text-secondary);
      line-height: 1.6;
      margin-bottom: 16px;
      min-height: 42px;
      display: -webkit-box;
      -webkit-line-clamp: 2;
      -webkit-box-orient: vertical;
      overflow: hidden;
    }

    .project-meta {
      display: flex;
      align-items: center;
      gap: 12px;
      margin-bottom: 12px;

      .meta-item {
        display: flex;
        align-items: center;
        gap: 4px;
        font-size: 12px;
        color: var(--text-secondary);
      }
    }

    .project-footer {
      display: flex;
      align-items: center;
      justify-content: space-between;
      padding-top: 12px;
      border-top: 1px solid var(--border-lighter);

      .created-date {
        display: flex;
        align-items: center;
        gap: 4px;
        font-size: 12px;
        color: var(--text-secondary);
      }
    }
  }

  .pagination-wrapper {
    display: flex;
    justify-content: center;
    margin-top: 24px;
    padding: 16px 0;
  }
}
</style>
