<template>
  <div class="http-test-page">
    <!-- ============ Top Toolbar ============ -->
    <div class="top-toolbar">
      <div class="toolbar-left">
        <el-select
          v-model="selectedProjectId"
          placeholder="选择项目"
          clearable
          style="width: 200px"
          @change="handleProjectChange"
        >
          <el-option v-for="p in projects" :key="p.id" :label="p.name" :value="p.id" />
        </el-select>
        <el-divider direction="vertical" />
        <el-select
          v-model="activeEnvironmentId"
          placeholder="选择环境"
          clearable
          style="width: 180px"
          @change="handleEnvironmentChange"
        >
          <el-option
            v-for="env in environments"
            :key="env.id"
            :label="env.name"
            :value="env.id"
          >
            <span>{{ env.name }}</span>
            <el-tag v-if="env.is_active" size="small" type="success" style="margin-left: 6px">活跃</el-tag>
          </el-option>
        </el-select>
        <el-button size="small" @click="openEnvDialog">
          <el-icon><Setting /></el-icon> 环境管理
        </el-button>
      </div>
      <div class="toolbar-right">
        <el-button @click="openCollectionDialog">
          <el-icon><Plus /></el-icon> 新建集合
        </el-button>
      </div>
    </div>

    <!-- ============ Main Layout ============ -->
    <div class="main-content">
      <!-- Left Tree Sidebar -->
      <div class="tree-sidebar" :class="{ collapsed: treeCollapsed }">
        <div class="sidebar-header">
          <span v-show="!treeCollapsed" class="sidebar-title">集合</span>
          <el-icon class="collapse-icon" @click="treeCollapsed = !treeCollapsed">
            <Fold v-if="!treeCollapsed" />
            <Expand v-else />
          </el-icon>
        </div>
        <div v-show="!treeCollapsed" class="sidebar-body">
          <el-input
            v-model="treeFilter"
            placeholder="搜索..."
            clearable
            size="small"
            class="tree-filter"
          />
          <div v-if="!selectedProjectId" class="sidebar-empty">
            <el-empty :image-size="60" description="请先选择项目" />
          </div>
          <div v-else-if="treeData.length === 0" class="sidebar-empty">
            <el-empty :image-size="60" description="暂无集合，点击上方按钮创建" />
          </div>
          <el-tree
            v-else
            ref="treeRef"
            :data="treeData"
            :props="treeProps"
            node-key="nodeId"
            highlight-current
            :default-expand-all="false"
            :expand-on-click-node="false"
            :filter-node-method="filterTreeNode"
            @node-click="handleTreeNodeClick"
            @node-contextmenu="handleTreeContextMenu"
          >
            <template #default="{ node, data: nodeData }">
              <span class="tree-node">
                <el-icon :size="14" :style="{ color: getNodeColor(nodeData) }">
                  <component :is="getNodeIcon(nodeData)" />
                </el-icon>
                <span class="tree-node-label">{{ node.label }}</span>
                <el-tag
                  v-if="nodeData.type === 'request'"
                  :type="methodTagColor(nodeData.method)"
                  size="small"
                  class="tree-node-method"
                >
                  {{ nodeData.method }}
                </el-tag>
              </span>
            </template>
          </el-tree>
        </div>
      </div>

      <!-- Center Workspace -->
      <div class="workspace">
        <!-- Tab Bar -->
        <div class="tab-bar" v-if="openTabs.length > 0">
          <div
            v-for="tab in openTabs"
            :key="tab.id"
            class="tab-item"
            :class="{ active: activeTabId === tab.id }"
            @click="activeTabId = tab.id"
          >
            <el-icon :size="12" :style="{ color: methodColor(tab.request.method) }">
              <Document />
            </el-icon>
            <span class="tab-label">{{ tab.name || '未命名请求' }}</span>
            <el-icon class="tab-close" @click.stop="closeTab(tab.id)"><Close /></el-icon>
          </div>
          <div class="tab-add" @click="createNewRequest">
            <el-icon><Plus /></el-icon>
          </div>
        </div>

        <!-- Empty State -->
        <div v-if="!activeTab" class="workspace-empty">
          <el-empty :image-size="120" description="从左侧选择请求，或创建新请求开始测试">
            <el-button type="primary" @click="createNewRequest">新建请求</el-button>
          </el-empty>
        </div>

        <!-- Request Editor + Response -->
        <template v-if="activeTab">
          <!-- URL Bar -->
          <div class="url-bar">
            <el-select v-model="activeTab.request.method" style="width: 120px" class="method-select">
              <el-option v-for="m in httpMethods" :key="m" :label="m" :value="m" />
            </el-select>
            <el-input
              v-model="activeTab.request.url"
              placeholder="输入请求 URL，支持 {{variable}} 变量"
              class="url-input"
              @keyup.enter="sendCurrentRequest"
            />
            <el-button
              type="primary"
              @click="sendCurrentRequest"
              :loading="activeTab.sending"
              class="send-btn"
            >
              Send
            </el-button>
            <el-button
              v-if="activeTab.collectionId"
              @click="saveCurrentRequest"
              :loading="activeTab.saving"
              :title="activeTab.requestId ? '保存到集合' : '新建并保存到集合'"
            >
              <el-icon><Check /></el-icon>
            </el-button>
          </div>

          <!-- Request & Response Split -->
          <div class="request-response-split">
            <!-- Request Section -->
            <div class="request-section">
              <el-tabs v-model="activeTab.reqTab" class="compact-tabs">
                <el-tab-pane label="Params" name="params">
                  <div class="kv-editor">
                    <div class="kv-header">
                      <span class="kv-col-check"></span>
                      <span class="kv-col-key">参数名</span>
                      <span class="kv-col-value">值</span>
                      <span class="kv-col-desc">描述</span>
                      <span class="kv-col-action"></span>
                    </div>
                    <div
                      v-for="(p, i) in activeTab.request.query_params"
                      :key="'p' + i"
                      class="kv-row"
                    >
                      <el-checkbox v-model="p.enabled" class="kv-col-check" />
                      <el-input v-model="p.key" placeholder="Key" size="small" class="kv-col-key" />
                      <el-input v-model="p.value" placeholder="Value" size="small" class="kv-col-value" />
                      <el-input v-model="p.description" placeholder="描述" size="small" class="kv-col-desc" />
                      <el-button type="danger" link size="small" class="kv-col-action" @click="removeQueryParam(i)">
                        <el-icon><Delete /></el-icon>
                      </el-button>
                    </div>
                    <el-button type="primary" link size="small" @click="addQueryParam" class="kv-add">
                      <el-icon><Plus /></el-icon> 添加参数
                    </el-button>
                  </div>
                </el-tab-pane>

                <el-tab-pane label="Headers" name="headers">
                  <div class="kv-editor">
                    <div class="kv-header">
                      <span class="kv-col-check"></span>
                      <span class="kv-col-key">Header</span>
                      <span class="kv-col-value">值</span>
                      <span class="kv-col-desc">描述</span>
                      <span class="kv-col-action"></span>
                    </div>
                    <div
                      v-for="(h, i) in activeTab.request.headers"
                      :key="'h' + i"
                      class="kv-row"
                    >
                      <el-checkbox v-model="h.enabled" class="kv-col-check" />
                      <el-input v-model="h.key" placeholder="Header" size="small" class="kv-col-key" />
                      <el-input v-model="h.value" placeholder="Value" size="small" class="kv-col-value" />
                      <el-input v-model="h.description" placeholder="描述" size="small" class="kv-col-desc" />
                      <el-button type="danger" link size="small" class="kv-col-action" @click="removeHeader(i)">
                        <el-icon><Delete /></el-icon>
                      </el-button>
                    </div>
                    <el-button type="primary" link size="small" @click="addHeader" class="kv-add">
                      <el-icon><Plus /></el-icon> 添加Header
                    </el-button>
                  </div>
                </el-tab-pane>

                <el-tab-pane label="Body" name="body">
                  <div class="body-editor">
                    <el-radio-group v-model="activeTab.request.body_type" size="small">
                      <el-radio-button value="none">none</el-radio-button>
                      <el-radio-button value="json">JSON</el-radio-button>
                      <el-radio-button value="form_data">form-data</el-radio-button>
                      <el-radio-button value="x_www_form_urlencoded">x-www-form-urlencoded</el-radio-button>
                      <el-radio-button value="raw">raw</el-radio-button>
                    </el-radio-group>

                    <div class="body-content">
                      <template v-if="activeTab.request.body_type === 'json' || activeTab.request.body_type === 'raw'">
                        <el-input
                          v-model="activeTab.request.body_content"
                          type="textarea"
                          :rows="10"
                          placeholder='{"key": "value"}'
                          class="body-textarea"
                        />
                      </template>
                      <template v-if="activeTab.request.body_type === 'form_data' || activeTab.request.body_type === 'x_www_form_urlencoded'">
                        <div class="kv-editor">
                          <div class="kv-header">
                            <span class="kv-col-check"></span>
                            <span class="kv-col-key">Key</span>
                            <span class="kv-col-value">Value</span>
                            <span class="kv-col-desc">描述</span>
                            <span class="kv-col-action"></span>
                          </div>
                          <div
                            v-for="(f, i) in activeTab.request.body_form_data"
                            :key="'f' + i"
                            class="kv-row"
                          >
                            <el-checkbox v-model="f.enabled" class="kv-col-check" />
                            <el-input v-model="f.key" placeholder="Key" size="small" class="kv-col-key" />
                            <el-input v-model="f.value" placeholder="Value" size="small" class="kv-col-value" />
                            <el-input v-model="f.description" placeholder="描述" size="small" class="kv-col-desc" />
                            <el-button type="danger" link size="small" class="kv-col-action" @click="removeFormData(i)">
                              <el-icon><Delete /></el-icon>
                            </el-button>
                          </div>
                          <el-button type="primary" link size="small" @click="addFormData" class="kv-add">
                            <el-icon><Plus /></el-icon> 添加字段
                          </el-button>
                        </div>
                      </template>
                      <div v-if="activeTab.request.body_type === 'none'" class="body-none">
                        此请求没有 Body
                      </div>
                    </div>
                  </div>
                </el-tab-pane>

                <el-tab-pane label="Auth" name="auth">
                  <div class="auth-editor">
                    <el-select v-model="activeTab.request.auth_type" style="width: 200px" size="small">
                      <el-option label="无认证" value="none" />
                      <el-option label="Bearer Token" value="bearer" />
                      <el-option label="Basic Auth" value="basic" />
                      <el-option label="API Key" value="api_key" />
                    </el-select>

                    <div v-if="activeTab.request.auth_type === 'bearer'" class="auth-fields">
                      <el-input
                        v-model="activeTab.request.auth_config.token"
                        placeholder="Token"
                        size="small"
                        style="max-width: 500px"
                      >
                        <template #prepend>Token</template>
                      </el-input>
                    </div>
                    <div v-if="activeTab.request.auth_type === 'basic'" class="auth-fields">
                      <el-input
                        v-model="activeTab.request.auth_config.username"
                        placeholder="用户名"
                        size="small"
                        style="max-width: 300px"
                      >
                        <template #prepend>用户名</template>
                      </el-input>
                      <el-input
                        v-model="activeTab.request.auth_config.password"
                        placeholder="密码"
                        size="small"
                        style="max-width: 300px"
                        type="password"
                        show-password
                      >
                        <template #prepend>密码</template>
                      </el-input>
                    </div>
                    <div v-if="activeTab.request.auth_type === 'api_key'" class="auth-fields">
                      <el-input
                        v-model="activeTab.request.auth_config.key"
                        placeholder="Key 名称"
                        size="small"
                        style="max-width: 300px"
                      >
                        <template #prepend>Key</template>
                      </el-input>
                      <el-input
                        v-model="activeTab.request.auth_config.value"
                        placeholder="Value"
                        size="small"
                        style="max-width: 300px"
                      >
                        <template #prepend>Value</template>
                      </el-input>
                      <el-select
                        v-model="activeTab.request.auth_config.in"
                        style="width: 150px"
                        size="small"
                      >
                        <el-option label="Header" value="header" />
                        <el-option label="Query" value="query" />
                      </el-select>
                    </div>
                    <div v-if="activeTab.request.auth_type === 'none'" class="body-none">
                      此请求没有认证
                    </div>
                  </div>
                </el-tab-pane>
              </el-tabs>
            </div>

            <!-- Response Section -->
            <div class="response-section">
              <div class="response-header">
                <span class="response-title">响应</span>
                <div v-if="activeTab.response" class="response-meta">
                  <el-tag
                    :type="statusTagColor(activeTab.response.status_code)"
                    size="small"
                  >
                    {{ activeTab.response.status_code || 'Error' }}
                  </el-tag>
                  <span class="response-time">{{ activeTab.response.response_time || 0 }}ms</span>
                  <span class="response-size">{{ formatBytes(activeTab.response.response_size) }}</span>
                </div>
              </div>

              <el-tabs v-model="activeTab.resTab" class="compact-tabs">
                <el-tab-pane label="Body" name="body">
                  <div v-if="!activeTab.response" class="response-empty">
                    点击 Send 发送请求
                  </div>
                  <div v-else-if="activeTab.response.error" class="response-error">
                    <el-alert :title="activeTab.response.error" type="error" :closable="false" show-icon />
                    <pre v-if="activeTab.response.response_body" class="response-body-pre">{{ activeTab.response.response_body }}</pre>
                  </div>
                  <div v-else class="response-body">
                    <div class="response-body-actions">
                      <el-radio-group v-model="responseBodyFormat" size="small">
                        <el-radio-button
                          v-for="fmt in responseBodyFormats"
                          :key="fmt.value"
                          :value="fmt.value"
                        >{{ fmt.label }}</el-radio-button>
                      </el-radio-group>
                      <div class="response-body-actions-right">
                        <el-button size="small" @click="copyResponseBody">
                          <el-icon><DocumentCopy /></el-icon> 复制
                        </el-button>
                        <el-button v-if="activeFormat === 'json'" size="small" @click="formatResponseBody">
                          <el-icon><MagicStick /></el-icon> 格式化
                        </el-button>
                      </div>
                    </div>
                    <!-- JSON / Text mode -->
                    <pre v-if="activeFormat !== 'html'" class="response-body-pre" :class="'fmt-' + activeFormat">{{ displayResponseBody }}</pre>
                    <!-- HTML mode: render in iframe for safety -->
                    <div v-else class="response-html-preview">
                      <iframe
                        :srcdoc="activeTab.response.response_body"
                        sandbox="allow-same-origin"
                        class="response-html-iframe"
                      ></iframe>
                    </div>
                  </div>
                </el-tab-pane>

                <el-tab-pane :label="`Headers (${responseHeaderCount})`" name="headers">
                  <div v-if="!activeTab.response" class="response-empty">
                    点击 Send 发送请求
                  </div>
                  <el-table v-else :data="responseHeadersList" size="small" stripe>
                    <el-table-column prop="key" label="Header" width="250" />
                    <el-table-column prop="value" label="Value" />
                  </el-table>
                </el-tab-pane>
              </el-tabs>
            </div>
          </div>
        </template>
      </div>
    </div>

    <!-- ============ Context Menu ============ -->
    <div
      v-if="contextMenu.visible"
      class="context-menu"
      :style="{ left: contextMenu.x + 'px', top: contextMenu.y + 'px' }"
    >
      <div
        v-for="item in contextMenu.items"
        :key="item.label"
        class="context-menu-item"
        @click="handleContextAction(item.action)"
      >
        {{ item.label }}
      </div>
    </div>

    <!-- ============ Collection Dialog ============ -->
    <el-dialog
      v-model="showCollectionDialog"
      :title="editingCollection ? '编辑集合' : '新建集合'"
      width="500px"
      :close-on-click-modal="false"
    >
      <el-form :model="collectionForm" label-width="80px">
        <el-form-item label="名称" required>
          <el-input v-model="collectionForm.name" placeholder="集合名称" />
        </el-form-item>
        <el-form-item label="Base URL">
          <el-input v-model="collectionForm.base_url" placeholder="https://api.example.com" />
        </el-form-item>
        <el-form-item label="描述">
          <el-input v-model="collectionForm.description" type="textarea" :rows="2" placeholder="可选" />
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="showCollectionDialog = false">取消</el-button>
        <el-button type="primary" @click="saveCollection" :loading="savingCollection">保存</el-button>
      </template>
    </el-dialog>

    <!-- ============ Folder Dialog ============ -->
    <el-dialog
      v-model="showFolderDialog"
      title="新建文件夹"
      width="450px"
      :close-on-click-modal="false"
    >
      <el-form :model="folderForm" label-width="80px">
        <el-form-item label="名称" required>
          <el-input v-model="folderForm.name" placeholder="文件夹名称" />
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="showFolderDialog = false">取消</el-button>
        <el-button type="primary" @click="saveFolder" :loading="savingFolder">保存</el-button>
      </template>
    </el-dialog>

    <!-- ============ Environment Dialog ============ -->
    <el-dialog
      v-model="showEnvDialog"
      title="环境管理"
      width="700px"
      :close-on-click-modal="false"
    >
      <div class="env-manager">
        <div class="env-list">
          <div
            v-for="env in environments"
            :key="env.id"
            class="env-item"
            :class="{ active: env.id === activeEnvironmentId }"
            @click="selectEnvironment(env)"
          >
            <span class="env-name">{{ env.name }}</span>
            <el-tag v-if="env.is_active" type="success" size="small">活跃</el-tag>
            <el-tag :type="env.scope === 'global' ? '' : 'warning'" size="small">
              {{ env.scope === 'global' ? '全局' : '集合' }}
            </el-tag>
          </div>
          <el-button type="primary" link size="small" @click="addNewEnv" style="margin-top: 8px">
            <el-icon><Plus /></el-icon> 新建环境
          </el-button>
        </div>
        <div class="env-editor" v-if="envEditing">
          <el-form label-width="70px" size="small">
            <el-form-item label="名称">
              <el-input v-model="envEditing.name" placeholder="环境名称" />
            </el-form-item>
            <el-form-item label="范围">
              <el-select v-model="envEditing.scope" style="width: 100%">
                <el-option label="全局" value="global" />
                <el-option label="集合" value="collection" />
              </el-select>
            </el-form-item>
            <el-form-item label="变量">
              <div class="env-vars">
                <div class="kv-header">
                  <span class="kv-col-check"></span>
                  <span class="kv-col-key">变量名</span>
                  <span class="kv-col-value">值</span>
                  <span class="kv-col-action"></span>
                </div>
                <div
                  v-for="(v, i) in envEditing.variables"
                  :key="'v' + i"
                  class="kv-row"
                >
                  <el-checkbox v-model="v.enabled" class="kv-col-check" />
                  <el-input v-model="v.key" placeholder="变量名" size="small" class="kv-col-key" />
                  <el-input v-model="v.value" placeholder="值" size="small" class="kv-col-value" />
                  <el-button type="danger" link size="small" class="kv-col-action" @click="envEditing.variables.splice(i, 1)">
                    <el-icon><Delete /></el-icon>
                  </el-button>
                </div>
                <el-button type="primary" link size="small" @click="addEnvVar" class="kv-add">
                  <el-icon><Plus /></el-icon> 添加变量
                </el-button>
              </div>
            </el-form-item>
          </el-form>
          <div class="env-actions">
            <el-button type="success" size="small" @click="activateEnv(envEditing)" :disabled="envEditing.is_active">
              激活
            </el-button>
            <el-button type="primary" size="small" @click="saveEnv(envEditing)">保存</el-button>
            <el-button type="danger" size="small" @click="deleteEnv(envEditing)">删除</el-button>
          </div>
        </div>
        <div class="env-editor env-editor-empty" v-else>
          <el-empty :image-size="60" description="选择或新建环境进行编辑" />
        </div>
      </div>
    </el-dialog>
  </div>
