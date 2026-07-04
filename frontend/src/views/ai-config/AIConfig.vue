<template>
  <div class="page-container ai-config-page">
    <!-- Page Header -->
    <div class="page-header">
      <h2 class="page-title">AI 模型配置</h2>
      <div class="page-actions">
        <el-button type="primary" @click="openCreateDialog">
          <el-icon><Plus /></el-icon>
          新建配置
        </el-button>
      </div>
    </div>

    <!-- Supported Providers Overview -->
    <el-card class="aits-card mb-24">
      <template #header>
        <div class="card-header">
          <span>支持的 AI 供应商</span>
          <el-tag type="info" effect="plain" size="small">{{ providers.length }} 个供应商</el-tag>
        </div>
      </template>
      <div class="provider-grid">
        <div
          v-for="p in providers"
          :key="p.id"
          class="provider-chip"
          :class="{ active: p.id === selectedProviderFilter }"
          @click="filterByProvider(p.id)"
        >
          <span class="provider-name">{{ p.name }}</span>
          <el-tag size="small" type="info" effect="plain" round>{{ p.model_count }}</el-tag>
        </div>
      </div>
    </el-card>

    <!-- Model Config Table -->
    <el-card class="aits-card mb-24">
      <template #header>
        <div class="card-header">
          <span>已保存的模型配置</span>
          <el-button text type="primary" @click="fetchConfigs">
            <el-icon><Refresh /></el-icon>
            刷新
          </el-button>
        </div>
      </template>

      <el-table
        :data="modelConfigs"
        v-loading="configLoading"
        stripe
        border
        style="width: 100%"
      >
        <el-table-column prop="name" label="配置名称" min-width="140" />
        <el-table-column prop="provider_display" label="供应商" width="150">
          <template #default="{ row }">
            <el-tag size="small" effect="plain">
              {{ row.provider_display || getProviderLabel(row.provider) }}
            </el-tag>
          </template>
        </el-table-column>
        <el-table-column prop="model_name" label="模型名称" min-width="160" show-overflow-tooltip />
        <el-table-column prop="api_base_url" label="API地址" min-width="200" show-overflow-tooltip>
          <template #default="{ row }">
            <span class="text-secondary">{{ row.api_base_url || '(默认)' }}</span>
          </template>
        </el-table-column>
        <el-table-column prop="temperature" label="Temp" width="80" align="center" />
        <el-table-column prop="max_tokens" label="Max Tokens" width="110" align="center" />
        <el-table-column prop="is_active" label="状态" width="80" align="center">
          <template #default="{ row }">
            <el-tag
              :type="row.is_active !== false ? 'success' : 'info'"
              size="small"
              effect="light"
            >
              {{ row.is_active !== false ? '启用' : '禁用' }}
            </el-tag>
          </template>
        </el-table-column>
        <el-table-column label="操作" width="220" fixed="right">
          <template #default="{ row }">
            <el-button type="success" link size="small" @click="handleTestConnection(row)">
              测试
            </el-button>
            <el-button type="primary" link size="small" @click="openEditDialog(row)">
              编辑
            </el-button>
            <el-button type="danger" link size="small" @click="handleDelete(row)">
              删除
            </el-button>
          </template>
        </el-table-column>
        <template #empty>
          <el-empty description="暂无模型配置，点击上方按钮添加">
            <el-button type="primary" size="small" @click="openCreateDialog">添加配置</el-button>
          </el-empty>
        </template>
      </el-table>
    </el-card>

    <!-- Task Logs Section -->
    <el-card class="aits-card">
      <template #header>
        <div class="card-header">
          <span>AI 任务日志</span>
          <el-button text type="primary" @click="fetchLogs">
            <el-icon><Refresh /></el-icon>
            刷新
          </el-button>
        </div>
      </template>

      <el-table :data="taskLogs" v-loading="logsLoading" stripe border style="width: 100%">
        <el-table-column prop="id" label="ID" width="70" />
        <el-table-column prop="task_type" label="任务类型" width="120">
          <template #default="{ row }">
            <el-tag size="small" effect="plain">{{ getTaskTypeLabel(row.task_type) }}</el-tag>
          </template>
        </el-table-column>
        <el-table-column prop="status" label="状态" width="100">
          <template #default="{ row }">
            <el-tag :type="getLogStatusType(row.status)" size="small" effect="light">
              {{ getLogStatusLabel(row.status) }}
            </el-tag>
          </template>
        </el-table-column>
        <el-table-column prop="input_text" label="输入内容" min-width="240" show-overflow-tooltip />
        <el-table-column prop="duration" label="耗时" width="100" align="center">
          <template #default="{ row }">
            {{ row.duration ? `${Number(row.duration).toFixed(1)}s` : '-' }}
          </template>
        </el-table-column>
        <el-table-column prop="created_at" label="执行时间" width="170">
          <template #default="{ row }">{{ formatDate(row.created_at) }}</template>
        </el-table-column>
        <el-table-column prop="error_message" label="错误信息" min-width="180" show-overflow-tooltip>
          <template #default="{ row }">
            <span v-if="row.error_message" class="error-text">{{ row.error_message }}</span>
            <span v-else class="text-secondary">-</span>
          </template>
        </el-table-column>
        <template #empty>
          <el-empty description="暂无任务日志" :image-size="60" />
        </template>
      </el-table>

      <div class="pagination-wrapper" v-if="logTotal > logPageSize">
        <el-pagination
          v-model:current-page="logPage"
          :page-size="logPageSize"
          :total="logTotal"
          layout="total, prev, pager, next"
          @current-change="handleLogPageChange"
        />
      </div>
    </el-card>

    <!-- Create/Edit Config Dialog -->
    <el-dialog
      v-model="configDialogVisible"
      :title="isEditingConfig ? '编辑模型配置' : '新建模型配置'"
      width="680px"
      class="aits-dialog"
      :close-on-click-modal="false"
      @closed="resetConfigForm"
    >
      <el-form
        ref="configFormRef"
        :model="configForm"
        :rules="configRules"
        label-width="110px"
      >
        <!-- Step 1: Provider Selection -->
        <el-divider content-position="left">1. 选择供应商</el-divider>

        <el-form-item label="AI供应商" prop="provider">
          <el-select
            v-model="configForm.provider"
            placeholder="请选择AI供应商"
            style="width: 100%"
            filterable
            @change="handleProviderChange"
          >
            <el-option-group label="国际厂商">
              <el-option
                v-for="p in internationalProviders"
                :key="p.id"
                :label="p.name"
                :value="p.id"
              >
                <div class="provider-option">
                  <span>{{ p.name }}</span>
                  <span class="provider-meta">{{ p.model_count }} 个推荐模型</span>
                </div>
              </el-option>
            </el-option-group>
            <el-option-group label="国内厂商">
              <el-option
                v-for="p in domesticProviders"
                :key="p.id"
                :label="p.name"
                :value="p.id"
              >
                <div class="provider-option">
                  <span>{{ p.name }}</span>
                  <span class="provider-meta">{{ p.model_count }} 个推荐模型</span>
                </div>
              </el-option>
            </el-option-group>
            <el-option-group label="本地/自部署">
              <el-option
                v-for="p in localProviders"
                :key="p.id"
                :label="p.name"
                :value="p.id"
              >
                <div class="provider-option">
                  <span>{{ p.name }}</span>
                  <span class="provider-meta">{{ p.model_count ? p.model_count + ' 个推荐模型' : '自定义模型' }}</span>
                </div>
              </el-option>
            </el-option-group>
          </el-select>
          <div class="form-tip" v-if="currentProviderInfo">
            <span>适配器类型: {{ currentProviderInfo.adapter_type }}</span>
            <a
              v-if="currentProviderInfo.docs_url"
              :href="currentProviderInfo.docs_url"
              target="_blank"
              rel="noopener"
              class="docs-link"
            >
              查看官方文档
            </a>
          </div>
        </el-form-item>

        <!-- Step 2: Model Selection -->
        <el-divider content-position="left">2. 选择模型</el-divider>

        <el-form-item label="模型名称" prop="model_name">
          <el-select
            v-if="recommendedModels.length > 0"
            v-model="configForm.model_name"
            placeholder="选择或输入模型名称"
            style="width: 100%"
            filterable
            allow-create
          >
            <el-option
              v-for="m in recommendedModels"
              :key="m.id"
              :label="m.name"
              :value="m.id"
            >
              <div class="model-option">
                <div class="model-name">{{ m.name }}</div>
                <div class="model-desc">{{ m.description }}</div>
              </div>
            </el-option>
          </el-select>
          <el-input
            v-else
            v-model="configForm.model_name"
            placeholder="请输入模型名称（如 longcat-large, llama3 等）"
          />
          <div class="form-tip" v-if="recommendedModels.length > 0">
            可从推荐列表选择，也可直接输入自定义模型名称
          </div>
        </el-form-item>

        <!-- Step 3: Credentials -->
        <el-divider content-position="left">3. 认证配置</el-divider>

        <el-form-item label="API Key" prop="api_key">
          <el-input
            v-model="configForm.api_key"
            type="password"
            :placeholder="isEditingConfig ? '留空则保留原 API Key，填写则覆盖' : '请输入API密钥'"
            show-password
          />
          <div class="form-tip" v-if="isEditingConfig">
            当前已配置 API Key，留空即可保留，填写新值将覆盖原配置
          </div>
        </el-form-item>

        <el-form-item label="API Base URL" prop="api_base_url">
          <el-input
            v-model="configForm.api_base_url"
            :placeholder="defaultBaseUrl || 'API基础地址（选填）'"
          />
          <div class="form-tip">
            <span v-if="defaultBaseUrl">默认: {{ defaultBaseUrl }}，留空即使用默认地址</span>
            <span v-else>请填写完整的API地址，如 http://your-server:8000/v1</span>
          </div>
        </el-form-item>

        <!-- Step 4: Parameters -->
        <el-divider content-position="left">4. 模型参数</el-divider>

        <el-form-item label="配置名称" prop="name">
          <el-input v-model="configForm.name" placeholder="为这个配置起一个名称，如：生产环境GPT-4o" />
        </el-form-item>

        <el-form-item label="Temperature" prop="temperature">
          <el-slider
            v-model="configForm.temperature"
            :min="0"
            :max="2"
            :step="0.1"
            show-input
            :show-input-controls="false"
          />
          <div class="form-tip">
            值越低输出越精确稳定（推荐代码/测试: 0.1-0.3），值越高越有创造性（推荐文案/创意: 0.7-1.0）
          </div>
        </el-form-item>

        <el-form-item label="Top P" prop="top_p">
          <el-slider
            v-model="configForm.top_p"
            :min="0"
            :max="1"
            :step="0.05"
            show-input
            :show-input-controls="false"
          />
          <div class="form-tip">
            核采样参数。通常保持1.0，如需更精确输出可降到0.8-0.9
          </div>
        </el-form-item>

        <el-form-item label="Max Tokens" prop="max_tokens">
          <el-input-number
            v-model="configForm.max_tokens"
            :min="100"
            :max="200000"
            :step="100"
            controls-position="right"
            style="width: 100%"
          />
        </el-form-item>

        <el-form-item label="备注">
          <el-input
            v-model="configForm.description"
            type="textarea"
            :rows="2"
            placeholder="可选，记录这个配置的用途说明"
          />
        </el-form-item>
      </el-form>

      <template #footer>
        <el-button @click="configDialogVisible = false">取消</el-button>
        <el-button
          type="info"
          plain
          :loading="testConnectionLoading"
          @click="handleTestConnectionInDialog"
        >
          测试连接
        </el-button>
        <el-button type="primary" :loading="configSubmitLoading" @click="handleConfigSubmit">
          {{ isEditingConfig ? '保存修改' : '创建配置' }}
        </el-button>
      </template>
    </el-dialog>
  </div>
