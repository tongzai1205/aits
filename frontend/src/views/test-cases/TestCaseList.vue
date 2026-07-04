<template>
  <div class="test-case-page">
    <!-- 顶部工具栏 -->
    <div class="toolbar">
      <div class="toolbar-left">
        <el-select
          v-model="filters.project"
          placeholder="选择项目"
          clearable
          style="width: 200px"
          @change="handleFilterChange"
        >
          <el-option
            v-for="p in projects"
            :key="p.id"
            :label="p.name"
            :value="p.id"
          />
        </el-select>

        <el-input
          v-model="filters.title"
          placeholder="搜索用例标题..."
          clearable
          style="width: 220px"
          @clear="handleFilterChange"
          @keyup.enter="handleFilterChange"
        >
          <template #prefix>
            <el-icon><Search /></el-icon>
          </template>
        </el-input>

        <el-select v-model="filters.case_type" placeholder="用例类型" clearable style="width: 130px" @change="handleFilterChange">
          <el-option label="功能测试" value="functional" />
          <el-option label="API测试" value="api" />
          <el-option label="UI测试" value="ui" />
          <el-option label="性能测试" value="performance" />
          <el-option label="安全测试" value="security" />
        </el-select>

        <el-select v-model="filters.priority" placeholder="优先级" clearable style="width: 120px" @change="handleFilterChange">
          <el-option label="P0-致命" value="P0" />
          <el-option label="P1-严重" value="P1" />
          <el-option label="P2-一般" value="P2" />
          <el-option label="P3-轻微" value="P3" />
        </el-select>

        <el-select v-model="filters.status" placeholder="状态" clearable style="width: 130px" @change="handleFilterChange">
          <el-option label="草稿" value="draft" />
          <el-option label="待评审" value="pending_review" />
          <el-option label="已评审" value="reviewed" />
          <el-option label="已驳回" value="rejected" />
        </el-select>
      </div>

      <div class="toolbar-right">
        <el-button type="primary" @click="openCreateDialog">
          <el-icon><Plus /></el-icon> 新建用例
        </el-button>
        <el-button @click="showImportDialog = true">
          <el-icon><Upload /></el-icon> 导入
        </el-button>
        <el-button type="success" @click="showAIDialog = true">
          <el-icon><MagicStick /></el-icon> AI生成
        </el-button>
      </div>
    </div>

    <!-- 批量操作栏 -->
    <div v-if="selectedIds.length > 0" class="batch-bar">
      <span>已选择 {{ selectedIds.length }} 条用例</span>
      <el-button size="small" type="warning" @click="batchSubmitReview">提交评审</el-button>
      <el-button size="small" type="success" @click="batchChangeStatus('reviewed')">标记已评审</el-button>
      <el-button size="small" type="danger" @click="batchDelete">批量删除</el-button>
      <el-button size="small" @click="selectedIds = []">取消选择</el-button>
    </div>

    <!-- 数据表格 -->
    <el-table
      :data="tableData"
      v-loading="loading"
      stripe
      @selection-change="handleSelectionChange"
      style="width: 100%"
    >
      <el-table-column type="selection" width="45" />
      <el-table-column prop="case_id" label="编号" width="100" />
      <el-table-column prop="title" label="用例标题" min-width="220" show-overflow-tooltip>
        <template #default="{ row }">
          <el-link type="primary" @click="showDetail(row)">{{ row.title }}</el-link>
        </template>
      </el-table-column>
      <el-table-column prop="case_type" label="类型" width="100">
        <template #default="{ row }">
          <el-tag size="small" :type="typeTagColor(row.case_type)">
            {{ typeLabel(row.case_type) }}
          </el-tag>
        </template>
      </el-table-column>
      <el-table-column prop="priority" label="优先级" width="90">
        <template #default="{ row }">
          <el-tag size="small" :type="priorityTagColor(row.priority)" effect="dark">
            {{ row.priority }}
          </el-tag>
        </template>
      </el-table-column>
      <el-table-column prop="status" label="状态" width="100">
        <template #default="{ row }">
          <el-tag size="small" :type="statusTagColor(row.status)">
            {{ statusLabel(row.status) }}
          </el-tag>
        </template>
      </el-table-column>
      <el-table-column prop="module" label="模块" width="120" show-overflow-tooltip />
      <el-table-column prop="source" label="来源" width="90">
        <template #default="{ row }">
          <el-tag size="small" effect="plain">{{ sourceLabel(row.source) }}</el-tag>
        </template>
      </el-table-column>
      <el-table-column prop="created_by_detail.username" label="创建人" width="90" />
      <el-table-column prop="created_at" label="创建时间" width="160">
        <template #default="{ row }">
          {{ formatDate(row.created_at) }}
        </template>
      </el-table-column>
      <el-table-column label="操作" width="200" fixed="right">
        <template #default="{ row }">
          <el-button link type="primary" size="small" @click="openEditDialog(row)">编辑</el-button>
          <el-button
            v-if="row.status === 'draft' || row.status === 'rejected'"
            link type="warning" size="small" @click="handleSubmitReview(row)"
          >提交评审</el-button>
          <el-button
            v-if="row.status === 'pending_review'"
            link type="success" size="small" @click="openReviewDialog(row)"
          >评审</el-button>
          <el-popconfirm title="确认删除该用例？" @confirm="handleDelete(row.id)">
            <template #reference>
              <el-button link type="danger" size="small">删除</el-button>
            </template>
          </el-popconfirm>
        </template>
      </el-table-column>
    </el-table>

    <!-- 分页 -->
    <div class="pagination-wrapper">
      <el-pagination
        v-model:current-page="pagination.page"
        v-model:page-size="pagination.pageSize"
        :total="pagination.total"
        :page-sizes="[10, 20, 50]"
        layout="total, sizes, prev, pager, next"
        @size-change="fetchData"
        @current-change="fetchData"
      />
    </div>

    <!-- ==================== 新建/编辑对话框 ==================== -->
    <el-dialog
      v-model="showFormDialog"
      :title="isEditing ? '编辑测试用例' : '新建测试用例'"
      width="720px"
      destroy-on-close
    >
      <el-form ref="formRef" :model="form" :rules="formRules" label-width="90px">
        <el-row :gutter="16">
          <el-col :span="12">
            <el-form-item label="所属项目" prop="project">
              <el-select v-model="form.project" placeholder="选择项目" style="width: 100%">
                <el-option v-for="p in projects" :key="p.id" :label="p.name" :value="p.id" />
              </el-select>
            </el-form-item>
          </el-col>
          <el-col :span="12">
            <el-form-item label="用例编号" prop="case_id">
              <el-input v-model="form.case_id" placeholder="如 TC001（可自动生成）" />
            </el-form-item>
          </el-col>
        </el-row>

        <el-form-item label="用例标题" prop="title">
          <el-input v-model="form.title" placeholder="请输入用例标题" />
        </el-form-item>

        <el-row :gutter="16">
          <el-col :span="8">
            <el-form-item label="用例类型" prop="case_type">
              <el-select v-model="form.case_type" style="width: 100%">
                <el-option label="功能测试" value="functional" />
                <el-option label="API测试" value="api" />
                <el-option label="UI测试" value="ui" />
                <el-option label="性能测试" value="performance" />
                <el-option label="安全测试" value="security" />
              </el-select>
            </el-form-item>
          </el-col>
          <el-col :span="8">
            <el-form-item label="优先级" prop="priority">
              <el-select v-model="form.priority" style="width: 100%">
                <el-option label="P0-致命" value="P0" />
                <el-option label="P1-严重" value="P1" />
                <el-option label="P2-一般" value="P2" />
                <el-option label="P3-轻微" value="P3" />
              </el-select>
            </el-form-item>
          </el-col>
          <el-col :span="8">
            <el-form-item label="所属模块" prop="module">
              <el-input v-model="form.module" placeholder="如：登录模块" />
            </el-form-item>
          </el-col>
        </el-row>

        <el-form-item label="前置条件">
          <el-input v-model="form.precondition" type="textarea" :rows="2" placeholder="执行该用例的前置条件" />
        </el-form-item>

        <el-form-item label="测试步骤">
          <el-input v-model="form.steps" type="textarea" :rows="4" placeholder="每行一个步骤，如：&#10;1. 打开登录页面&#10;2. 输入用户名和密码&#10;3. 点击登录按钮" />
        </el-form-item>

        <el-form-item label="预期结果">
          <el-input v-model="form.expected_result" type="textarea" :rows="3" placeholder="期望的测试结果" />
        </el-form-item>

        <el-form-item label="用例描述">
          <el-input v-model="form.description" type="textarea" :rows="2" placeholder="补充说明（可选）" />
        </el-form-item>

        <el-form-item label="标签">
          <el-select v-model="form.tags" multiple filterable allow-create placeholder="输入标签后回车添加" style="width: 100%">
          </el-select>
        </el-form-item>
      </el-form>

      <template #footer>
        <el-button @click="showFormDialog = false">取消</el-button>
        <el-button type="primary" @click="handleSave" :loading="saving">保存</el-button>
      </template>
    </el-dialog>

    <!-- ==================== 导入对话框 ==================== -->
    <el-dialog v-model="showImportDialog" title="导入测试用例" width="500px" destroy-on-close>
      <el-form label-width="90px">
        <el-form-item label="所属项目">
          <el-select v-model="importForm.project_id" placeholder="选择项目" style="width: 100%">
            <el-option v-for="p in projects" :key="p.id" :label="p.name" :value="p.id" />
          </el-select>
        </el-form-item>
        <el-form-item label="文件格式">
          <el-radio-group v-model="importForm.file_type">
            <el-radio-button value="excel">Excel (.xlsx)</el-radio-button>
            <el-radio-button value="markdown">Markdown (.md)</el-radio-button>
          </el-radio-group>
        </el-form-item>
        <el-form-item label="选择文件">
          <el-upload
            ref="uploadRef"
            :auto-upload="false"
            :limit="1"
            :accept="importForm.file_type === 'excel' ? '.xlsx,.xls' : '.md,.markdown'"
            :on-change="handleFileChange"
            :on-exceed="() => ElMessage.warning('只能上传一个文件')"
          >
            <el-button type="primary" plain>选择文件</el-button>
            <template #tip>
              <div class="el-upload__tip">
                {{ importForm.file_type === 'excel' ? '支持 .xlsx/.xls 格式，首行为表头' : '支持 .md 格式，支持表格或标题列表格式' }}
              </div>
            </template>
          </el-upload>
        </el-form-item>
      </el-form>

      <template #footer>
        <el-button @click="showImportDialog = false">取消</el-button>
        <el-button type="primary" @click="handleImport" :loading="importing">开始导入</el-button>
      </template>
    </el-dialog>

    <!-- ==================== AI 生成对话框 ==================== -->
    <el-dialog v-model="showAIDialog" title="AI 生成测试用例" width="600px" destroy-on-close>
      <el-form label-width="100px">
        <el-form-item label="所属项目">
          <el-select v-model="aiForm.project_id" placeholder="选择项目" style="width: 100%">
            <el-option v-for="p in projects" :key="p.id" :label="p.name" :value="p.id" />
          </el-select>
        </el-form-item>
        <el-form-item label="AI模型">
          <el-select v-model="aiForm.model_config_id" placeholder="选择AI模型" style="width: 100%">
            <el-option
              v-for="c in aiConfigs"
              :key="c.id"
              :label="`${c.name} (${c.provider})`"
              :value="c.id"
            />
          </el-select>
        </el-form-item>
        <el-form-item label="需求描述">
          <el-input
            v-model="aiForm.requirement"
            type="textarea"
            :rows="4"
            placeholder="请详细描述需要测试的功能需求，AI将根据需求生成测试用例"
          />
        </el-form-item>
        <el-form-item label="测试场景">
          <el-input
            v-model="aiForm.test_scenario"
            type="textarea"
            :rows="2"
            placeholder="可选，补充具体的测试场景说明"
          />
        </el-form-item>
        <el-row :gutter="16">
          <el-col :span="12">
            <el-form-item label="用例类型">
              <el-select v-model="aiForm.case_type" style="width: 100%">
                <el-option label="功能测试" value="functional" />
                <el-option label="API测试" value="api" />
                <el-option label="UI测试" value="ui" />
              </el-select>
            </el-form-item>
          </el-col>
          <el-col :span="12">
            <el-form-item label="生成数量">
              <el-input-number v-model="aiForm.count" :min="1" :max="20" style="width: 100%" />
            </el-form-item>
          </el-col>
        </el-row>
      </el-form>

      <template #footer>
        <el-button @click="showAIDialog = false">取消</el-button>
        <el-button type="success" @click="handleAIGenerate" :loading="aiGenerating">
          <el-icon><MagicStick /></el-icon> 开始生成
        </el-button>
      </template>
    </el-dialog>

    <!-- ==================== 评审对话框 ==================== -->
    <el-dialog v-model="showReviewDialog" title="评审测试用例" width="500px" destroy-on-close>
      <div v-if="reviewTarget" class="review-info">
        <p><strong>用例：</strong>{{ reviewTarget.title }}</p>
        <p><strong>编号：</strong>{{ reviewTarget.case_id || '-' }}</p>
        <p><strong>类型：</strong>{{ typeLabel(reviewTarget.case_type) }} | <strong>优先级：</strong>{{ reviewTarget.priority }}</p>
        <hr style="margin: 12px 0; border: none; border-top: 1px solid #eee" />
      </div>
      <el-form label-width="80px">
        <el-form-item label="评审结果">
          <el-radio-group v-model="reviewForm.action">
            <el-radio-button value="approve">通过</el-radio-button>
            <el-radio-button value="reject">驳回</el-radio-button>
            <el-radio-button value="needs_revision">需修改</el-radio-button>
          </el-radio-group>
        </el-form-item>
        <el-form-item label="评审意见">
          <el-input v-model="reviewForm.comment" type="textarea" :rows="3" placeholder="请输入评审意见（可选）" />
        </el-form-item>
      </el-form>

      <template #footer>
        <el-button @click="showReviewDialog = false">取消</el-button>
        <el-button type="primary" @click="handleReview" :loading="reviewing">确认</el-button>
      </template>
    </el-dialog>

    <!-- ==================== 详情抽屉 ==================== -->
    <el-drawer v-model="showDetailDrawer" title="测试用例详情" size="560px" destroy-on-close>
      <div v-if="detailCase" class="detail-content">
        <div class="detail-header">
          <h3>{{ detailCase.title }}</h3>
          <div class="detail-tags">
            <el-tag size="small">{{ detailCase.case_id || '无编号' }}</el-tag>
            <el-tag size="small" :type="typeTagColor(detailCase.case_type)">{{ typeLabel(detailCase.case_type) }}</el-tag>
            <el-tag size="small" :type="priorityTagColor(detailCase.priority)" effect="dark">{{ detailCase.priority }}</el-tag>
            <el-tag size="small" :type="statusTagColor(detailCase.status)">{{ statusLabel(detailCase.status) }}</el-tag>
          </div>
        </div>

        <el-descriptions :column="1" border size="small">
          <el-descriptions-item label="所属模块">{{ detailCase.module || '-' }}</el-descriptions-item>
          <el-descriptions-item label="来源">{{ sourceLabel(detailCase.source) }}</el-descriptions-item>
          <el-descriptions-item label="创建人">{{ detailCase.created_by_detail?.username || '-' }}</el-descriptions-item>
          <el-descriptions-item label="创建时间">{{ formatDate(detailCase.created_at) }}</el-descriptions-item>
          <el-descriptions-item label="更新时间">{{ formatDate(detailCase.updated_at) }}</el-descriptions-item>
        </el-descriptions>

        <div class="detail-section" v-if="detailCase.precondition">
          <h4>前置条件</h4>
          <p>{{ detailCase.precondition }}</p>
        </div>
        <div class="detail-section" v-if="detailCase.steps">
          <h4>测试步骤</h4>
          <pre class="steps-text">{{ detailCase.steps }}</pre>
        </div>
        <div class="detail-section" v-if="detailCase.expected_result">
          <h4>预期结果</h4>
          <p>{{ detailCase.expected_result }}</p>
        </div>
        <div class="detail-section" v-if="detailCase.description">
          <h4>用例描述</h4>
          <p>{{ detailCase.description }}</p>
        </div>

        <!-- 评审记录 -->
        <div class="detail-section" v-if="detailCase.reviews && detailCase.reviews.length">
          <h4>评审记录</h4>
          <div v-for="r in detailCase.reviews" :key="r.id" class="review-item">
            <div class="review-header">
              <el-tag size="small" :type="r.status === 'approved' ? 'success' : r.status === 'rejected' ? 'danger' : 'warning'">
                {{ r.status === 'approved' ? '通过' : r.status === 'rejected' ? '驳回' : '需修改' }}
              </el-tag>
              <span class="review-reviewer">{{ r.reviewer_detail?.username }}</span>
              <span class="review-time">{{ formatDate(r.created_at) }}</span>
            </div>
            <p v-if="r.comment" class="review-comment">{{ r.comment }}</p>
          </div>
        </div>
      </div>
    </el-drawer>
  </div>