</template>

<script setup>
import { ref, reactive, computed, watch, onMounted, onUnmounted, nextTick } from 'vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import {
  Plus, Delete, Close, Document, Folder, FolderOpened,
  Fold, Expand, Setting, Check, DocumentCopy, MagicStick,
  Link as LinkIcon,
} from '@element-plus/icons-vue'
import {
  getCollections, getCollectionTree, createCollection, updateCollection, deleteCollection,
  getFolders, createFolder,
  getRequest, createRequest, updateRequest, deleteRequest,
  executeRequest, sendRequest,
  getEnvironments, createEnvironment, updateEnvironment, deleteEnvironment, activateEnvironment,
} from '@/api/httpTests'
import { getProjects } from '@/api/projects'

// ==================== Constants ====================
const httpMethods = ['GET', 'POST', 'PUT', 'DELETE', 'PATCH', 'HEAD', 'OPTIONS']

// ==================== State ====================
const selectedProjectId = ref(null)
const activeEnvironmentId = ref(null)
const projects = ref([])
const environments = ref([])
const collections = ref([])
const treeData = ref([])
const treeFilter = ref('')
const treeCollapsed = ref(false)
const treeRef = ref(null)

// Tabs
const openTabs = ref([])
const activeTabId = ref(null)
let tabIdCounter = 0

