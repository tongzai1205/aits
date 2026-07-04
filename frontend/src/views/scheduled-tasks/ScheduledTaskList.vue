<template>
  <div class="scheduled-task-page">
    <!-- 页面头部 -->
    <div class="page-header">
      <div class="header-left">
        <h2 class="page-title">定时任务</h2>
        <el-tag type="info" size="large">自动化测试调度中心</el-tag>
      </div>
      <div class="header-actions">
        <el-button type="primary" @click="openCreateDialog">
          <el-icon><Plus /></el-icon>
          新建任务
        </el-button>
        <el-button @click="openTokenDialog">
          <el-icon><Key /></el-icon>
          CI/CD 令牌
        </el-button>
      </div>
    </div>

    <!-- 项目选择 -->
    <div class="project-selector">
      <el-select v-model="currentProjectId" placeholder="选择项目" @change="loadTasks">
        <el-option
          v-for="project in projects"
          :key="project.id"
          :label="project.name"
          :value="project.id"
        />
      </el-select>
    </div>

    <!-- 任务列表 -->
    <div class="task-list" v-loading="loading">
      <el-empty v-if="!tasks.length && !loading" description="暂无定时任务">
        <el-button type="primary" @click="openCreateDialog">创建第一个任务</el-button>
      </el-empty>

      <el-table v-else :data="tasks" stripe>
        <el-table-column prop="name" label="任务名称" min-width="180">
          <template #default="{ row }">
            <div class="task-name">
              <span>{{ row.name }}</span>
              <el-tag size="small" :type="row.is_active ? 'success' : 'info'">
                {{ row.is_active ? '启用' : '禁用' }}
              </el-tag>
            </div>
          </template>
        </el-table-column>

        <el-table-column prop="task_type_display" label="任务类型" width="120" />

        <el-table-column label="执行计划" width="180">
          <template #default="{ row }">
            <div class="cron-info">
              <el-tag size="small" type="warning">{{ row.cron_expression }}</el-tag>
              <div class="next-run" v-if="row.next_run">
                下次: {{ formatDateTime(row.next_run) }}
              </div>
            </div>
          </template>
        </el-table-column>

        <el-table-column label="上次执行" width="160">
          <template #default="{ row }">
            <div v-if="row.last_run">
              <div>{{ formatDateTime(row.last_run) }}</div>
            </div>
            <span v-else class="text-muted">从未执行</span>
          </template>
        </el-table-column>

        <el-table-column label="操作" width="200" fixed="right">
          <template #default="{ row }">
            <el-button size="small" type="primary" @click="executeTask(row)">
              <el-icon><VideoPlay /></el-icon>
              执行
            </el-button>
            <el-button size="small" @click="openEditDialog(row)">
              <el-icon><Edit /></el-icon>
            </el-button>
            <el-button size="small" type="danger" @click="deleteTask(row)">
              <el-icon><Delete /></el-icon>
            </el-button>
          </template>
        </el-table-column>
      </el-table>
    </div>

    <!-- 创建/编辑任务对话框 -->
    <el-dialog
      v-model="dialogVisible"
      :title="isEdit ? '编辑定时任务' : '新建定时任务'"
      width="600px"
      @close="resetForm"
    >
      <el-form :model="form" :rules="rules" ref="formRef" label-width="120px">
        <el-form-item label="任务名称" prop="name">
          <el-input v-model="form.name" placeholder="输入任务名称" />
        </el-form-item>

        <el-form-item label="任务类型" prop="task_type">
          <el-select v-model="form.task_type" placeholder="选择任务类型" :disabled="isEdit">
            <el-option label="HTTP测试套件" value="http_suite" />
            <el-option label="Web测试" value="web_test" disabled />
            <el-option label="AI任务" value="ai_task" disabled />
          </el-select>
        </el-form-item>

        <el-form-item label="测试套件" prop="suite_id" v-if="form.task_type === 'http_suite'">
          <el-select v-model="form.suite_id" placeholder="选择测试套件" filterable>
            <el-option
              v-for="suite in testSuites"
              :key="suite.id"
              :label="suite.name"
              :value="suite.id"
            />
          </el-select>
        </el-form-item>

        <el-form-item label="环境变量" v-if="form.task_type === 'http_suite'">
          <el-select v-model="form.environment_id" placeholder="选择环境变量（可选）" clearable>
            <el-option
              v-for="env in environments"
              :key="env.id"
              :label="env.name"
              :value="env.id"
            />
          </el-select>
        </el-form-item>

        <el-form-item label="Cron表达式" prop="cron_expression">
          <el-input v-model="form.cron_expression" placeholder="例: 0 9 * * *">
            <template #append>
              <el-popover placement="bottom" :width="400" trigger="click">
                <template #reference>
                  <el-button>预设</el-button>
                </template>
                <div class="cron-presets">
                  <div class="preset-item" @click="setCron('0 9 * * *')">
                    <span class="preset-cron">0 9 * * *</span>
                    <span class="preset-desc">每天9点</span>
                  </div>
                  <div class="preset-item" @click="setCron('0 9 * * 1-5')">
                    <span class="preset-cron">0 9 * * 1-5</span>
                    <span class="preset-desc">工作日9点</span>
                  </div>
                  <div class="preset-item" @click="setCron('0 */2 * * *')">
                    <span class="preset-cron">0 */2 * * *</span>
                    <span class="preset-desc">每2小时</span>
                  </div>
                  <div class="preset-item" @click="setCron('0 9 * * 1')">
                    <span class="preset-cron">0 9 * * 1</span>
                    <span class="preset-desc">每周一9点</span>
                  </div>
                  <div class="preset-item" @click="setCron('*/30 * * * *')">
                    <span class="preset-cron">*/30 * * * *</span>
                    <span class="preset-desc">每30分钟</span>
                  </div>
                </div>
              </el-popover>
            </template>
          </el-input>
          <div class="form-help">
            格式: 分 时 日 月 星期 |
            <a href="https://crontab.guru/" target="_blank">Cron表达式在线工具</a>
          </div>
        </el-form-item>

        <el-form-item label="启用状态">
          <el-switch v-model="form.is_active" />
        </el-form-item>
      </el-form>

      <template #footer>
        <el-button @click="dialogVisible = false">取消</el-button>
        <el-button type="primary" @click="submitForm" :loading="submitting">
          {{ isEdit ? '保存' : '创建' }}
        </el-button>
      </template>
    </el-dialog>

    <!-- CI/CD 令牌管理对话框 -->
    <el-dialog v-model="tokenDialogVisible" title="CI/CD 令牌管理" width="700px">
      <div class="token-info">
        <el-alert
          title="CI/CD 令牌用于 Jenkins 等外部系统触发测试执行"
          type="info"
          :closable="false"
          show-icon
        />
      </div>

      <div class="token-actions">
        <el-button type="primary" @click="createToken">
          <el-icon><Plus /></el-icon>
          创建令牌
        </el-button>
      </div>

      <el-table :data="tokens" v-loading="tokensLoading" stripe>
        <el-table-column prop="name" label="令牌名称" min-width="150" />
        <el-table-column prop="token_prefix" label="令牌前缀" width="120">
          <template #default="{ row }">
            <el-tag size="small">{{ row.token_prefix }}...</el-tag>
          </template>
        </el-table-column>
        <el-table-column label="状态" width="100">
          <template #default="{ row }">
            <el-tag size="small" :type="row.is_active ? 'success' : 'info'">
              {{ row.is_active ? '启用' : '禁用' }}
            </el-tag>
          </template>
        </el-table-column>
        <el-table-column label="最后使用" width="160">
          <template #default="{ row }">
            <span v-if="row.last_used_at">{{ formatDateTime(row.last_used_at) }}</span>
            <span v-else class="text-muted">从未使用</span>
          </template>
        </el-table-column>
        <el-table-column label="操作" width="100">
          <template #default="{ row }">
            <el-button size="small" type="danger" @click="deleteToken(row)">
              <el-icon><Delete /></el-icon>
            </el-button>
          </template>
        </el-table-column>
      </el-table>

      <div class="jenkins-guide" v-if="newToken">
        <el-divider />
        <h4>新创建的令牌</h4>
        <el-alert
          title="请立即复制并安全保存此令牌，关闭对话框后将无法再次查看"
          type="warning"
          :closable="false"
          show-icon
        />
        <div class="token-display">
          <el-input v-model="newToken" readonly>
            <template #append>
              <el-button @click="copyToken">
                <el-icon><CopyDocument /></el-icon>
              </el-button>
            </template>
          </el-input>
        </div>

        <h4>Jenkins 集成示例</h4>
        <div class="code-block">
          <pre><code>// Jenkins Pipeline 示例
