<template>
  <div class="web-test-page">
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
          v-model="filters.name"
          placeholder="搜索套件名称..."
          clearable
          style="width: 220px"
          @clear="handleFilterChange"
          @keyup.enter="handleFilterChange"
        >
          <template #prefix>
            <el-icon><Search /></el-icon>
          </template>
        </el-input>
      </div>

      <div class="toolbar-right">
        <el-button type="primary" @click="openCreateDialog">
          <el-icon><Plus /></el-icon> 新建套件
        </el-button>
      </div>
    </div>

    <!-- 数据表格 -->
    <el-table
      :data="tableData"
      v-loading="loading"
      stripe
      style="width: 100%"
    >
      <el-table-column prop="name" label="套件名称" min-width="200" show-overflow-tooltip>
        <template #default="{ row }">
          <span class="suite-name" @click="showDetail(row)">{{ row.name }}</span>
        </template>
      </el-table-column>
      <el-table-column prop="page_url" label="页面URL" min-width="220" show-overflow-tooltip>
        <template #default="{ row }">
          <span v-if="row.page_url" class="page-url">{{ row.page_url }}</span>
          <span v-else class="text-muted">未设置</span>
        </template>
      </el-table-column>
      <el-table-column prop="code_language" label="代码框架" width="170">
        <template #default="{ row }">
          <el-tag size="small" :type="codeLangTagColor(row.code_language)">
            {{ codeLangLabel(row.code_language) }}
          </el-tag>
        </template>
      </el-table-column>
      <el-table-column prop="test_case_count" label="用例数" width="80" align="center" />
      <el-table-column prop="created_by_name" label="创建人" width="100" />
      <el-table-column prop="created_at" label="创建时间" width="170">
        <template #default="{ row }">
          {{ formatTime(row.created_at) }}
        </template>
      </el-table-column>
      <el-table-column label="操作" width="200" fixed="right">
        <template #default="{ row }">
          <el-button size="small" type="primary" link @click="openEditDialog(row)">编辑</el-button>
          <el-button size="small" type="success" link @click="openGenerateDialog(row)">AI生成</el-button>
          <el-button size="small" type="danger" link @click="handleDelete(row)">删除</el-button>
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
        @current-change="fetchData"
        @size-change="fetchData"
      />
    </div>

    <!-- ==================== 新建/编辑套件对话框 ==================== -->
    <el-dialog
      v-model="showFormDialog"
      :title="isEditing ? '编辑测试套件' : '新建测试套件'"
      width="700px"
      :close-on-click-modal="false"
    >
      <el-form :model="form" :rules="formRules" ref="formRef" label-width="110px">
        <el-form-item label="所属项目" prop="project">
          <el-select v-model="form.project" placeholder="请选择项目" style="width: 100%">
            <el-option v-for="p in projects" :key="p.id" :label="p.name" :value="p.id" />
          </el-select>
        </el-form-item>

        <el-form-item label="套件名称" prop="name">
          <el-input v-model="form.name" placeholder="如：用户注册页面 UI 测试" />
        </el-form-item>

        <el-form-item label="页面URL" prop="page_url">
          <el-input v-model="form.page_url" placeholder="如：https://example.com/register">
            <template #append>
              <el-button @click="analyzePage" :loading="analyzing" :disabled="!form.page_url">
                分析页面
              </el-button>
            </template>
          </el-input>
          <div class="form-tip">输入待测试页面的完整 URL，可选点击「分析页面」自动分析页面结构</div>
        </el-form-item>

        <el-form-item label="业务需求/测试场景" prop="page_description">
          <el-input
            v-model="form.page_description"
            type="textarea"
            :rows="4"
            placeholder="描述页面功能和需要测试的业务场景，例如：&#10;1. 测试用户注册完整流程&#10;2. 测试登录表单各种验证&#10;3. 测试搜索功能不同关键词组合"
          />
        </el-form-item>

        <el-form-item label="默认代码框架">
          <el-select v-model="form.code_language" style="width: 100%">
            <el-option label="Python (Playwright)" value="python_playwright" />
            <el-option label="Python (Selenium)" value="python_selenium" />
            <el-option label="JavaScript (Playwright)" value="javascript_playwright" />
            <el-option label="JavaScript (Cypress)" value="javascript_cypress" />
          </el-select>
        </el-form-item>

        <el-form-item label="描述">
          <el-input v-model="form.description" type="textarea" :rows="2" placeholder="可选" />
        </el-form-item>
      </el-form>

      <template #footer>
        <el-button @click="showFormDialog = false">取消</el-button>
        <el-button type="primary" @click="handleSave" :loading="saving">保存</el-button>
      </template>
    </el-dialog>

    <!-- ==================== AI 生成对话框 ==================== -->
    <el-dialog
      v-model="showGenerateDialog"
      title="AI 生成 UI 测试代码"
      width="650px"
      :close-on-click-modal="false"
      class="ai-generate-dialog"
    >
      <el-form :model="genForm" label-width="110px">
        <el-form-item label="测试套件">
          <el-input :value="genSuiteName" disabled />
        </el-form-item>

        <el-form-item v-if="genSuitePageUrl" label="页面URL">
          <el-input :value="genSuitePageUrl" disabled />
        </el-form-item>

        <el-form-item label="AI模型" prop="model_config_id">
          <el-select v-model="genForm.model_config_id" placeholder="请选择AI模型" style="width: 100%">
            <el-option
              v-for="c in aiConfigs"
              :key="c.id"
              :label="`${c.name} (${c.provider_display || c.provider})`"
              :value="c.id"
            />
          </el-select>
        </el-form-item>

        <el-form-item label="测试场景">
          <el-checkbox-group v-model="genForm.test_scenarios">
            <el-checkbox value="normal" label="正常流程" />
            <el-checkbox value="exception" label="异常处理" />
            <el-checkbox value="boundary" label="边界条件" />
          </el-checkbox-group>
          <div class="form-tip">正常流程：页面加载、元素可见、交互成功；异常处理：网络异常、验证失败；边界条件：空输入、超长文本</div>
        </el-form-item>

        <el-form-item label="代码框架">
          <el-select v-model="genForm.code_language" style="width: 100%">
            <el-option label="Python (Playwright)" value="python_playwright" />
            <el-option label="Python (Selenium)" value="python_selenium" />
            <el-option label="JavaScript (Playwright)" value="javascript_playwright" />
            <el-option label="JavaScript (Cypress)" value="javascript_cypress" />
          </el-select>
        </el-form-item>

        <el-form-item label="补充要求">
          <el-input
            v-model="genForm.custom_prompt"
            type="textarea"
            :rows="3"
            placeholder="可选，如：重点关注表单验证测试、需要包含截图功能、使用 Page Object 模式等"
          />
        </el-form-item>
      </el-form>

      <template #footer>
        <el-button @click="showGenerateDialog = false">取消</el-button>
        <el-button type="success" @click="handleGenerate" :loading="generating">
          <el-icon><MagicStick /></el-icon> 生成UI测试
        </el-button>
      </template>
    </el-dialog>

    <!-- ==================== 详情/代码查看抽屉 ==================== -->
    <el-drawer
      v-model="showDetailDrawer"
      title="测试套件详情"
      size="55%"
    >
      <div v-if="detailSuite" class="detail-content">
        <div class="detail-header">
          <h3>{{ detailSuite.name }}</h3>
          <div class="detail-tags">
            <el-tag :type="codeLangTagColor(detailSuite.code_language)">
              {{ codeLangLabel(detailSuite.code_language) }}
            </el-tag>
            <el-tag v-if="detailSuite.page_url" type="success">
              {{ detailSuite.page_url }}
            </el-tag>
          </div>
        </div>

        <el-descriptions :column="2" border class="detail-desc">
          <el-descriptions-item label="创建人">{{ detailSuite.created_by_name }}</el-descriptions-item>
          <el-descriptions-item label="创建时间">{{ formatTime(detailSuite.created_at) }}</el-descriptions-item>
          <el-descriptions-item label="更新时间">{{ formatTime(detailSuite.updated_at) }}</el-descriptions-item>
          <el-descriptions-item label="测试场景">
            {{ (detailSuite.test_scenarios || []).map(s => scenarioLabel(s)).join('、') || '未设置' }}
          </el-descriptions-item>
        </el-descriptions>

        <!-- 页面描述 -->
        <div v-if="detailSuite.page_description" class="desc-section">
          <h4 class="section-title">业务需求 / 测试场景</h4>
          <div class="desc-content">{{ detailSuite.page_description }}</div>
        </div>

        <!-- 生成的代码 -->
        <div v-if="detailSuite.generated_code" class="code-section">
          <div class="code-header">
            <h4 class="section-title">生成的 UI 测试代码</h4>
            <div class="code-actions">
              <el-button size="small" @click="copyCode">
                <el-icon><DocumentCopy /></el-icon> 复制
              </el-button>
              <el-button size="small" type="primary" @click="downloadCode">
                <el-icon><Download /></el-icon> 下载
              </el-button>
            </div>
          </div>
          <pre class="code-block"><code>{{ detailSuite.generated_code }}</code></pre>
        </div>

        <div v-else class="no-code">
          <el-empty description="暂无生成的测试代码，请点击「AI生成」按钮生成" />
        </div>
      </div>
    </el-drawer>
  </div>