// Context menu
const contextMenu = reactive({
  visible: false,
  x: 0,
  y: 0,
  items: [],
  nodeData: null,
})

// Dialogs
const showCollectionDialog = ref(false)
const editingCollection = ref(null)
const collectionForm = reactive({ name: '', base_url: '', description: '' })
const savingCollection = ref(false)

const showFolderDialog = ref(false)
const folderForm = reactive({ name: '', collectionId: null, parentId: null })
const savingFolder = ref(false)

const showEnvDialog = ref(false)
const envEditing = ref(null)

// Tree props
const treeProps = {
  children: 'children',
  label: 'label',
}

// ==================== Computed ====================
const activeTab = computed(() => {
  return openTabs.value.find(t => t.id === activeTabId.value) || null
})

const responseBodyFormat = ref('preview') // 'preview' | 'text' | 'json' | 'html'

const responseBodyFormats = [
  { label: '预览', value: 'preview' },
  { label: 'Text', value: 'text' },
  { label: 'JSON', value: 'json' },
  { label: 'HTML', value: 'html' },
]

const detectedFormat = computed(() => {
  const body = activeTab.value?.response?.response_body
  if (!body) return 'text'
  // Try JSON
  try {
    JSON.parse(body)
    return 'json'
  } catch { /* not JSON */ }
  // Detect HTML
  if (/^\s*<(html|!doctype|head|body|div|table|form)/i.test(body)) return 'html'
  return 'text'
})