</template>

<script setup>
import { ref, reactive, onMounted } from 'vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import { Search, Plus, Upload, MagicStick } from '@element-plus/icons-vue'
import {
  getTestCases, createTestCase, updateTestCase, deleteTestCase,
  importTestCases, aiGenerateTestCases, submitReview, approveTestCase,
  batchUpdateStatus, batchDeleteTestCases,
} from '@/api/testCases'
import { getProjects } from '@/api/projects'
import { getModelConfigs } from '@/api/ai'
import dayjs from 'dayjs'

// ==================== 数据 ====================
const loading = ref(false)
const saving = ref(false)
const importing = ref(false)
const aiGenerating = ref(false)
const reviewing = ref(false)

const tableData = ref([])
const projects = ref([])
const aiConfigs = ref([])
const selectedIds = ref([])

const pagination = reactive({ page: 1, pageSize: 20, total: 0 })

const filters = reactive({
  project: null,
  title: '',
  case_type: '',
  priority: '',
  status: '',
})

// ==================== 表单 ====================
const showFormDialog = ref(false)
const isEditing = ref(false)
const editingId = ref(null)
const formRef = ref(null)
const form = reactive({
  project: null,
  case_id: '',
  title: '',
  case_type: 'functional',
  priority: 'P2',
  module: '',
  precondition: '',
  steps: '',
  expected_result: '',
  description: '',
  tags: [],
})