stage('Trigger API Tests') {
  steps {
    script {
      def response = httpRequest(
        url: "${PLATFORM_URL}/api/v1/ci/run/",
        httpMode: 'POST',
        contentType: 'APPLICATION_JSON',
        customHeaders: [[name: 'Authorization', value: "Bearer ${CI_TOKEN}"]],
        requestBody: '{"suite_id": 1, "environment_id": 1}'
      )
      def result = readJSON(text: response.content)
      env.RUN_ID = result.data.run_id
    }
  }
}

stage('Wait for Results') {
  steps {
    script {
      def completed = false
      while (!completed) {
        sleep(5)
        def status = httpRequest(
          url: "${PLATFORM_URL}/api/v1/ci/run/${env.RUN_ID}/results/",
          customHeaders: [[name: 'Authorization', value: "Bearer ${CI_TOKEN}"]]
        )
        def data = readJSON(text: status.content)
        if (data.data.status in ['passed', 'failed', 'error']) {
          completed = true
        }
      }
    }
  }
}

stage('Download Report') {
  steps {
    sh """
      curl -s -H "Authorization: Bearer ${CI_TOKEN}" \
        "${PLATFORM_URL}/api/v1/ci/run/${env.RUN_ID}/junit.xml" \
        -o junit-results.xml
    """
  }
}