const activeFormat = computed(() => {
  if (responseBodyFormat.value === 'preview') return detectedFormat.value
  return responseBodyFormat.value
})

const displayResponseBody = computed(() => {
  const body = activeTab.value?.response?.response_body || ''
  if (!body) return ''
  const fmt = activeFormat.value
  if (fmt === 'json') {
    try {
      return JSON.stringify(JSON.parse(body), null, 2)
    } catch {
      return body
    }
  }
  return body
})

const responseHeaderCount = computed(() => {
  if (!activeTab.value?.response?.response_headers) return 0
  return Object.keys(activeTab.value.response.response_headers).length ||
    (Array.isArray(activeTab.value.response.response_headers) ? activeTab.value.response.response_headers.length : 0)
})

const responseHeadersList = computed(() => {
  if (!activeTab.value?.response?.response_headers) return []
  const headers = activeTab.value.response.response_headers
  if (Array.isArray(headers)) return headers
  if (typeof headers === 'object') {
    return Object.entries(headers).map(([key, value]) => ({ key, value: String(value) }))
  }
  return []
})

// ==================== Tree node helpers ====================
const getNodeIcon = (nodeData) => {
  if (nodeData.type === 'collection') return FolderOpened
  if (nodeData.type === 'folder') return Folder
  return LinkIcon
}

const getNodeColor = (nodeData) => {
  if (nodeData.type === 'request') {
    return methodColor(nodeData.method)
  }
  return '#909399'
}

const methodTagColor = (method) => {
  const map = { GET: 'success', POST: 'primary', PUT: 'warning', DELETE: 'danger', PATCH: 'info', HEAD: '', OPTIONS: '' }
  return map[method] || ''
}

const methodColor = (method) => {
  const map = { GET: '#67c23a', POST: '#409eff', PUT: '#e6a23c', DELETE: '#f56c6c', PATCH: '#909399', HEAD: '#606266', OPTIONS: '#606266' }
  return map[method] || '#909399'
}

const statusTagColor = (code) => {
  if (!code) return 'danger'
  if (code >= 200 && code < 300) return 'success'
  if (code >= 300 && code < 400) return 'warning'
  return 'danger'
}

const formatBytes = (bytes) => {
  if (!bytes) return '0 B'
  if (bytes < 1024) return bytes + ' B'
  if (bytes < 1024 * 1024) return (bytes / 1024).toFixed(1) + ' KB'
  return (bytes / (1024 * 1024)).toFixed(1) + ' MB'
}

// ==================== Data Fetching ====================
const fetchProjects = async () => {
  try {
    const res = await getProjects()
    projects.value = res.results || res.data || []
  } catch (e) {
    console.error('获取项目列表失败', e)
  }
}

const fetchEnvironments = async () => {
  if (!selectedProjectId.value) return
  try {
    const res = await getEnvironments(selectedProjectId.value)
    environments.value = res.results || res.data || res || []
    // Auto-select active environment
    const active = environments.value.find(e => e.is_active)
    if (active) {
      activeEnvironmentId.value = active.id
    }
  } catch (e) {
    console.error('获取环境列表失败', e)
  }
}

const fetchCollections = async () => {
  if (!selectedProjectId.value) {
    collections.value = []
    treeData.value = []
    return
  }
  try {
    const res = await getCollections(selectedProjectId.value)
    collections.value = res.results || res.data || res || []
    await fetchTreeData()
  } catch (e) {
    console.error('获取集合列表失败', e)
  }
}

const fetchTreeData = async () => {
  if (!selectedProjectId.value || collections.value.length === 0) {
    treeData.value = []
    return
  }
  try {
    const trees = []
    for (const col of collections.value) {
      try {
        const res = await getCollectionTree(selectedProjectId.value, col.id)
        const data = res.data || res
        trees.push({
          nodeId: `col-${col.id}`,
          type: 'collection',
          id: col.id,
          label: col.name,
          base_url: col.base_url,
          children: buildTreeChildren(data, col.id),
        })
      } catch {
        trees.push({
          nodeId: `col-${col.id}`,
          type: 'collection',
          id: col.id,
          label: col.name,
          base_url: col.base_url,
          children: [],
        })
      }
    }
    treeData.value = trees
  } catch (e) {
    console.error('获取树形数据失败', e)
  }
}

const buildTreeChildren = (treeData, collectionId) => {
  const children = []
  // Folders
  if (treeData.folders && treeData.folders.length > 0) {
    for (const folder of treeData.folders) {
      children.push({
        nodeId: `folder-${folder.id}`,
        type: 'folder',
        id: folder.id,
        collectionId: collectionId,
        label: folder.name,
        children: buildFolderChildren(folder, collectionId),
      })
    }
  }
  // Requests at collection root (not in any folder)
  if (treeData.requests && treeData.requests.length > 0) {
    for (const req of treeData.requests) {
      children.push({
        nodeId: `req-${req.id}`,
        type: 'request',
        id: req.id,
        collectionId: collectionId,
        label: req.name,
        method: req.method,
        url: req.url,
      })
    }
  }
  return children
}