</template>

<script setup>
import { ref, reactive, computed, onMounted } from 'vue'
import {
  getProviders,
  getProviderModels as fetchProviderModels,
  getModelConfigs,
  createModelConfig,
  updateModelConfig,
  deleteModelConfig,
  testModelConnection,
  getTaskLogs,
} from '@/api/ai'
import { ElMessage, ElMessageBox } from 'element-plus'
import dayjs from 'dayjs'
import { Plus, Refresh } from '@element-plus/icons-vue'

// ==================== Provider Registry ====================
const providers = ref([])
const currentProviderInfo = ref(null)
const recommendedModels = ref([])
const defaultBaseUrl = ref('')
const selectedProviderFilter = ref('')

// Provider categorization
const INTERNATIONAL_IDS = ['openai', 'anthropic', 'google']
const LOCAL_IDS = ['ollama', 'vllm', 'custom']

const internationalProviders = computed(() =>
  providers.value.filter((p) => INTERNATIONAL_IDS.includes(p.id))
)
const domesticProviders = computed(() =>
  providers.value.filter((p) => !INTERNATIONAL_IDS.includes(p.id) && !LOCAL_IDS.includes(p.id))
)
const localProviders = computed(() =>
  providers.value.filter((p) => LOCAL_IDS.includes(p.id))
)