const formRules = {
  project: [{ required: true, message: '请选择所属项目', trigger: 'change' }],
  title: [{ required: true, message: '请输入用例标题', trigger: 'blur' }],
}

// ==================== 导入 ====================
const showImportDialog = ref(false)
const uploadRef = ref(null)
const importForm = reactive({
  project_id: null,
  file_type: 'excel',
  file: null,
})

// ==================== AI 生成 ====================
const showAIDialog = ref(false)
const aiForm = reactive({
  project_id: null,
  model_config_id: null,
  requirement: '',
  test_scenario: '',
  case_type: 'functional',
  count: 5,
})

// ==================== 评审 ====================
const showReviewDialog = ref(false)
const reviewTarget = ref(null)
const reviewForm = reactive({ action: 'approve', comment: '' })

// ==================== 详情 ====================
const showDetailDrawer = ref(false)
const detailCase = ref(null)

// ==================== 工具函数 ====================
const typeLabel = (t) => ({ functional: '功能测试', api: 'API测试', ui: 'UI测试', performance: '性能测试', security: '安全测试' }[t] || t)
const typeTagColor = (t) => ({ functional: '', api: 'success', ui: 'warning', performance: 'danger', security: 'info' }[t] || '')
const priorityTagColor = (p) => ({ P0: 'danger', P1: 'danger', P2: 'warning', P3: 'info' }[p] || '')
const statusLabel = (s) => ({ draft: '草稿', pending_review: '待评审', reviewed: '已评审', rejected: '已驳回' }[s] || s)
const statusTagColor = (s) => ({ draft: 'info', pending_review: 'warning', reviewed: 'success', rejected: 'danger' }[s] || '')
const sourceLabel = (s) => ({ manual: '手动', import: '导入', ai: 'AI生成' }[s] || s)
const formatDate = (d) => d ? dayjs(d).format('YYYY-MM-DD HH:mm') : '-'