const buildFolderChildren = (folder, collectionId) => {
  const children = []
  if (folder.children && folder.children.length > 0) {
    for (const sub of folder.children) {
      children.push({
        nodeId: `folder-${sub.id}`,
        type: 'folder',
        id: sub.id,
        collectionId: collectionId,
        label: sub.name,
        children: buildFolderChildren(sub, collectionId),
      })
    }
  }
  if (folder.requests && folder.requests.length > 0) {
    for (const req of folder.requests) {
      children.push({
        nodeId: `req-${req.id}`,
        type: 'request',
        id: req.id,
        collectionId: collectionId,
        label: req.name,
        method: req.method,
        url: req.url,
      })
    }
  }
  return children
}

// ==================== Tree interactions ====================
const filterTreeNode = (value, data) => {
  if (!value) return true
  return data.label?.toLowerCase().includes(value.toLowerCase())
}

watch(treeFilter, (val) => {
  treeRef.value?.filter(val)
})

const handleTreeNodeClick = (nodeData) => {
  if (nodeData.type === 'request') {
    openRequestTab(nodeData)
  }
}

const handleTreeContextMenu = (event, nodeData) => {
  event.preventDefault()
  contextMenu.x = event.clientX
  contextMenu.y = event.clientY
  contextMenu.nodeData = nodeData

  const items = []
  if (nodeData.type === 'collection') {
    items.push(
      { label: '新建文件夹', action: 'newFolder' },
      { label: '新建请求', action: 'newRequest' },
      { label: '编辑集合', action: 'editCollection' },
      { label: '删除集合', action: 'deleteCollection' },
    )
  } else if (nodeData.type === 'folder') {
    items.push(
      { label: '新建子文件夹', action: 'newSubFolder' },
      { label: '新建请求', action: 'newRequest' },
      { label: '删除文件夹', action: 'deleteFolder' },
    )
  } else if (nodeData.type === 'request') {
    items.push(
      { label: '打开请求', action: 'openRequest' },
      { label: '删除请求', action: 'deleteRequest' },
    )
  }
  contextMenu.items = items
  contextMenu.visible = true
}

const handleContextAction = async (action) => {
  contextMenu.visible = false
  const nd = contextMenu.nodeData
  if (!nd) return

  switch (action) {
    case 'newFolder':
      folderForm.name = ''
      folderForm.collectionId = nd.id
      folderForm.parentId = null
      showFolderDialog.value = true
      break
    case 'newSubFolder':
      folderForm.name = ''
      folderForm.collectionId = nd.collectionId
      folderForm.parentId = nd.id
      showFolderDialog.value = true
      break
    case 'newRequest':
      openNewRequestInNode(nd)
      break
    case 'editCollection':
      editingCollection.value = nd
      collectionForm.name = nd.label
      collectionForm.base_url = nd.base_url || ''
      collectionForm.description = ''
      showCollectionDialog.value = true
      break
    case 'deleteCollection':
      try {
        await ElMessageBox.confirm(`确认删除集合「${nd.label}」及其所有内容？`, '删除确认', { type: 'warning' })
        await deleteCollection(selectedProjectId.value, nd.id)
        ElMessage.success('集合已删除')
        fetchCollections()
      } catch (e) {
        if (e !== 'cancel') ElMessage.error('删除失败')
      }
      break
    case 'deleteFolder':
      try {
        await ElMessageBox.confirm(`确认删除文件夹「${nd.label}」及其所有内容？`, '删除确认', { type: 'warning' })
        await deleteFolder(selectedProjectId.value, nd.collectionId, nd.id)
        ElMessage.success('文件夹已删除')
        fetchTreeData()
      } catch (e) {
        if (e !== 'cancel') ElMessage.error('删除失败')
      }
      break
    case 'openRequest':
      openRequestTab(nd)
      break
    case 'deleteRequest':
      try {
        await ElMessageBox.confirm(`确认删除请求「${nd.label}」？`, '删除确认', { type: 'warning' })
        await deleteRequest(selectedProjectId.value, nd.collectionId, nd.id)
        ElMessage.success('请求已删除')
        // Close tab if open
        const tabIdx = openTabs.value.findIndex(t => t.requestId === nd.id)
        if (tabIdx >= 0) {
          const closedTab = openTabs.value[tabIdx]
          openTabs.value.splice(tabIdx, 1)
          if (activeTabId.value === closedTab.id) {
            activeTabId.value = openTabs.value.length > 0 ? openTabs.value[Math.max(0, tabIdx - 1)].id : null
          }
        }
        fetchTreeData()
      } catch (e) {
        if (e !== 'cancel') ElMessage.error('删除失败')
      }
      break
  }
}

// Close context menu on outside click
const closeContextMenu = () => {
  contextMenu.visible = false
}

onMounted(async () => {
  document.addEventListener('click', closeContextMenu)
  await fetchProjects()
})
onUnmounted(() => {
  document.removeEventListener('click', closeContextMenu)
})

// ==================== Tab Management ====================
const createEmptyRequest = () => ({
  method: 'GET',
  url: '',
  query_params: [{ key: '', value: '', enabled: true, description: '' }],
  headers: [{ key: '', value: '', enabled: true, description: '' }],
  body_type: 'none',
  body_content: '',
  body_form_data: [{ key: '', value: '', enabled: true, description: '' }],
  auth_type: 'none',
  auth_config: {},
})

const openRequestTab = async (nodeData) => {
  // Check if already open
  const existing = openTabs.value.find(
    t => t.requestId === nodeData.id && t.collectionId === nodeData.collectionId
  )
  if (existing) {
    activeTabId.value = existing.id
    return
  }

  // Fetch full request data
  let reqData = null
  try {
    const res = await getRequest(selectedProjectId.value, nodeData.collectionId, nodeData.id)
    reqData = res.data || res
  } catch (e) {
    console.error('获取请求详情失败', e)
    return
  }

  const tabId = ++tabIdCounter
  const tab = {
    id: tabId,
    name: reqData.name || nodeData.label,
    requestId: nodeData.id,
    collectionId: nodeData.collectionId,
    request: {
      method: reqData.method || 'GET',
      url: reqData.url || '',
      query_params: reqData.query_params?.length ? reqData.query_params : [{ key: '', value: '', enabled: true, description: '' }],
      headers: reqData.headers?.length ? reqData.headers : [{ key: '', value: '', enabled: true, description: '' }],
      body_type: reqData.body_type || 'none',
      body_content: reqData.body_content || '',
      body_form_data: reqData.body_form_data?.length ? reqData.body_form_data : [{ key: '', value: '', enabled: true, description: '' }],
      auth_type: reqData.auth_type || 'none',
      auth_config: reqData.auth_config || {},
      description: reqData.description || '',
    },
    response: null,
    sending: false,
    saving: false,
    reqTab: 'params',
    resTab: 'body',
  }

  openTabs.value.push(tab)
  activeTabId.value = tabId
}