</template>

<script setup>
import { ref, reactive, onMounted } from 'vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import { Search, Plus, MagicStick, DocumentCopy, Download } from '@element-plus/icons-vue'
import {
  getWebTestSuites, createWebTestSuite, updateWebTestSuite, deleteWebTestSuite,
  aiGenerateWebTest, downloadWebTestCode,
} from '@/api/webTests'
import { getProjects } from '@/api/projects'
import { getModelConfigs } from '@/api/ai'
import dayjs from 'dayjs'

// ==================== 数据 ====================
const loading = ref(false)
const saving = ref(false)
const generating = ref(false)
const analyzing = ref(false)

const tableData = ref([])
const projects = ref([])
const aiConfigs = ref([])

const pagination = reactive({ page: 1, pageSize: 20, total: 0 })

const filters = reactive({
  project: null,
  name: '',
})

// ==================== 表单 ====================
const showFormDialog = ref(false)
const isEditing = ref(false)
const editingId = ref(null)
const formRef = ref(null)
const form = reactive({
  project: null,
  name: '',
  description: '',
  page_url: '',
  page_description: '',
  code_language: 'python_playwright',
})

const formRules = {
  project: [{ required: true, message: '请选择项目', trigger: 'change' }],
  name: [{ required: true, message: '请输入套件名称', trigger: 'blur' }],
}