// ==================== 数据加载 ====================
const fetchData = async () => {
  loading.value = true
  try {
    const params = {
      page: pagination.page,
      page_size: pagination.pageSize,
    }
    if (filters.project) params.project = filters.project
    if (filters.title) params.title = filters.title
    if (filters.case_type) params.case_type = filters.case_type
    if (filters.priority) params.priority = filters.priority
    if (filters.status) params.status = filters.status

    const res = await getTestCases(params)
    // Handle both paginated and non-paginated responses
    if (res.results) {
      tableData.value = res.results
      pagination.total = res.count
    } else if (Array.isArray(res.data)) {
      tableData.value = res.data
      pagination.total = res.data.length
    } else {
      tableData.value = []
    }
  } catch (e) {
    console.error('Failed to fetch test cases:', e)
  } finally {
    loading.value = false
  }
}

const fetchProjects = async () => {
  try {
    const res = await getProjects({ page_size: 100 })
    projects.value = res.results || res.data || []
  } catch (e) {
    console.error('Failed to fetch projects:', e)
  }
}

const fetchAIConfigs = async () => {
  try {
    const res = await getModelConfigs()
    aiConfigs.value = (res.results || res.data || []).filter(c => c.is_active)
  } catch (e) {
    console.error('Failed to fetch AI configs:', e)
  }
}