const openNewRequestInNode = (nodeData) => {
  const tabId = ++tabIdCounter
  const collectionId = nodeData.type === 'collection' ? nodeData.id : nodeData.collectionId
  const folderId = nodeData.type === 'folder' ? nodeData.id : null

  const tab = {
    id: tabId,
    name: '新请求',
    requestId: null,
    collectionId: collectionId,
    folderId: folderId,
    request: createEmptyRequest(),
    response: null,
    sending: false,
    saving: false,
    reqTab: 'params',
    resTab: 'body',
  }

  openTabs.value.push(tab)
  activeTabId.value = tabId
}

const createNewRequest = () => {
  if (!selectedProjectId.value) {
    ElMessage.warning('请先选择项目')
    return
  }
  if (collections.value.length === 0) {
    ElMessage.warning('请先创建一个集合')
    return
  }
  // Open in first collection
  const firstCol = collections.value[0]
  openNewRequestInNode({ type: 'collection', id: firstCol.id })
}

const closeTab = (tabId) => {
  const idx = openTabs.value.findIndex(t => t.id === tabId)
  if (idx < 0) return
  openTabs.value.splice(idx, 1)
  if (activeTabId.value === tabId) {
    if (openTabs.value.length === 0) {
      activeTabId.value = null
    } else {
      activeTabId.value = openTabs.value[Math.max(0, idx - 1)].id
    }
  }
}

// ==================== Request Actions ====================
const sendCurrentRequest = async () => {
  const tab = activeTab.value
  if (!tab) return
  if (!tab.request.url) {
    ElMessage.warning('请输入请求 URL')
    return
  }

  tab.sending = true
  tab.response = null

  try {
    // Clean up empty params/headers
    const queryParams = (tab.request.query_params || []).filter(p => p.key && p.enabled)
    const headers = (tab.request.headers || []).filter(h => h.key && h.enabled)
    const formData = (tab.request.body_form_data || []).filter(f => f.key && f.enabled)

    const payload = {
      method: tab.request.method,
      url: tab.request.url,
      query_params: queryParams,
      headers: headers,
      body_type: tab.request.body_type,
      body_content: tab.request.body_content || '',
      body_form_data: formData,
      auth_type: tab.request.auth_type,
      auth_config: tab.request.auth_config || {},
      environment_id: activeEnvironmentId.value,
      collection_id: tab.collectionId,
      request_id: tab.requestId,
    }

    let res
    if (tab.requestId) {
      // Execute saved request
      res = await executeRequest(selectedProjectId.value, tab.collectionId, tab.requestId, {
        environment_id: activeEnvironmentId.value,
      })
    } else {
      // Send ad-hoc request
      res = await sendRequest(selectedProjectId.value, payload)
    }

    // 后端返回格式：{ code, message, data: { request, response: {status_code, headers, body, time, size}, error } }
    // 前端期望格式：{ status_code, response_body, response_headers, response_time, response_size, error }
    const resultData = res.data || res
    if (resultData.response) {
      tab.response = {
        status_code: resultData.response.status_code,
        response_body: resultData.response.body || '',
        response_headers: resultData.response.headers || {},
        response_time: Math.round((resultData.response.time || 0) * 1000),
        response_size: resultData.response.size || 0,
        error: resultData.error || null,
      }
    } else {
      tab.response = resultData
    }
  } catch (e) {
    tab.response = {
      error: e.response?.data?.message || e.message || '请求发送失败',
      status_code: null,
      response_body: '',
      response_headers: {},
      response_time: 0,
      response_size: 0,
    }
  } finally {
    tab.sending = false
  }
}

const saveCurrentRequest = async () => {
  const tab = activeTab.value
  if (!tab) return
  if (!tab.collectionId) {
    ElMessage.warning('请先选择集合')
    return
  }

  tab.saving = true
  try {
    const queryParams = (tab.request.query_params || []).filter(p => p.key)
    const headers = (tab.request.headers || []).filter(h => h.key)
    const formData = (tab.request.body_form_data || []).filter(f => f.key)

    const data = {
      name: tab.name || '未命名请求',
      method: tab.request.method,
      url: tab.request.url,
      description: tab.request.description || '',
      query_params: queryParams,
      headers: headers,
      body_type: tab.request.body_type,
      body_content: tab.request.body_content || '',
      body_form_data: formData,
      auth_type: tab.request.auth_type,
      auth_config: tab.request.auth_config || {},
    }
    if (tab.folderId) {
      data.folder = tab.folderId
    }

    if (tab.requestId) {
      await updateRequest(selectedProjectId.value, tab.collectionId, tab.requestId, data)
      ElMessage.success('请求已更新')
    } else {
      const res = await createRequest(selectedProjectId.value, tab.collectionId, data)
      const saved = res.data || res
      tab.requestId = saved.id
      tab.name = data.name
      ElMessage.success('请求已保存')
    }
    fetchTreeData()
  } catch (e) {
    ElMessage.error(e.response?.data?.message || '保存失败')
  } finally {
    tab.saving = false
  }
}

// ==================== KV Editor Helpers ====================
const addQueryParam = () => {
  if (!activeTab.value) return
  activeTab.value.request.query_params.push({ key: '', value: '', enabled: true, description: '' })
}
const removeQueryParam = (i) => {
  if (!activeTab.value) return
  activeTab.value.request.query_params.splice(i, 1)
}

const addHeader = () => {
  if (!activeTab.value) return
  activeTab.value.request.headers.push({ key: '', value: '', enabled: true, description: '' })
}
const removeHeader = (i) => {
  if (!activeTab.value) return
  activeTab.value.request.headers.splice(i, 1)
}

const addFormData = () => {
  if (!activeTab.value) return
  activeTab.value.request.body_form_data.push({ key: '', value: '', enabled: true, description: '' })
}
const removeFormData = (i) => {
  if (!activeTab.value) return
  activeTab.value.request.body_form_data.splice(i, 1)
}

// ==================== Response Helpers ====================
const copyResponseBody = async () => {
  if (!activeTab.value?.response?.response_body) return
  try {
    await navigator.clipboard.writeText(activeTab.value.response.response_body)
    ElMessage.success('已复制到剪贴板')
  } catch {
    ElMessage.error('复制失败')
  }
}

const formatResponseBody = () => {
  // formattedResponseBody computed already handles this
  if (!activeTab.value?.response?.response_body) return
  try {
    const parsed = JSON.parse(activeTab.value.response.response_body)
    activeTab.value.response.response_body = JSON.stringify(parsed, null, 2)
    ElMessage.success('已格式化')
  } catch {
    ElMessage.info('非 JSON 格式，无法格式化')
  }
}

// ==================== Collection CRUD ====================
const openCollectionDialog = () => {
  editingCollection.value = null
  collectionForm.name = ''
  collectionForm.base_url = ''
  collectionForm.description = ''
  showCollectionDialog.value = true
}

