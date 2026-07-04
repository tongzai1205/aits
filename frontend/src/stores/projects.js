import { defineStore } from 'pinia'
import { ref, computed } from 'vue'
import {
  getProjects as getProjectsApi,
  getProject as getProjectApi,
  createProject as createProjectApi,
  updateProject as updateProjectApi,
  deleteProject as deleteProjectApi,
  getEnvironments as getEnvironmentsApi,
  createEnvironment as createEnvironmentApi,
  updateEnvironment as updateEnvironmentApi,
  deleteEnvironment as deleteEnvironmentApi,
  getProjectMembers as getProjectMembersApi,
  addProjectMember as addProjectMemberApi,
  removeProjectMember as removeProjectMemberApi,
} from '@/api/projects'
import { ElMessage } from 'element-plus'

export const useProjectStore = defineStore('projects', () => {
  // State
  const projects = ref([])
  const currentProject = ref(null)
  const environments = ref([])
  const members = ref([])
  const loading = ref(false)
  const total = ref(0)

  // Getters
  const projectList = computed(() => projects.value)
  const currentProjectName = computed(() => currentProject.value?.name || '')
  const currentProjectId = computed(() => currentProject.value?.id || null)

  // Actions

  /**
   * Fetch paginated project list
   */
  const fetchProjects = async (params = {}) => {
    loading.value = true
    try {
      const res = await getProjectsApi(params)
      // DRF paginated response: { count, next, previous, results }
      projects.value = res.results || res.items || res || []
      total.value = res.count || res.total || projects.value.length
    } catch (error) {
      console.error('Fetch projects failed:', error)
    } finally {
      loading.value = false
    }
  }

  /**
   * Fetch a single project by ID
   */
  const fetchProject = async (id) => {
    loading.value = true
    try {
      const res = await getProjectApi(id)
      currentProject.value = res
    } catch (error) {
      console.error('Fetch project failed:', error)
    } finally {
      loading.value = false
    }
  }

  /**
   * Create a new project
   */
  const createProject = async (projectData) => {
    try {
      await createProjectApi(projectData)
      ElMessage.success('项目创建成功')
      await fetchProjects()
      return true
    } catch (error) {
      console.error('Create project failed:', error)
      return false
    }
  }

  /**
   * Update an existing project
   */
  const updateProject = async (id, projectData) => {
    try {
      await updateProjectApi(id, projectData)
      ElMessage.success('项目更新成功')
      await fetchProjects()
      if (currentProject.value?.id === id) {
        await fetchProject(id)
      }
      return true
    } catch (error) {
      console.error('Update project failed:', error)
      return false
    }
  }

  /**
   * Delete a project
   */
  const deleteProject = async (id) => {
    try {
      await deleteProjectApi(id)
      ElMessage.success('项目已删除')
      await fetchProjects()
      if (currentProject.value?.id === id) {
        currentProject.value = null
      }
      return true
    } catch (error) {
      console.error('Delete project failed:', error)
      return false
    }
  }

  // ==================== Environments ====================

  /**
   * Fetch environments for a project
   */
  const fetchEnvironments = async (projectId) => {
    try {
      const res = await getEnvironmentsApi(projectId)
      environments.value = res.results || res.items || res || []
    } catch (error) {
      console.error('Fetch environments failed:', error)
    }
  }

  /**
   * Create a new environment
   * @param {number|string} projectId
   * @param {Object} envData - { name, base_url, variables, description }
   */
  const createEnvironment = async (projectId, envData) => {
    try {
      await createEnvironmentApi(projectId, envData)
      ElMessage.success('环境创建成功')
      await fetchEnvironments(projectId)
      return true
    } catch (error) {
      console.error('Create environment failed:', error)
      return false
    }
  }

  /**
   * Update an environment
   * @param {number|string} projectId
   * @param {number|string} envId
   * @param {Object} envData
   */
  const updateEnvironment = async (projectId, envId, envData) => {
    try {
      await updateEnvironmentApi(projectId, envId, envData)
      ElMessage.success('环境更新成功')
      await fetchEnvironments(projectId)
      return true
    } catch (error) {
      console.error('Update environment failed:', error)
      return false
    }
  }

  /**
   * Delete an environment
   * @param {number|string} projectId
   * @param {number|string} envId
   */
  const deleteEnvironment = async (projectId, envId) => {
    try {
      await deleteEnvironmentApi(projectId, envId)
      ElMessage.success('环境已删除')
      await fetchEnvironments(projectId)
      return true
    } catch (error) {
      console.error('Delete environment failed:', error)
      return false
    }
  }

  // ==================== Members ====================

  /**
   * Fetch project members
   */
  const fetchMembers = async (projectId) => {
    try {
      const res = await getProjectMembersApi(projectId)
      members.value = res.results || res.items || res || []
    } catch (error) {
      console.error('Fetch members failed:', error)
    }
  }

  /**
   * Add a member to the project
   * @param {number|string} projectId
   * @param {Object} memberData - { user, role }
   */
  const addMember = async (projectId, memberData) => {
    try {
      await addProjectMemberApi(projectId, memberData)
      ElMessage.success('成员添加成功')
      await fetchMembers(projectId)
      return true
    } catch (error) {
      console.error('Add member failed:', error)
      return false
    }
  }

  /**
   * Remove a member from the project
   * @param {number|string} projectId
   * @param {number|string} memberId
   */
  const removeMember = async (projectId, memberId) => {
    try {
      await removeProjectMemberApi(projectId, memberId)
      ElMessage.success('成员已移除')
      await fetchMembers(projectId)
      return true
    } catch (error) {
      console.error('Remove member failed:', error)
      return false
    }
  }

  return {
    // State
    projects,
    currentProject,
    environments,
    members,
    loading,
    total,
    // Getters
    projectList,
    currentProjectName,
    currentProjectId,
    // Actions
    fetchProjects,
    fetchProject,
    createProject,
    updateProject,
    deleteProject,
    fetchEnvironments,
    createEnvironment,
    updateEnvironment,
    deleteEnvironment,
    fetchMembers,
    addMember,
    removeMember,
  }
})