post {
  always {
    junit 'junit-results.xml'
  }
}</code></pre>
        </div>
      </div>
    </el-dialog>
  </div>
</template>

<script setup>
import { ref, onMounted, computed } from 'vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import { Plus, Delete, Edit, VideoPlay, Key, CopyDocument } from '@element-plus/icons-vue'
import {
  getScheduledTasks,
  createScheduledTask,
  updateScheduledTask,
  deleteScheduledTask,
  executeScheduledTask,
  getCICDTokens,
  createCICDToken,
  deleteCICDToken,
} from '@/api/scheduledTasks'
import { getProjects } from '@/api/projects'
import { getTestSuites, getEnvironments } from '@/api/httpTests'

const loading = ref(false)
const submitting = ref(false)
const tasks = ref([])
const projects = ref([])
const currentProjectId = ref(null)
const testSuites = ref([])
const environments = ref([])

// 对话框
const dialogVisible = ref(false)
const isEdit = ref(false)
const formRef = ref(null)
const form = ref({
  name: '',
  task_type: 'http_suite',
  suite_id: null,
  environment_id: null,
  cron_expression: '',
  is_active: true,
})

const rules = {
  name: [{ required: true, message: '请输入任务名称', trigger: 'blur' }],
  task_type: [{ required: true, message: '请选择任务类型', trigger: 'change' }],
  suite_id: [{ required: true, message: '请选择测试套件', trigger: 'change' }],
  cron_expression: [{ required: true, message: '请输入Cron表达式', trigger: 'blur' }],
}

// CI/CD 令牌
const tokenDialogVisible = ref(false)
const tokens = ref([])
const tokensLoading = ref(false)
const newToken = ref('')

onMounted(async () => {
  await loadProjects()
})

const loadProjects = async () => {
  try {
    const res = await getProjects()
    // Projects API returns raw DRF paginated response { count, results }
    // not wrapped in success_response { code, data }
    const projectList = res.results || res.data?.results || res.data || []
    projects.value = Array.isArray(projectList) ? projectList : []
    if (projects.value.length > 0) {
      currentProjectId.value = projects.value[0].id
      await loadTasks()
    }
  } catch (error) {
    console.error('加载项目列表失败:', error)
  }
}

const loadTasks = async () => {
  if (!currentProjectId.value) return

  loading.value = true
  try {
    const res = await getScheduledTasks(currentProjectId.value)
    // List API returns raw DRF paginated response { count, results }
    const taskList = res.results || res.data?.results || res.data || []
    tasks.value = Array.isArray(taskList) ? taskList : []
  } catch (error) {
    console.error('加载任务列表失败:', error)
    ElMessage.error('加载任务列表失败')
  } finally {
    loading.value = false
  }
}