const saveCollection = async () => {
  if (!collectionForm.name) {
    ElMessage.warning('请输入集合名称')
    return
  }
  savingCollection.value = true
  try {
    if (editingCollection.value) {
      await updateCollection(selectedProjectId.value, editingCollection.value.id, {
        name: collectionForm.name,
        base_url: collectionForm.base_url,
        description: collectionForm.description,
      })
      ElMessage.success('集合更新成功')
    } else {
      await createCollection(selectedProjectId.value, {
        name: collectionForm.name,
        base_url: collectionForm.base_url,
        description: collectionForm.description,
      })
      ElMessage.success('集合创建成功')
    }
    showCollectionDialog.value = false
    fetchCollections()
  } catch (e) {
    ElMessage.error(e.response?.data?.message || '保存失败')
  } finally {
    savingCollection.value = false
  }
}

// ==================== Folder CRUD ====================
const saveFolder = async () => {
  if (!folderForm.name) {
    ElMessage.warning('请输入文件夹名称')
    return
  }
  savingFolder.value = true
  try {
    const data = { name: folderForm.name }
    if (folderForm.parentId) {
      data.parent = folderForm.parentId
    }
    await createFolder(selectedProjectId.value, folderForm.collectionId, data)
    ElMessage.success('文件夹创建成功')
    showFolderDialog.value = false
    fetchTreeData()
  } catch (e) {
    ElMessage.error(e.response?.data?.message || '创建失败')
  } finally {
    savingFolder.value = false
  }
}

// ==================== Environment Management ====================
const handleEnvironmentChange = () => {
  // Just update the active selection; the backend tracks which is active
}

const selectEnvironment = (env) => {
  envEditing.value = { ...env, variables: [...(env.variables || [])] }
  activeEnvironmentId.value = env.id
}

const addNewEnv = () => {
  const newEnv = {
    id: null,
    name: '新环境',
    scope: 'global',
    variables: [{ key: '', value: '', enabled: true }],
    is_active: false,
    project: selectedProjectId.value,
  }
  envEditing.value = newEnv
}

const addEnvVar = () => {
  if (!envEditing.value) return
  if (!envEditing.value.variables) envEditing.value.variables = []
  envEditing.value.variables.push({ key: '', value: '', enabled: true })
}

const saveEnv = async (env) => {
  if (!env.name) {
    ElMessage.warning('请输入环境名称')
    return
  }
  try {
    const data = {
      name: env.name,
      scope: env.scope,
      variables: (env.variables || []).filter(v => v.key),
    }
    if (env.id) {
      await updateEnvironment(selectedProjectId.value, env.id, data)
      ElMessage.success('环境更新成功')
    } else {
      const res = await createEnvironment(selectedProjectId.value, data)
      const saved = res.data || res
      envEditing.value = { ...saved, variables: [...(saved.variables || [])] }
      ElMessage.success('环境创建成功')
    }
    fetchEnvironments()
  } catch (e) {
    ElMessage.error(e.response?.data?.message || '保存失败')
  }
}

const activateEnv = async (env) => {
  if (!env.id) return
  try {
    await activateEnvironment(selectedProjectId.value, env.id)
    ElMessage.success(`环境「${env.name}」已激活`)
    fetchEnvironments()
    envEditing.value.is_active = true
    activeEnvironmentId.value = env.id
  } catch (e) {
    ElMessage.error(e.response?.data?.message || '激活失败')
  }
}

const deleteEnv = async (env) => {
  if (!env.id) {
    envEditing.value = null
    return
  }
  try {
    await ElMessageBox.confirm(`确认删除环境「${env.name}」？`, '删除确认', { type: 'warning' })
    await deleteEnvironment(selectedProjectId.value, env.id)
    ElMessage.success('环境已删除')
    envEditing.value = null
    if (activeEnvironmentId.value === env.id) {
      activeEnvironmentId.value = null
    }
    fetchEnvironments()
  } catch (e) {
    if (e !== 'cancel') ElMessage.error('删除失败')
  }
}

const openEnvDialog = () => {
  envEditing.value = null
  showEnvDialog.value = true
}

// ==================== Project Change ====================
const handleProjectChange = async () => {
  activeEnvironmentId.value = null
  environments.value = []
  // Close all tabs
  openTabs.value = []
  activeTabId.value = null

  if (selectedProjectId.value) {
    await Promise.all([fetchEnvironments(), fetchCollections()])
  } else {
    collections.value = []
    treeData.value = []
  }
}

// ==================== Init ====================
onMounted(async () => {
  await fetchProjects()
})
</script>

<style lang="scss" scoped>
.http-test-page {
  display: flex;
  flex-direction: column;
  height: calc(100vh - 120px);
  overflow: hidden;
  background: #fff;
  border-radius: 4px;
}

// ==================== Top Toolbar ====================
.top-toolbar {
  display: flex;
  justify-content: space-between;
  align-items: center;
  padding: 10px 16px;
  border-bottom: 1px solid #ebeef5;
  flex-shrink: 0;

  .toolbar-left {
    display: flex;
    align-items: center;
    gap: 8px;
  }
}

// ==================== Main Content ====================
.main-content {
  display: flex;
  flex: 1;
  overflow: hidden;
}