const handleFilterChange = () => {
  pagination.page = 1
  fetchData()
}

// ==================== CRUD ====================
const openCreateDialog = () => {
  isEditing.value = false
  editingId.value = null
  Object.assign(form, {
    project: filters.project || null,
    case_id: '',
    title: '',
    case_type: 'functional',
    priority: 'P2',
    module: '',
    precondition: '',
    steps: '',
    expected_result: '',
    description: '',
    tags: [],
  })
  showFormDialog.value = true
}

const openEditDialog = async (row) => {
  isEditing.value = true
  editingId.value = row.id
  try {
    const res = await getTestCases({}) // We'll use the list data for now
    // Use row data directly since list serializer has most fields
    Object.assign(form, {
      project: row.project || filters.project,
      case_id: row.case_id || '',
      title: row.title,
      case_type: row.case_type,
      priority: row.priority,
      module: row.module || '',
      precondition: row.precondition || '',
      steps: row.steps || '',
      expected_result: row.expected_result || '',
      description: row.description || '',
      tags: row.tags || [],
    })
    showFormDialog.value = true
  } catch (e) {
    ElMessage.error('获取用例详情失败')
  }
}

const handleSave = async () => {
  if (!formRef.value) return
  await formRef.value.validate(async (valid) => {
    if (!valid) return
    saving.value = true
    try {
      const data = { ...form }
      if (isEditing.value) {
        await updateTestCase(editingId.value, data)
        ElMessage.success('用例已更新')
      } else {
        await createTestCase(data)
        ElMessage.success('用例已创建')
      }
      showFormDialog.value = false
      fetchData()
    } catch (e) {
      ElMessage.error(e.response?.data?.message || '保存失败')
    } finally {
      saving.value = false
    }
  })
}