const fetchProviders = async () => {
  try {
    const res = await getProviders()
    providers.value = res.data || res || []
  } catch {
    // Fallback: build from static list
    providers.value = [
      { id: 'openai', name: 'OpenAI', base_url: 'https://api.openai.com/v1', adapter_type: 'openai_compatible', model_count: 6, docs_url: 'https://platform.openai.com/docs/api-reference' },
      { id: 'anthropic', name: 'Anthropic (Claude)', base_url: 'https://api.anthropic.com', adapter_type: 'anthropic', model_count: 4, docs_url: 'https://docs.anthropic.com/en/api' },
      { id: 'google', name: 'Google (Gemini)', base_url: '', adapter_type: 'google', model_count: 3, docs_url: 'https://ai.google.dev/api' },
      { id: 'qwen', name: '通义千问 (阿里云)', base_url: 'https://dashscope.aliyuncs.com/compatible-mode/v1', adapter_type: 'openai_compatible', model_count: 7, docs_url: 'https://help.aliyun.com/zh/model-studio/developer-reference' },
      { id: 'deepseek', name: 'DeepSeek', base_url: 'https://api.deepseek.com', adapter_type: 'openai_compatible', model_count: 2, docs_url: 'https://platform.deepseek.com/api-docs' },
      { id: 'zhipu', name: '智谱AI (GLM)', base_url: 'https://open.bigmodel.cn/api/paas/v4', adapter_type: 'openai_compatible', model_count: 5, docs_url: 'https://open.bigmodel.cn/dev/api' },
      { id: 'moonshot', name: '月之暗面 (Kimi)', base_url: 'https://api.moonshot.cn/v1', adapter_type: 'openai_compatible', model_count: 3, docs_url: 'https://platform.moonshot.cn/docs' },
      { id: 'baichuan', name: '百川智能', base_url: 'https://api.baichuan-ai.com/v1', adapter_type: 'openai_compatible', model_count: 3, docs_url: 'https://platform.baichuan-ai.com/docs/api' },
      { id: 'yi', name: '零一万物 (Yi)', base_url: 'https://api.lingyiwanwu.com/v1', adapter_type: 'openai_compatible', model_count: 4, docs_url: 'https://platform.lingyiwanwu.com/docs' },
      { id: 'doubao', name: '字节豆包 (火山引擎)', base_url: 'https://ark.cn-beijing.volces.com/api/v3', adapter_type: 'openai_compatible', model_count: 3, docs_url: 'https://www.volcengine.com/docs/82379' },
      { id: 'hunyuan', name: '腾讯混元', base_url: 'https://api.hunyuan.cloud.tencent.com/v1', adapter_type: 'openai_compatible', model_count: 3, docs_url: 'https://cloud.tencent.com/document/product/1729' },
      { id: 'minimax', name: 'MiniMax', base_url: 'https://api.minimax.chat/v1', adapter_type: 'openai_compatible', model_count: 3, docs_url: 'https://www.minimaxi.com/document/guides' },
      { id: 'spark', name: '讯飞星火', base_url: 'https://spark-api-open.xf-yun.com/v1', adapter_type: 'openai_compatible', model_count: 3, docs_url: 'https://www.xfyun.cn/doc/spark/Web.html' },
      { id: 'ollama', name: 'Ollama (本地部署)', base_url: 'http://localhost:11434/v1', adapter_type: 'openai_compatible', model_count: 5, docs_url: 'https://ollama.com/library' },
      { id: 'vllm', name: 'vLLM / 其他兼容', base_url: 'http://localhost:8000/v1', adapter_type: 'openai_compatible', model_count: 0, docs_url: 'https://docs.vllm.ai' },
      { id: 'custom', name: '自定义 (OpenAI 兼容)', base_url: '', adapter_type: 'openai_compatible', model_count: 0, docs_url: '' },
    ]
  }
}

