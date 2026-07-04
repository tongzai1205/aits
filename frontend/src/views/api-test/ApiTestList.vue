<template>
  <div class="api-test-page">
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
          <el-link type="primary" @click="showDetail(row)">{{ row.name }}</el-link>
        </template>
      </el-table-column>
      <el-table-column prop="base_url" label="基础URL" min-width="200" show-overflow-tooltip />
      <el-table-column prop="doc_format" label="文档格式" width="140">
        <template #default="{ row }">
          <el-tag size="small" :type="formatTagColor(row.doc_format)">
            {{ formatLabel(row.doc_format) }}
          </el-tag>
        </template>
      </el-table-column>
      <el-table-column prop="code_language" label="代码语言" width="160">
        <template #default="{ row }">
          <span>{{ codeLangLabel(row.code_language) }}</span>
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
      <el-form :model="form" :rules="formRules" ref="formRef" label-width="100px">
        <el-form-item label="所属项目" prop="project">
          <el-select v-model="form.project" placeholder="请选择项目" style="width: 100%">
            <el-option v-for="p in projects" :key="p.id" :label="p.name" :value="p.id" />
          </el-select>
        </el-form-item>

        <el-form-item label="套件名称" prop="name">
          <el-input v-model="form.name" placeholder="如：用户模块 API 测试" />
        </el-form-item>

        <el-form-item label="基础URL" prop="base_url">
          <el-input v-model="form.base_url" placeholder="如：https://api.example.com" />
        </el-form-item>

        <el-form-item label="文档格式">
          <el-radio-group v-model="form.doc_format">
            <el-radio value="openapi">OpenAPI (JSON)</el-radio>
            <el-radio value="openapi_yaml">OpenAPI (YAML)</el-radio>
            <el-radio value="postman">Postman</el-radio>
            <el-radio value="manual">手动输入</el-radio>
          </el-radio-group>
        </el-form-item>

        <!-- 上传模式 -->
        <el-form-item v-if="form.doc_format !== 'manual'" label="API文档">
          <el-upload
            :auto-upload="false"
            :on-change="handleFileChange"
            :on-remove="handleFileRemove"
            :limit="1"
            accept=".json,.yaml,.yml"
            drag
          >
            <el-icon class="el-icon--upload"><Upload /></el-icon>
            <div class="el-upload__text">
              拖拽文件到此处，或<em>点击上传</em>
            </div>
            <template #tip>
              <div class="el-upload__tip">支持 OpenAPI/Swagger JSON/YAML 或 Postman Collection 文件</div>
            </template>
          </el-upload>
          <div v-if="parsedPreview" class="parsed-preview">
            <el-alert
              :title="`已解析 ${parsedPreview.endpoints?.length || 0} 个 API 端点`"
              type="success"
              :closable="false"
              show-icon
            />
            <div class="endpoint-list">
              <div v-for="(ep, idx) in (parsedPreview.endpoints || []).slice(0, 10)" :key="idx" class="endpoint-item">
                <el-tag size="small" :type="methodTagColor(ep.method)">{{ ep.method }}</el-tag>
                <span class="endpoint-path">{{ ep.path }}</span>
                <span v-if="ep.summary" class="endpoint-summary">{{ ep.summary }}</span>
              </div>
              <div v-if="(parsedPreview.endpoints || []).length > 10" class="more-endpoints">
                ...还有 {{ parsedPreview.endpoints.length - 10 }} 个端点
              </div>
            </div>
          </div>
        </el-form-item>

        <!-- 手动输入模式 -->
        <el-form-item v-if="form.doc_format === 'manual'" label="API描述">
          <el-input
            v-model="form.api_doc"
            type="textarea"
            :rows="6"
            placeholder="请描述 API 接口信息，包括：&#10;1. 各接口的 URL 路径和请求方法&#10;2. 请求参数和请求体格式&#10;3. 响应格式和状态码&#10;4. 鉴权方式（如 Bearer Token）"
          />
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
      title="AI 生成 API 测试代码"
      width="650px"
      :close-on-click-modal="false"
      class="ai-generate-dialog"
    >
      <el-form :model="genForm" label-width="100px">
        <el-form-item label="测试套件">
          <el-input :value="genSuiteName" disabled />
        </el-form-item>

        <el-form-item label="AI模型" prop="model_config_id">
          <el-select v-model="genForm.model_config_id" placeholder="请选择AI模型" style="width: 100%" :teleported="false">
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
            <el-checkbox value="performance" label="性能测试" />
          </el-checkbox-group>
        </el-form-item>

        <el-form-item label="代码语言">
          <el-select v-model="genForm.code_language" style="width: 100%" :teleported="false">
            <el-option label="Python (pytest + requests)" value="python_pytest" />
            <el-option label="Python (unittest)" value="python_unittest" />
            <el-option label="JavaScript (Jest)" value="javascript_jest" />
            <el-option label="JavaScript (Supertest)" value="javascript_supertest" />
            <el-option label="cURL" value="curl" />
          </el-select>
        </el-form-item>

        <el-form-item label="补充要求">
          <el-input
            v-model="genForm.custom_prompt"
            type="textarea"
            :rows="3"
            placeholder="可选，如：重点关注鉴权相关的测试、需要包含 Mock 数据等"
          />
        </el-form-item>
      </el-form>

      <template #footer>
        <el-button @click="showGenerateDialog = false">取消</el-button>
        <el-button type="success" @click="handleGenerate" :loading="generating">
          <el-icon><MagicStick /></el-icon> 开始生成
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
            <el-tag>{{ formatLabel(detailSuite.doc_format) }}</el-tag>
            <el-tag type="info">{{ codeLangLabel(detailSuite.code_language) }}</el-tag>
            <el-tag v-if="detailSuite.base_url" type="success">URL: {{ detailSuite.base_url }}</el-tag>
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

        <!-- 生成的代码 -->
        <div v-if="detailSuite.generated_code" class="code-section">
          <div class="code-header">
            <h4>生成的测试代码</h4>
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
import { Search, Plus, Upload, MagicStick, DocumentCopy, Download } from '@element-plus/icons-vue'
import {
  getAPITestSuites, createAPITestSuite, updateAPITestSuite, deleteAPITestSuite,
  parseAPIDoc, aiGenerateAPITest, downloadAPITestCode,
} from '@/api/apiTests'
import { getProjects } from '@/api/projects'
import { getModelConfigs } from '@/api/ai'
import dayjs from 'dayjs'