const handleDelete = async (id) => {
  try {
    await deleteTestCase(id)
    ElMessage.success('用例已删除')
    fetchData()
  } catch (e) {
    ElMessage.error('删除失败')
  }
}

// ==================== 导入 ====================
const handleFileChange = (file) => {
  importForm.file = file.raw
}

const handleImport = async () => {
  if (!importForm.project_id) {
    ElMessage.warning('请选择所属项目')
    return
  }
  if (!importForm.file) {
    ElMessage.warning('请选择文件')
    return
  }

  importing.value = true
  try {
    const formData = new FormData()
    formData.append('project_id', importForm.project_id)
    formData.append('file', importForm.file)
    formData.append('file_type', importForm.file_type)

    const res = await importTestCases(formData)
    ElMessage.success(res.message || `成功导入 ${res.imported} 条用例`)
    showImportDialog.value = false
    // Reset
    importForm.file = null
    if (uploadRef.value) uploadRef.value.clearFiles()
    fetchData()
  } catch (e) {
    const errors = e.response?.data?.errors
    if (errors && errors.length) {
      ElMessage.warning(`导入完成，但有 ${errors.length} 条数据有问题`)
    } else {
      ElMessage.error(e.response?.data?.message || '导入失败')
    }
  } finally {
    importing.value = false
  }
}