const loadTestSuites = async () => {
  if (!currentProjectId.value) return

  try {
    // 获取所有集合
    const collectionsRes = await import('@/api/httpTests').then(m => m.getCollections(currentProjectId.value))
    if (collectionsRes.code === 0) {
      const collections = collectionsRes.data.results || collectionsRes.data
      const suites = []
      for (const collection of collections) {
        const suitesRes = await getTestSuites(currentProjectId.value, collection.id)
        if (suitesRes.code === 0) {
          suites.push(...(suitesRes.data.results || suitesRes.data))
        }
      }
      testSuites.value = suites
    }

    // 获取环境变量
    const envsRes = await getEnvironments(currentProjectId.value)
    if (envsRes.code === 0) {
      environments.value = envsRes.data.results || envsRes.data
    }
  } catch (error) {
    console.error('加载测试套件失败:', error)
  }
}

const openCreateDialog = async () => {
  if (!currentProjectId.value) {
    ElMessage.warning('请先选择项目')
    return
  }

  isEdit.value = false
  dialogVisible.value = true
  await loadTestSuites()
}

const openEditDialog = async (task) => {
  isEdit.value = true
  form.value = {
    name: task.name,
    task_type: task.task_type,
    suite_id: task.config?.suite_id,
    environment_id: task.config?.environment_id,
    cron_expression: task.cron_expression,
    is_active: task.is_active,
  }
  dialogVisible.value = true
  await loadTestSuites()
}

const resetForm = () => {
  form.value = {
    name: '',
    task_type: 'http_suite',
    suite_id: null,
    environment_id: null,
    cron_expression: '',
    is_active: true,
  }
  formRef.value?.resetFields()
}

const submitForm = async () => {
  const valid = await formRef.value?.validate().catch(() => false)
  if (!valid) return

  submitting.value = true
  try {
    const data = {
      name: form.value.name,
      task_type: form.value.task_type,
      cron_expression: form.value.cron_expression,
      is_active: form.value.is_active,
      config: {
        suite_id: form.value.suite_id,
        environment_id: form.value.environment_id,
      },
    }

    let res
    if (isEdit.value) {
      res = await updateScheduledTask(currentProjectId.value, form.value.id, data)
    } else {
      res = await createScheduledTask(currentProjectId.value, data)
    }

    if (res.code === 0) {
      ElMessage.success(isEdit.value ? '更新成功' : '创建成功')
      dialogVisible.value = false
      await loadTasks()
    } else {
      ElMessage.error(res.message || '操作失败')
    }
  } catch (error) {
    console.error('提交失败:', error)
    ElMessage.error('操作失败')
  } finally {
    submitting.value = false
  }
}

const executeTask = async (task) => {
  try {
    await ElMessageBox.confirm('确定要立即执行此任务吗？', '提示', {
      confirmButtonText: '确定',
      cancelButtonText: '取消',
      type: 'info',
    })

    const res = await executeScheduledTask(currentProjectId.value, task.id)
    if (res.code === 0) {
      ElMessage.success('任务已触发，正在执行中')
      await loadTasks()
    } else {
      ElMessage.error(res.message || '执行失败')
    }
  } catch (error) {
    if (error !== 'cancel') {
      console.error('执行失败:', error)
      ElMessage.error('执行失败')
    }
  }
}

const deleteTask = async (task) => {
  try {
    await ElMessageBox.confirm('确定要删除此任务吗？', '警告', {
      confirmButtonText: '确定',
      cancelButtonText: '取消',
      type: 'warning',
    })

    const res = await deleteScheduledTask(currentProjectId.value, task.id)
    if (res.code === 0) {
      ElMessage.success('删除成功')
      await loadTasks()
    } else {
      ElMessage.error(res.message || '删除失败')
    }
  } catch (error) {
    if (error !== 'cancel') {
      console.error('删除失败:', error)
      ElMessage.error('删除失败')
    }
  }
}

// CI/CD 令牌管理
const openTokenDialog = async () => {
  if (!currentProjectId.value) {
    ElMessage.warning('请先选择项目')
    return
  }

  tokenDialogVisible.value = true
  newToken.value = ''
  await loadTokens()
}

const loadTokens = async () => {
  tokensLoading.value = true
  try {
    const res = await getCICDTokens(currentProjectId.value)
    const tokenList = res.results || res.data?.results || res.data || []
    tokens.value = Array.isArray(tokenList) ? tokenList : []
  } catch (error) {
    console.error('加载令牌失败:', error)
  } finally {
    tokensLoading.value = false
  }
}