// ==================== 数据 ====================
const loading = ref(false)
const saving = ref(false)
const generating = ref(false)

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
  base_url: '',
  api_doc: '',
  doc_format: 'manual',
})

const formRules = {
  project: [{ required: true, message: '请选择项目', trigger: 'change' }],
  name: [{ required: true, message: '请输入套件名称', trigger: 'blur' }],
  base_url: [{ required: true, message: '请输入基础URL', trigger: 'blur' }],
}

// ==================== 文件解析预览 ====================
const parsedPreview = ref(null)
const uploadedFileContent = ref('')

// ==================== AI 生成 ====================
const showGenerateDialog = ref(false)
const genSuiteId = ref(null)
const genSuiteName = ref('')
const genForm = reactive({
  model_config_id: null,
  test_scenarios: ['normal', 'exception'],
  code_language: 'python_pytest',
  custom_prompt: '',
})

// ==================== 详情 ====================
const showDetailDrawer = ref(false)
const detailSuite = ref(null)

// ==================== 工具函数 ====================
const formatTime = (t) => t ? dayjs(t).format('YYYY-MM-DD HH:mm') : '-'

const formatLabel = (fmt) => {
  const map = { openapi: 'OpenAPI (JSON)', openapi_yaml: 'OpenAPI (YAML)', postman: 'Postman', manual: '手动输入' }
  return map[fmt] || fmt
}

const formatTagColor = (fmt) => {
  const map = { openapi: '', openapi_yaml: 'warning', postman: 'success', manual: 'info' }
  return map[fmt] || ''
}

const codeLangLabel = (lang) => {
  const map = {
    python_pytest: 'Python (pytest)',
    python_unittest: 'Python (unittest)',
    javascript_jest: 'JavaScript (Jest)',
    javascript_supertest: 'JavaScript (Supertest)',
    curl: 'cURL',
  }
  return map[lang] || lang
}

const methodTagColor = (method) => {
  const map = { GET: 'success', POST: 'primary', PUT: 'warning', DELETE: 'danger', PATCH: 'info' }
  return map[method] || ''
}