// ==================== AI 生成 ====================
const handleAIGenerate = async () => {
  if (!aiForm.project_id) {
    ElMessage.warning('请选择所属项目')
    return
  }
  if (!aiForm.model_config_id) {
    ElMessage.warning('请选择AI模型')
    return
  }
  if (!aiForm.requirement.trim()) {
    ElMessage.warning('请输入需求描述')
    return
  }

  aiGenerating.value = true
  try {
    const res = await aiGenerateTestCases({ ...aiForm })
    ElMessage.success(res.message || `AI成功生成 ${res.generated} 条用例`)
    showAIDialog.value = false
    fetchData()
  } catch (e) {
    ElMessage.error(e.response?.data?.message || 'AI生成失败')
  } finally {
    aiGenerating.value = false
  }
}

// ==================== 评审 ====================
const handleSubmitReview = async (row) => {
  try {
    await submitReview(row.id)
    ElMessage.success('已提交评审')
    fetchData()
  } catch (e) {
    ElMessage.error(e.response?.data?.message || '提交评审失败')
  }
}

const openReviewDialog = (row) => {
  reviewTarget.value = row
  reviewForm.action = 'approve'
  reviewForm.comment = ''
  showReviewDialog.value = true
}

const handleReview = async () => {
  if (!reviewTarget.value) return
  reviewing.value = true
  try {
    await approveTestCase(reviewTarget.value.id, { ...reviewForm })
    const label = { approve: '评审通过', reject: '评审驳回', needs_revision: '已标记需修改' }
    ElMessage.success(label[reviewForm.action] || '操作完成')
    showReviewDialog.value = false
    fetchData()
  } catch (e) {
    ElMessage.error(e.response?.data?.message || '评审操作失败')
  } finally {
    reviewing.value = false
  }
}

// ==================== 批量操作 ====================
const handleSelectionChange = (rows) => {
  selectedIds.value = rows.map(r => r.id)
}