const createToken = async () => {
  try {
    const { value } = await ElMessageBox.prompt('请输入令牌名称', '创建CI/CD令牌', {
      confirmButtonText: '创建',
      cancelButtonText: '取消',
      inputPattern: /\S+/,
      inputErrorMessage: '令牌名称不能为空',
    })

    const res = await createCICDToken(currentProjectId.value, {
      name: value,
    })

    if (res.code === 0) {
      newToken.value = res.data.token
      ElMessage.success('令牌创建成功')
      await loadTokens()
    } else {
      ElMessage.error(res.message || '创建失败')
    }
  } catch (error) {
    if (error !== 'cancel') {
      console.error('创建失败:', error)
      ElMessage.error('创建失败')
    }
  }
}

const deleteToken = async (token) => {
  try {
    await ElMessageBox.confirm('确定要删除此令牌吗？删除后使用该令牌的外部系统将无法访问。', '警告', {
      confirmButtonText: '确定',
      cancelButtonText: '取消',
      type: 'warning',
    })

    const res = await deleteCICDToken(currentProjectId.value, token.id)
    if (res.code === 0) {
      ElMessage.success('删除成功')
      await loadTokens()
    } else {
      ElMessage.error(res.message || '删除失败')
    }
  } catch (error) {
    if (error !== 'cancel') {
      console.error('删除失败:', error)
      ElMessage.error('删除失败')
    }
  }
}

const copyToken = () => {
  navigator.clipboard.writeText(newToken.value).then(() => {
    ElMessage.success('已复制到剪贴板')
  }).catch(() => {
    ElMessage.error('复制失败，请手动复制')
  })
}

const setCron = (cron) => {
  form.value.cron_expression = cron
}

const formatDateTime = (dateTime) => {
  if (!dateTime) return ''
  const date = new Date(dateTime)
  return date.toLocaleString('zh-CN', {
    year: 'numeric',
    month: '2-digit',
    day: '2-digit',
    hour: '2-digit',
    minute: '2-digit',
  })
}
</script>

<style lang="scss" scoped>
.scheduled-task-page {
  padding: 20px;
}

.page-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 24px;

  .header-left {
    display: flex;
    align-items: center;
    gap: 16px;
  }

  .page-title {
    margin: 0;
    font-size: 24px;
    font-weight: 600;
  }
}

.project-selector {
  margin-bottom: 20px;
}

.task-list {
  background: var(--bg-white);
  border-radius: var(--radius-medium);
  padding: 20px;
}

.task-name {
  display: flex;
  align-items: center;
  gap: 8px;
}

.cron-info {
  display: flex;
  flex-direction: column;
  gap: 4px;

  .next-run {
    font-size: 12px;
    color: var(--text-secondary);
  }
}

.text-muted {
  color: var(--text-secondary);
  font-size: 13px;
}

.form-help {
  font-size: 12px;
  color: var(--text-secondary);
  margin-top: 4px;

  a {
    color: var(--primary-color);
    text-decoration: none;

    &:hover {
      text-decoration: underline;
    }
  }
}

.cron-presets {
  display: flex;
  flex-direction: column;
  gap: 8px;

  .preset-item {
    padding: 8px;
    border-radius: 4px;
    cursor: pointer;
    transition: background 0.2s;

    &:hover {
      background: var(--bg-gray);
    }

    .preset-cron {
      font-family: monospace;
      font-weight: 500;
      margin-right: 8px;
    }

    .preset-desc {
      color: var(--text-secondary);
      font-size: 13px;
    }
  }
}

.token-info {
  margin-bottom: 16px;
}

.token-actions {
  margin-bottom: 16px;
}

.jenkins-guide {
  h4 {
    margin: 16px 0 8px;
    font-size: 14px;
    font-weight: 600;
  }

  .token-display {
    margin: 12px 0;
  }

  .code-block {
    background: var(--bg-gray);
    border-radius: 4px;
    padding: 12px;
    overflow-x: auto;

    pre {
      margin: 0;
      font-size: 12px;
      line-height: 1.5;
    }

    code {
      font-family: 'Courier New', monospace;
    }
  }
}
</style>