// ==================== AI 生成 ====================
const showGenerateDialog = ref(false)
const genSuiteId = ref(null)
const genSuiteName = ref('')
const genSuitePageUrl = ref('')
const genForm = reactive({
  model_config_id: null,
  test_scenarios: ['normal', 'exception'],
  code_language: 'python_playwright',
  custom_prompt: '',
})

// ==================== 详情 ====================
const showDetailDrawer = ref(false)
const detailSuite = ref(null)

// ==================== 工具函数 ====================
const formatTime = (t) => t ? dayjs(t).format('YYYY-MM-DD HH:mm') : '-'

const codeLangLabel = (lang) => {
  const map = {
    python_playwright: 'Python (Playwright)',
    python_selenium: 'Python (Selenium)',
    javascript_playwright: 'JS (Playwright)',
    javascript_cypress: 'JS (Cypress)',
  }
  return map[lang] || lang
}

const codeLangTagColor = (lang) => {
  const map = {
    python_playwright: '',
    python_selenium: 'success',
    javascript_playwright: 'warning',
    javascript_cypress: 'danger',
  }
  return map[lang] || 'info'
}

const scenarioLabel = (s) => {
  const map = { normal: '正常流程', exception: '异常处理', boundary: '边界条件' }
  return map[s] || s
}