const batchSubmitReview = async () => {
  try {
    await ElMessageBox.confirm(`确认将选中的 ${selectedIds.value.length} 条用例提交评审？`)
    await batchUpdateStatus({ case_ids: selectedIds.value, status: 'pending_review' })
    ElMessage.success('批量提交评审成功')
    selectedIds.value = []
    fetchData()
  } catch (e) {
    if (e !== 'cancel') ElMessage.error('批量操作失败')
  }
}

const batchChangeStatus = async (newStatus) => {
  try {
    await batchUpdateStatus({ case_ids: selectedIds.value, status: newStatus })
    ElMessage.success('批量更新成功')
    selectedIds.value = []
    fetchData()
  } catch (e) {
    ElMessage.error('批量操作失败')
  }
}

const batchDelete = async () => {
  try {
    await ElMessageBox.confirm(
      `确认删除选中的 ${selectedIds.value.length} 条用例？删除后不可恢复。`,
      '批量删除',
      { type: 'warning', confirmButtonText: '确认删除', cancelButtonText: '取消' }
    )
    await batchDeleteTestCases({ case_ids: selectedIds.value })
    ElMessage.success('批量删除成功')
    selectedIds.value = []
    fetchData()
  } catch (e) {
    if (e !== 'cancel') ElMessage.error('批量删除失败')
  }
}

// ==================== 详情 ====================
const showDetail = async (row) => {
  try {
    // Fetch full detail
    const { getTestCase } = await import('@/api/testCases')
    const res = await getTestCase(row.id)
    detailCase.value = res.data || res
    showDetailDrawer.value = true
  } catch (e) {
    detailCase.value = row
    showDetailDrawer.value = true
  }
}

// ==================== 初始化 ====================
onMounted(() => {
  fetchProjects()
  fetchAIConfigs()
  fetchData()
})
</script>

<style lang="scss" scoped>
.test-case-page {
  .toolbar {
    display: flex;
    justify-content: space-between;
    align-items: center;
    margin-bottom: 16px;
    flex-wrap: wrap;
    gap: 12px;

    .toolbar-left {
      display: flex;
      gap: 10px;
      flex-wrap: wrap;
      flex: 1;
    }

    .toolbar-right {
      display: flex;
      gap: 8px;
    }
  }

  .batch-bar {
    display: flex;
    align-items: center;
    gap: 12px;
    padding: 10px 16px;
    background: #ecf5ff;
    border: 1px solid #d9ecff;
    border-radius: 4px;
    margin-bottom: 12px;
    font-size: 14px;
    color: #409eff;
  }

  .pagination-wrapper {
    display: flex;
    justify-content: flex-end;
    margin-top: 16px;
  }
}

// 详情抽屉样式
.detail-content {
  .detail-header {
    margin-bottom: 16px;
    h3 {
      margin: 0 0 8px 0;
      font-size: 18px;
    }
    .detail-tags {
      display: flex;
      gap: 6px;
      flex-wrap: wrap;
    }
  }

  .detail-section {
    margin-top: 20px;
    h4 {
      margin: 0 0 8px 0;
      font-size: 14px;
      color: #606266;
      border-left: 3px solid #409eff;
      padding-left: 8px;
    }
    p {
      margin: 0;
      line-height: 1.6;
      color: #303133;
    }
    .steps-text {
      margin: 0;
      white-space: pre-wrap;
      line-height: 1.8;
      background: #f5f7fa;
      padding: 12px;
      border-radius: 4px;
      font-family: inherit;
      font-size: 14px;
    }
  }

  .review-item {
    padding: 10px 0;
    border-bottom: 1px solid #f0f0f0;
    &:last-child { border-bottom: none; }

    .review-header {
      display: flex;
      align-items: center;
      gap: 8px;
      margin-bottom: 4px;
    }
    .review-reviewer {
      font-weight: 500;
      font-size: 13px;
    }
    .review-time {
      font-size: 12px;
      color: #909399;
      margin-left: auto;
    }
    .review-comment {
      margin: 4px 0 0 0;
      font-size: 13px;
      color: #606266;
      padding-left: 4px;
    }
  }
}
</style>