// ==================== Tree Sidebar ====================
.tree-sidebar {
  width: 260px;
  min-width: 260px;
  border-right: 1px solid #ebeef5;
  display: flex;
  flex-direction: column;
  transition: width 0.3s, min-width 0.3s;

  &.collapsed {
    width: 40px;
    min-width: 40px;
  }

  .sidebar-header {
    display: flex;
    justify-content: space-between;
    align-items: center;
    padding: 8px 12px;
    border-bottom: 1px solid #f0f0f0;

    .sidebar-title {
      font-size: 13px;
      font-weight: 600;
      color: #303133;
    }

    .collapse-icon {
      cursor: pointer;
      color: #909399;
      &:hover { color: #409eff; }
    }
  }

  .sidebar-body {
    flex: 1;
    overflow-y: auto;
    padding: 8px;

    .tree-filter {
      margin-bottom: 8px;
    }
  }

  .sidebar-empty {
    padding: 20px 0;
  }
}

.tree-node {
  display: flex;
  align-items: center;
  gap: 6px;
  font-size: 13px;
  width: 100%;
  overflow: hidden;

  .tree-node-label {
    flex: 1;
    overflow: hidden;
    text-overflow: ellipsis;
    white-space: nowrap;
  }

  .tree-node-method {
    flex-shrink: 0;
    font-size: 10px;
    padding: 0 4px;
    height: 18px;
    line-height: 18px;
  }
}

// ==================== Workspace ====================
.workspace {
  flex: 1;
  display: flex;
  flex-direction: column;
  overflow: hidden;
}

// Tab bar
.tab-bar {
  display: flex;
  align-items: center;
  border-bottom: 1px solid #ebeef5;
  background: #fafafa;
  overflow-x: auto;
  flex-shrink: 0;
  height: 36px;

  .tab-item {
    display: flex;
    align-items: center;
    gap: 6px;
    padding: 0 12px;
    height: 35px;
    border-right: 1px solid #ebeef5;
    cursor: pointer;
    font-size: 12px;
    white-space: nowrap;
    max-width: 180px;
    color: #606266;

    &:hover { background: #f0f0f0; }
    &.active {
      background: #fff;
      border-bottom: 2px solid #409eff;
      color: #303133;
    }

    .tab-label {
      overflow: hidden;
      text-overflow: ellipsis;
    }

    .tab-close {
      font-size: 12px;
      color: #c0c4cc;
      &:hover { color: #f56c6c; }
    }
  }

  .tab-add {
    display: flex;
    align-items: center;
    justify-content: center;
    width: 36px;
    height: 35px;
    cursor: pointer;
    color: #909399;
    &:hover { color: #409eff; }
  }
}

.workspace-empty {
  flex: 1;
  display: flex;
  align-items: center;
  justify-content: center;
}

// ==================== URL Bar ====================
.url-bar {
  display: flex;
  align-items: center;
  gap: 8px;
  padding: 10px 16px;
  border-bottom: 1px solid #ebeef5;
  flex-shrink: 0;

  .method-select {
    flex-shrink: 0;
  }

  .url-input {
    flex: 1;
  }

  .send-btn {
    flex-shrink: 0;
    min-width: 80px;
  }
}

// ==================== Request / Response Split ====================
.request-response-split {
  flex: 1;
  display: flex;
  flex-direction: column;
  overflow: hidden;
}

.request-section {
  flex: 1;
  overflow-y: auto;
  border-bottom: 2px solid #ebeef5;
  min-height: 0;
}

.response-section {
  flex: 1;
  overflow-y: auto;
  min-height: 0;

  .response-header {
    display: flex;
    align-items: center;
    gap: 12px;
    padding: 8px 16px;
    background: #fafafa;
    border-bottom: 1px solid #ebeef5;

    .response-title {
      font-size: 13px;
      font-weight: 600;
      color: #303133;
    }

    .response-meta {
      display: flex;
      align-items: center;
      gap: 10px;
      font-size: 12px;
      color: #909399;
    }
  }
}

.response-empty {
  padding: 40px;
  text-align: center;
  color: #909399;
  font-size: 13px;
}

.response-error {
  padding: 12px 16px;
}

.response-body {
  .response-body-actions {
    display: flex;
    justify-content: space-between;
    align-items: center;
    padding: 8px 16px;
    border-bottom: 1px solid #f0f0f0;
  }

  .response-body-actions-right {
    display: flex;
    gap: 8px;
  }
}

.response-html-preview {
  width: 100%;
  height: 400px;
  border: none;
}

.response-html-iframe {
  width: 100%;
  height: 100%;
  border: none;
}

.response-body-pre {
  padding: 12px 16px;
  margin: 0;
  font-family: 'Consolas', 'Monaco', 'Courier New', monospace;
  font-size: 12px;
  line-height: 1.6;
  white-space: pre-wrap;
  word-break: break-all;
  background: #1e1e1e;
  color: #d4d4d4;
  max-height: 300px;
  overflow-y: auto;

  &.fmt-json {
    color: #9cdcfe;
  }

  &.fmt-text {
    color: #d4d4d4;
  }
}

// ==================== Compact Tabs ====================
.compact-tabs {
  :deep(.el-tabs__header) {
    margin: 0;
    padding: 0 16px;
    background: #fafafa;
    border-bottom: 1px solid #ebeef5;
  }

  :deep(.el-tabs__nav-wrap::after) {
    display: none;
  }

  :deep(.el-tabs__item) {
    height: 34px;
    line-height: 34px;
    font-size: 12px;
    padding: 0 14px;
  }

  :deep(.el-tabs__content) {
    padding: 12px 16px;
  }
}

// ==================== KV Editor ====================
.kv-editor {
  .kv-header {
    display: flex;
    align-items: center;
    gap: 8px;
    padding: 4px 0;
    font-size: 12px;
    color: #909399;
    border-bottom: 1px solid #f0f0f0;
    margin-bottom: 4px;
  }

  .kv-row {
    display: flex;
    align-items: center;
    gap: 8px;
    padding: 3px 0;
  }

  .kv-col-check { width: 24px; flex-shrink: 0; }
  .kv-col-key { flex: 2; }
  .kv-col-value { flex: 3; }
  .kv-col-desc { flex: 2; }
  .kv-col-action { width: 30px; flex-shrink: 0; text-align: center; }

  .kv-add {
    margin-top: 6px;
  }
}

// ==================== Body Editor ====================
.body-editor {
  .body-content {
    margin-top: 12px;
  }

  .body-textarea {
    :deep(textarea) {
      font-family: 'Consolas', 'Monaco', 'Courier New', monospace;
      font-size: 12px;
    }
  }

  .body-none {
    padding: 20px;
    text-align: center;
    color: #c0c4cc;
    font-size: 13px;
  }
}

// ==================== Auth Editor ====================
.auth-editor {
  .auth-fields {
    margin-top: 12px;
    display: flex;
    flex-direction: column;
    gap: 10px;
  }
}

// ==================== Context Menu ====================
.context-menu {
  position: fixed;
  z-index: 3000;
  background: #fff;
  border: 1px solid #e4e7ed;
  border-radius: 4px;
  box-shadow: 0 2px 12px rgba(0, 0, 0, 0.1);
  padding: 4px 0;

  .context-menu-item {
    padding: 6px 16px;
    font-size: 13px;
    cursor: pointer;
    color: #606266;

    &:hover {
      background: #ecf5ff;
      color: #409eff;
    }
  }
}

// ==================== Environment Dialog ====================
.env-manager {
  display: flex;
  gap: 16px;
  min-height: 350px;

  .env-list {
    width: 200px;
    border-right: 1px solid #ebeef5;
    padding-right: 16px;

    .env-item {
      display: flex;
      align-items: center;
      gap: 6px;
      padding: 8px 10px;
      border-radius: 4px;
      cursor: pointer;
      font-size: 13px;

      &:hover { background: #f5f7fa; }
      &.active { background: #ecf5ff; color: #409eff; }

      .env-name { flex: 1; }
    }
  }

  .env-editor {
    flex: 1;

    .env-vars {
      width: 100%;

      .kv-header {
        display: flex;
        align-items: center;
        gap: 8px;
        padding: 4px 0;
        font-size: 12px;
        color: #909399;
        border-bottom: 1px solid #f0f0f0;
        margin-bottom: 4px;
      }

      .kv-row {
        display: flex;
        align-items: center;
        gap: 8px;
        padding: 3px 0;
      }

      .kv-col-check { width: 24px; flex-shrink: 0; }
      .kv-col-key { flex: 2; }
      .kv-col-value { flex: 3; }
      .kv-col-action { width: 30px; flex-shrink: 0; text-align: center; }

      .kv-add { margin-top: 6px; }
    }

    .env-actions {
      margin-top: 16px;
      display: flex;
      gap: 8px;
    }
  }

  .env-editor-empty {
    display: flex;
    align-items: center;
    justify-content: center;
  }
}
</style>