// ==================== 数据获取 ====================
const fetchData = async () => {
  loading.value = true
  try {
    const params = {
      page: pagination.page,
      page_size: pagination.pageSize,
    }
    if (filters.project) params.project = filters.project
    if (filters.name) params.name = filters.name

    const res = await getWebTestSuites(params)
    if (res.results) {
      tableData.value = res.results
      pagination.total = res.count
    } else if (Array.isArray(res.data)) {
      tableData.value = res.data
      pagination.total = res.data.length
    } else {
      tableData.value = []
      pagination.total = 0
    }
  } catch (e) {
    ElMessage.error(e.response?.data?.message || '获取数据失败')
  } finally {
    loading.value = false
  }
}

const fetchProjects = async () => {
  try {
    const res = await getProjects()
    projects.value = res.results || res.data || []
  } catch (e) {
    console.error('获取项目列表失败', e)
  }
}

const fetchAIConfigs = async () => {
  try {
    const res = await getModelConfigs()
    aiConfigs.value = (res.results || res.data || []).filter(c => c.is_active)
  } catch (e) {
    console.error('获取AI配置失败', e)
  }
}

const handleFilterChange = () => {
  pagination.page = 1
  fetchData()
}

// ==================== 分析页面（占位） ====================
const analyzePage = async () => {
  if (!form.page_url) {
    ElMessage.warning('请先输入页面URL')
    return
  }
  analyzing.value = true
  try {
    // TODO: 调用后端分析页面接口
    await new Promise(resolve => setTimeout(resolve, 1500))
    ElMessage.info('页面分析功能开发中，敬请期待')
  } finally {
    analyzing.value = false
  }
}

// ==================== CRUD ====================
const openCreateDialog = () => {
  isEditing.value = false
  editingId.value = null
  Object.assign(form, {
    project: filters.project || null,
    name: '',
    description: '',
    page_url: '',
    page_description: '',
    code_language: 'python_playwright',
  })
  showFormDialog.value = true
}

const openEditDialog = (row) => {
  isEditing.value = true
  editingId.value = row.id
  Object.assign(form, {
    project: row.project,
    name: row.name,
    description: row.description || '',
    page_url: row.page_url || '',
    page_description: row.page_description || '',
    code_language: row.code_language || 'python_playwright',
  })
  showFormDialog.value = true
}

const handleSave = async () => {
  if (!formRef.value) return
  try {
    await formRef.value.validate()
  } catch {
    return
  }

  saving.value = true
  try {
    const data = { ...form }
    if (isEditing.value) {
      await updateWebTestSuite(editingId.value, data)
      ElMessage.success('更新成功')
    } else {
      await createWebTestSuite(data)
      ElMessage.success('创建成功')
    }
    showFormDialog.value = false
    fetchData()
  } catch (e) {
    ElMessage.error(e.response?.data?.message || '保存失败')
  } finally {
    saving.value = false
  }
}

const handleDelete = async (row) => {
  try {
    await ElMessageBox.confirm(`确认删除套件「${row.name}」？`, '删除确认', { type: 'warning' })
    await deleteWebTestSuite(row.id)
    ElMessage.success('删除成功')
    fetchData()
  } catch (e) {
    if (e !== 'cancel') ElMessage.error('删除失败')
  }
}

// ==================== AI 生成 ====================
const openGenerateDialog = (row) => {
  genSuiteId.value = row.id
  genSuiteName.value = row.name
  genSuitePageUrl.value = row.page_url || ''
  genForm.model_config_id = null
  genForm.test_scenarios = row.test_scenarios?.length ? [...row.test_scenarios] : ['normal', 'exception']
  genForm.code_language = row.code_language || 'python_playwright'
  genForm.custom_prompt = ''
  showGenerateDialog.value = true
}