const handleProviderChange = async (providerId) => {
  const provider = providers.value.find((p) => p.id === providerId)
  currentProviderInfo.value = provider || null
  defaultBaseUrl.value = provider?.base_url || ''

  // Auto-fill base URL for non-custom providers (if currently empty or was default)
  if (provider?.base_url && !isEditingConfig.value) {
    configForm.api_base_url = ''
  }

  // Fetch recommended models
  if (provider?.model_count > 0) {
    try {
      const res = await fetchProviderModels(providerId)
      recommendedModels.value = res.data?.models || []
    } catch {
      recommendedModels.value = []
    }
  } else {
    recommendedModels.value = []
  }
}

const filterByProvider = (providerId) => {
  selectedProviderFilter.value = selectedProviderFilter.value === providerId ? '' : providerId
  // Could filter config table here in future
}

// ==================== Model Configs ====================
const modelConfigs = ref([])
const configLoading = ref(false)

const fetchConfigs = async () => {
  configLoading.value = true
  try {
    const data = await getModelConfigs()
    modelConfigs.value = data.results || data.items || data || []
  } catch {
    modelConfigs.value = []
  } finally {
    configLoading.value = false
  }
}

// ==================== Task Logs ====================
const taskLogs = ref([])
const logsLoading = ref(false)
const logPage = ref(1)
const logPageSize = ref(10)
const logTotal = ref(0)