const scenarioLabel = (s) => {
  const map = { normal: '正常流程', exception: '异常处理', boundary: '边界条件', performance: '性能测试' }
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

    const res = await getAPITestSuites(params)
    // Handle both paginated and non-paginated responses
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

// ==================== 文件处理 ====================
const handleFileChange = async (file) => {
  const raw = file.raw
  if (!raw) return

  const ext = raw.name.split('.').pop().toLowerCase()
  if (!['json', 'yaml', 'yml'].includes(ext)) {
    ElMessage.error('仅支持 .json/.yaml/.yml 文件')
    return
  }

  try {
    const text = await raw.text()
    uploadedFileContent.value = text

    // 自动检测格式
    let docFormat = form.doc_format
    if (ext === 'json') {
      try {
        const parsed = JSON.parse(text)
        if (parsed.openapi || parsed.swagger) {
          docFormat = 'openapi'
        } else if (parsed.info && parsed.item) {
          docFormat = 'postman'
        }
      } catch {
        // not JSON
      }
    } else if (ext === 'yaml' || ext === 'yml') {
      docFormat = 'openapi_yaml'
    }

    // 调用后端解析
    const res = await parseAPIDoc({ doc_format: docFormat, content: text })
    parsedPreview.value = res.data

    // 自动填充 base_url
    if (res.data?.base_url && !form.base_url) {
      form.base_url = res.data.base_url
    }

    // 存储解析后的内容
    form.api_doc = text
    form.doc_format = docFormat

    ElMessage.success(res.message || '文档解析成功')
  } catch (e) {
    ElMessage.error(e.response?.data?.message || '文档解析失败')
  }
}

const handleFileRemove = () => {
  uploadedFileContent.value = ''
  parsedPreview.value = null
  form.api_doc = ''
}

// ==================== CRUD ====================
const openCreateDialog = () => {
  isEditing.value = false
  editingId.value = null
  Object.assign(form, {
    project: filters.project || null,
    name: '',
    description: '',
    base_url: '',
    api_doc: '',
    doc_format: 'manual',
  })
  parsedPreview.value = null
  uploadedFileContent.value = ''
  showFormDialog.value = true
}

const openEditDialog = (row) => {
  isEditing.value = true
  editingId.value = row.id
  Object.assign(form, {
    project: row.project,
    name: row.name,
    description: row.description || '',
    base_url: row.base_url || '',
    api_doc: '',
    doc_format: row.doc_format || 'manual',
  })
  parsedPreview.value = null
  uploadedFileContent.value = ''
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
      await updateAPITestSuite(editingId.value, data)
      ElMessage.success('更新成功')
    } else {
      await createAPITestSuite(data)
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
    await deleteAPITestSuite(row.id)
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
  genForm.model_config_id = null
  genForm.test_scenarios = ['normal', 'exception']
  genForm.code_language = 'python_pytest'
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
    const res = await aiGenerateAPITest({
      suite_id: genSuiteId.value,
      ...genForm,
    })
    ElMessage.success(res.message || 'AI生成成功')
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
    const { getAPITestSuite } = await import('@/api/apiTests')
    const res = await getAPITestSuite(row.id)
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
    const res = await downloadAPITestCode(detailSuite.value.id)
    const blob = new Blob([res], { type: 'text/plain;charset=utf-8' })
    const url = URL.createObjectURL(blob)
    const a = document.createElement('a')
    a.href = url
    a.download = `${detailSuite.value.name}_api_test.txt`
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
.api-test-page {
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
}

// 解析预览
.parsed-preview {
  margin-top: 12px;
  width: 100%;

  .endpoint-list {
    margin-top: 8px;
    max-height: 200px;
    overflow-y: auto;
    border: 1px solid #ebeef5;
    border-radius: 4px;
    padding: 8px;

    .endpoint-item {
      display: flex;
      align-items: center;
      gap: 8px;
      padding: 4px 0;
      font-size: 13px;

      .endpoint-path {
        font-family: monospace;
        color: #303133;
      }

      .endpoint-summary {
        color: #909399;
        margin-left: auto;
        font-size: 12px;
      }
    }

    .more-endpoints {
      text-align: center;
      color: #909399;
      font-size: 12px;
      padding: 4px 0;
    }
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

  .code-section {
    .code-header {
      display: flex;
      justify-content: space-between;
      align-items: center;
      margin-bottom: 8px;

      h4 {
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