const handleGenerate = async () => {
  if (!genForm.model_config_id) {
    ElMessage.warning('请选择AI模型')
    return
  }
  if (genForm.test_scenarios.length === 0) {
    ElMessage.warning('请至少选择一个测试场景')
    return
  }

  generating.value = true
  try {
    const res = await aiGenerateWebTest({
      suite_id: genSuiteId.value,
      ...genForm,
    })
    ElMessage.success(res.message || 'AI 成功生成 UI 测试代码')
    showGenerateDialog.value = false
    fetchData()
  } catch (e) {
    ElMessage.error(e.response?.data?.message || 'AI生成失败')
  } finally {
    generating.value = false
  }
}

// ==================== 详情 ====================
const showDetail = async (row) => {
  try {
    const { getWebTestSuite } = await import('@/api/webTests')
    const res = await getWebTestSuite(row.id)
    detailSuite.value = res.data || res
    showDetailDrawer.value = true
  } catch (e) {
    detailSuite.value = row
    showDetailDrawer.value = true
  }
}

const copyCode = async () => {
  if (!detailSuite.value?.generated_code) return
  try {
    await navigator.clipboard.writeText(detailSuite.value.generated_code)
    ElMessage.success('代码已复制到剪贴板')
  } catch {
    ElMessage.error('复制失败，请手动选择复制')
  }
}

const downloadCode = async () => {
  if (!detailSuite.value?.id) return
  try {
    const res = await downloadWebTestCode(detailSuite.value.id)
    const blob = new Blob([res], { type: 'text/plain;charset=utf-8' })
    const url = URL.createObjectURL(blob)
    const a = document.createElement('a')
    a.href = url
    const ext = { python_playwright: '.py', python_selenium: '.py', javascript_playwright: '.spec.js', javascript_cypress: '.cy.js' }
    a.download = `${detailSuite.value.name}_web_test${ext[detailSuite.value.code_language] || '.txt'}`
    a.click()
    URL.revokeObjectURL(url)
    ElMessage.success('下载成功')
  } catch (e) {
    ElMessage.error('下载失败')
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
.web-test-page {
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

  .pagination-wrapper {
    display: flex;
    justify-content: flex-end;
    margin-top: 16px;
  }

  .suite-name {
    color: var(--el-color-primary);
    cursor: pointer;
    font-weight: 500;

    &:hover {
      text-decoration: underline;
    }
  }

  .page-url {
    font-family: 'Consolas', 'Monaco', monospace;
    font-size: 13px;
    color: #606266;
  }

  .text-muted {
    color: #c0c4cc;
    font-size: 13px;
  }

  .form-tip {
    font-size: 12px;
    color: #909399;
    margin-top: 4px;
    line-height: 1.5;
  }
}

// 详情抽屉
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

  .detail-desc {
    margin-bottom: 20px;
  }

  .desc-section {
    margin-bottom: 20px;

    .section-title {
      margin: 0 0 8px 0;
      font-size: 14px;
      color: #606266;
      border-left: 3px solid #67c23a;
      padding-left: 8px;
    }

    .desc-content {
      background: #f5f7fa;
      padding: 12px;
      border-radius: 4px;
      font-size: 13px;
      line-height: 1.6;
      color: #303133;
      white-space: pre-wrap;
    }
  }

  .code-section {
    .code-header {
      display: flex;
      justify-content: space-between;
      align-items: center;
      margin-bottom: 8px;

      .section-title {
        margin: 0;
        font-size: 14px;
        color: #606266;
        border-left: 3px solid #409eff;
        padding-left: 8px;
      }

      .code-actions {
        display: flex;
        gap: 8px;
      }
    }

    .code-block {
      background: #1e1e1e;
      color: #d4d4d4;
      padding: 16px;
      border-radius: 4px;
      overflow-x: auto;
      font-size: 13px;
      line-height: 1.6;
      font-family: 'Consolas', 'Monaco', 'Courier New', monospace;
      white-space: pre-wrap;
      word-break: break-all;
      max-height: 500px;
      overflow-y: auto;
    }
  }

  .no-code {
    padding: 40px 0;
  }
}
</style>