const fetchLogs = async () => {
  logsLoading.value = true
  try {
    const data = await getTaskLogs({ page: logPage.value, page_size: logPageSize.value })
    taskLogs.value = data.results || data.items || data || []
    logTotal.value = data.count || data.total || taskLogs.value.length
  } catch {
    taskLogs.value = []
  } finally {
    logsLoading.value = false
  }
}

const handleLogPageChange = (page) => {
  logPage.value = page
  fetchLogs()
}

// ==================== Config Dialog ====================
const configDialogVisible = ref(false)
const isEditingConfig = ref(false)
const editingConfigId = ref(null)
const configSubmitLoading = ref(false)
const testConnectionLoading = ref(false)
const configFormRef = ref(null)

const configForm = reactive({
  name: '',
  provider: '',
  model_name: '',
  api_key: '',
  api_base_url: '',
  temperature: 0.3,
  top_p: 1.0,
  max_tokens: 4096,
  description: '',
})

const configRules = computed(() => ({
  name: [
    { required: true, message: '请输入配置名称', trigger: 'blur' },
    { min: 2, max: 100, message: '配置名称长度为2-100个字符', trigger: 'blur' },
  ],
  provider: [{ required: true, message: '请选择AI供应商', trigger: 'change' }],
  model_name: [{ required: true, message: '请选择或输入模型名称', trigger: 'blur' }],
  api_key: isEditingConfig.value
    ? []  // Edit mode: api_key is optional (empty = keep existing)
    : [{ required: true, message: '请输入API密钥', trigger: 'blur' }],
}))

const openCreateDialog = () => {
  isEditingConfig.value = false
  editingConfigId.value = null
  configDialogVisible.value = true
}

const openEditDialog = async (config) => {
  isEditingConfig.value = true
  editingConfigId.value = config.id

  // Trigger provider change to load models
  await handleProviderChange(config.provider)

  Object.assign(configForm, {
    name: config.name,
    provider: config.provider,
    model_name: config.model_name,
    api_key: '',
    api_base_url: config.api_base_url || '',
    temperature: config.temperature ?? 0.3,
    top_p: config.top_p ?? 1.0,
    max_tokens: config.max_tokens ?? 4096,
    description: config.description || '',
  })
  configDialogVisible.value = true
}

const resetConfigForm = () => {
  Object.assign(configForm, {
    name: '',
    provider: '',
    model_name: '',
    api_key: '',
    api_base_url: '',
    temperature: 0.3,
    top_p: 1.0,
    max_tokens: 4096,
    description: '',
  })
  isEditingConfig.value = false
  editingConfigId.value = null
  currentProviderInfo.value = null
  recommendedModels.value = []
  defaultBaseUrl.value = ''
}

const handleConfigSubmit = async () => {
  const formEl = configFormRef.value
  if (!formEl) return

  await formEl.validate(async (valid) => {
    if (!valid) return

    configSubmitLoading.value = true
    try {
      const payload = { ...configForm }
      // Use default base URL if empty
      if (!payload.api_base_url && defaultBaseUrl.value) {
        payload.api_base_url = defaultBaseUrl.value
      }
      // On edit: always include api_key (empty string means "keep existing" on backend)
      // On create: api_key is required by form validation

      if (isEditingConfig.value) {
        await updateModelConfig(editingConfigId.value, payload)
        ElMessage.success('配置更新成功')
      } else {
        await createModelConfig(payload)
        ElMessage.success('配置创建成功')
      }
      configDialogVisible.value = false
      await fetchConfigs()
    } catch (error) {
      ElMessage.error(error?.response?.data?.message || error?.response?.data?.api_key?.[0] || '操作失败，请检查配置')
    } finally {
      configSubmitLoading.value = false
    }
  })
}

const handleDelete = async (config) => {
  try {
    await ElMessageBox.confirm(
      `确定要删除配置「${config.name}」吗？`,
      '删除确认',
      { confirmButtonText: '确定删除', cancelButtonText: '取消', type: 'warning' }
    )
    await deleteModelConfig(config.id)
    ElMessage.success('配置已删除')
    await fetchConfigs()
  } catch {
    // cancelled
  }
}

const handleTestConnection = async (config) => {
  // API key is not returned from list API (write_only field)
  // Open edit dialog so user can test connection with their key
  await openEditDialog(config)
  ElMessage.info('请在弹窗中填写 API Key 后点击「测试连接」')
}

const handleTestConnectionInDialog = async () => {
  if (!configForm.provider || !configForm.model_name || !configForm.api_key) {
    ElMessage.warning('请先选择供应商、模型并填写API密钥')
    return
  }

  testConnectionLoading.value = true
  try {
    const result = await testModelConnection({
      provider: configForm.provider,
      model_name: configForm.model_name,
      api_key: configForm.api_key,
      api_base_url: configForm.api_base_url || defaultBaseUrl.value || undefined,
    })
    ElMessage.success(result.message || '连接测试成功！')
  } catch (error) {
    ElMessage.error(error?.response?.data?.message || '连接测试失败')
  } finally {
    testConnectionLoading.value = false
  }
}

// ==================== Helpers ====================
const getProviderLabel = (provider) => {
  const p = providers.value.find((p) => p.id === provider)
  return p?.name || provider
}

const getTaskTypeLabel = (type) => {
  const map = {
    test_generation: '用例生成',
    code_analysis: '代码分析',
    bug_analysis: '缺陷分析',
    custom: '自定义',
  }
  return map[type] || type
}

const getLogStatusType = (status) => {
  const map = { completed: 'success', failed: 'danger', running: 'warning', pending: 'info' }
  return map[status] || 'info'
}

const getLogStatusLabel = (status) => {
  const map = { completed: '成功', failed: '失败', running: '运行中', pending: '等待中' }
  return map[status] || status
}

const formatDate = (date) => {
  if (!date) return '-'
  return dayjs(date).format('YYYY-MM-DD HH:mm:ss')
}

// Init
onMounted(() => {
  fetchProviders()
  fetchConfigs()
  fetchLogs()
})
</script>

<style lang="scss" scoped>
.ai-config-page {
  .card-header {
    display: flex;
    align-items: center;
    justify-content: space-between;
    font-weight: 600;
    font-size: 15px;
  }

  .provider-grid {
    display: flex;
    flex-wrap: wrap;
    gap: 8px;
  }

  .provider-chip {
    display: inline-flex;
    align-items: center;
    gap: 6px;
    padding: 6px 12px;
    border: 1px solid var(--el-border-color-light);
    border-radius: 16px;
    font-size: 13px;
    cursor: pointer;
    transition: all 0.2s;
    background: var(--el-bg-color);

    &:hover {
      border-color: var(--el-color-primary);
      color: var(--el-color-primary);
    }

    &.active {
      border-color: var(--el-color-primary);
      background: var(--el-color-primary-light-9);
      color: var(--el-color-primary);
    }

    .provider-name {
      white-space: nowrap;
    }
  }

  .provider-option {
    display: flex;
    align-items: center;
    justify-content: space-between;
    width: 100%;

    .provider-meta {
      font-size: 12px;
      color: var(--el-text-color-secondary);
    }
  }

  .model-option {
    .model-name {
      font-weight: 500;
    }
    .model-desc {
      font-size: 12px;
      color: var(--el-text-color-secondary);
      margin-top: 2px;
    }
  }

  .form-tip {
    display: flex;
    align-items: center;
    gap: 8px;
    font-size: 12px;
    color: var(--el-text-color-secondary);
    margin-top: 4px;
    line-height: 1.5;

    .docs-link {
      color: var(--el-color-primary);
      text-decoration: none;
      &:hover {
        text-decoration: underline;
      }
    }
  }

  .error-text {
    color: var(--el-color-danger);
    font-size: 13px;
  }

  .text-secondary {
    color: var(--el-text-color-secondary);
  }

  .pagination-wrapper {
    display: flex;
    justify-content: center;
    margin-top: 20px;
    padding-top: 16px;
    border-top: 1px solid var(--el-border-color-lighter);
  }
}
</style>
